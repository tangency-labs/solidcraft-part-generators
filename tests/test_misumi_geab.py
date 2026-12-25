"""MISUMI spur gears module 0.8: the printed values, the refusals, the two code readers, the recipe and the check."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from runtime.check import label
from tests import rhai_reader

ID = 'misumi.geab.spur-gear'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/geab-spur-gear'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['geab-spur-gear']
RECIPE = json.loads((PKG / 'geab-spur-gear.recipe.json').read_text())['commands']

LEFT = [*range(12, 31), *range(32, 37), 38, 39, 40, 42, 44, 45, 46, 48, 49, 50]
RIGHT = [51, 52, *range(54, 59), 60, *range(62, 67), 68, 69, 70, 72, *range(75, 79), 80, 81, 84, 85, 88, 90, 91, 92, 95, 96, 98, 99, 100, 120]
BRASS = {12, 14, 15, 16, 18, 20, 24, 25, 28, 30, 32, 36, 40, 45, 48, 50}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READER.parse(code)[0]['properties']['part_number'], None


DEG = {'cos': lambda a: math.cos(math.radians(a)), 'sin': lambda a: math.sin(math.radians(a)),
       'tan': lambda a: math.tan(math.radians(a)), 'acos': lambda r: math.degrees(math.acos(min(1.0, r))), 'max': max, 'pi': math.pi}


def value(expression, names):
    if not isinstance(expression, str):
        return float(expression)
    text = expression.replace(' deg', '').replace(' mm', '')
    return eval(text, {'__builtins__': {}}, dict(DEG, **names))


def holds(condition, names):
    if condition['type'] == 'not':
        return not holds(condition['condition'], names)
    if condition['type'] == 'all':
        return all(holds(c, names) for c in condition['conditions'])
    assert condition['operator'] == 'ge'
    return names[condition['parameter']] >= float(condition['expression'])


def solve(code):
    """(parameter values, suppressed features) of the recipe with the row and the parameters the reader gives for `code`."""
    reply = READER.parse(code)[0]
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    given = {k.removeprefix('param:'): v for k, v in row['values'].items()}
    given.update(reply['parameters'])
    names = {}
    for command in RECIPE:
        if command['command'] == 'parameters.add':
            p = command['params']
            names[p['name']] = value(given.get(p['name'], p['expression']), names)
    suppressed = set()
    for rule in next(c for c in RECIPE if c['command'] == 'config.rule')['params']['rules']:
        if holds(rule['condition'], names):
            (suppressed.add if rule['effect']['value'] else suppressed.discard)(rule['effect']['feature'])
    return names, suppressed


def turn(p, degrees):
    c, s = DEG['cos'](degrees), DEG['sin'](degrees)
    return [p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c]


def circle(x, r):
    return {'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]}


def built(code):
    """What SolidCraft measures on the recipe: (measurement, faces, edges, threads). The sketch is on YZ: (u, v) = (Y, Z)."""
    names, off = solve(code)
    features = {c['params'].get('name'): c['params'] for c in RECIPE if c['command'].startswith('solid.')}
    at = lambda v: value(v, names)
    count, face = int(at(features['Teeth']['count'])), at(features['Tooth']['distance'])
    blank = at(features['Blank']['diameter']) / 2
    edges, faces = [], []
    cylinder = lambda r, origin, axis, center: faces.append(
        {'cylinder': {'radius': r, 'origin': origin, 'axis': axis}, 'centroid': center})
    plane = lambda normal, center: faces.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': center})
    for command in RECIPE:
        if command['command'] != 'sketch.arc.three_point':
            continue
        three = [command['params'][k] for k in ('start', 'through', 'end')]
        profile = [[0.0, at(u), at(v)] for u, v in three]
        for k in range(count):
            for x in (0.0, face):
                placed = [turn([x, p[1], p[2]], 360 / count * k) for p in profile]
                edges.append(dict(zip(('start', 'mid', 'end'), placed)))
    tip = math.hypot(*[at(v) for v in features_tip()])
    cylinder(blank, [0, 0, 0], [1, 0, 0], [0, 0, 0])
    cylinder(tip, [0, 0, 0], [1, 0, 0], [0, 0, 0])
    length = face
    plane([1, 0, 0], [face, blank - .1, 0])
    if 'Hub' not in off:
        hub = features['Hub']
        length = at(hub['base'][0]) + at(hub['height'])
        cylinder(at(hub['diameter']) / 2, [face, 0, 0], [1, 0, 0], [(face + length) / 2, 0, 0])
        edges.append(circle(length, at(hub['diameter']) / 2))
    bore = at(features['Bore']['diameter']) / 2
    cylinder(bore, [-1, 0, 0], [1, 0, 0], [length / 2, 0, 0])
    edges += [circle(0.0, bore), circle(length, bore)]
    threads = []
    if 'TapDrill' not in off:
        drill = features['TapDrill']
        x = at(drill['base'][0])
        cylinder(at(drill['diameter']) / 2, [x, 0, 0], [0, 1, 0], [x, (bore + at('hub_d') / 2) / 2, 0])
        for name, thread in features.items():
            if name in ('Tap3', 'Tap4') and name not in off:
                outer = at('hub_d') / 2
                threads.append({'designation': thread['designation'], 'axis_point': [x, outer, 0], 'axis': [0, -1, 0],
                                'start': 0, 'end': at(thread['length'])})
    top = blank if 'Hub' in off else max(blank, at('hub_d') / 2)
    body = {'closed': True, 'bbox': {'min': [0, -top, -top], 'max': [length, top, top]}}
    return {'bodies': [body]}, faces, edges, threads


def features_tip():
    """The (u, v) of the middle of the tip arc, the second of the three arcs."""
    arcs = [c['params'] for c in RECIPE if c['command'] == 'sketch.arc.three_point']
    return arcs[1]['through']


def results(code, parts=None):
    rows = checker.evaluate(GEN.parse(code), *(parts or built(code)))
    return {r[1]: label(r[0]) for r in rows.rows}


def failed(found):
    return {name for name, state in found.items() if state not in ('PASS', 'GAP')}


def mirrored(parts, axis, length=0.0):
    """The same model mirrored in the plane normal to `axis`; X mirrors about the middle of the part."""
    flip = lambda p: [(length - v if axis == 0 else -v) if i == axis else v for i, v in enumerate(p)]
    measurement, faces, edges, threads = parts
    out_faces = []
    for f in faces:
        g = {k: v for k, v in f.items()}
        if 'cylinder' in g:
            g['cylinder'] = dict(g['cylinder'], origin=flip(g['cylinder']['origin']))
        g['centroid'] = flip(g['centroid'])
        out_faces.append(g)
    out_edges = [{k: flip(v) for k, v in e.items()} for e in edges]
    out_threads = [dict(t, axis_point=flip(t['axis_point']), axis=[-v if i == axis else v for i, v in enumerate(t['axis'])])
                   for t in threads]
    return measurement, out_faces, out_edges, out_threads


class Printed(unittest.TestCase):
    def test_diameters_follow_the_module(self):
        for key, row in cat.SIZES.items():
            z = int(key)
            for column, want in (('d', .8 * z), ('D', .8 * (z + 2)), ('G', .8 * z - 2)):
                self.assertAlmostEqual(row[column], want, places=9, msg=(key, column))

    def test_the_tooth_counts_and_the_brass_column(self):
        self.assertEqual([int(k) for k, r in cat.SIZES.items() if r['page'] == 1474], LEFT)
        self.assertEqual([int(k) for k, r in cat.SIZES.items() if r['page'] == 1475], RIGHT)
        self.assertEqual({int(k) for k, r in cat.SIZES.items() if r['brass'] == 'yes'}, BRASS)

    def test_hub_lengths_screw(self):
        row = lambda z: tuple(cat.SIZES[str(z)][k] for k in ('H', 'L', 'l1_b5', 'l1_b7', 'l2', 'M'))
        for z, printed in ((12, (11.2, 20, None, 13, 3, 3)), (13, (11.2, 20, None, 13, 3, 3)), (14, (12.8, 20, None, 13, 3, 3)),
                           (15, (13.6, 20, None, 13, 3, 3)), (16, (10, 14, 9, 7, 3, 3)), (23, (10, 14, 9, 7, 3, 3)),
                           (24, (12.5, 14, 9, 7, 3, 3)), (30, (12.5, 14, 9, 7, 3, 3)), (32, (12.5, 14, 9, 7, 4, 3)),
                           (35, (12.5, 14, 9, 7, 4, 3)), (36, (14, 14, 9, 7, 4, 4)), (50, (14, 14, 9, 7, 4, 4)),
                           (51, (30, 19, 14, 12, None, None)), (60, (44, 19, 14, 12, None, None)), (63, (46, 19, 14, 12, None, None)),
                           (69, (46, 19, 14, 12, None, None)), (70, (46, 19, 14, 12, None, 5)), (76, (50, 19, 14, 12, None, 5)),
                           (85, (56, 19, 14, 12, None, 5)), (98, (60, 19, 14, 12, None, 5)), (120, (60, 19, 14, 12, None, 5))):
            self.assertEqual(row(z), printed, z)
        for key, size in cat.SIZES.items():
            for width in str(size['widths']).split('|'):
                self.assertEqual(size['L'], int(width) + size['l1_b' + width], key)

    def test_bore_ranges_widths_and_shapes(self):
        row = lambda z: tuple(str(cat.SIZES[str(z)][k]) for k in ('bore_min', 'bore_max', 'bore_635', 'widths', 'shapes', 'default_shape'))
        for z, printed in ((12, '4 5 no 7 K K'), (13, '4 6 yes 7 K K'), (15, '4 6 yes 7 K K'), (16, '4 6 yes 5|7 A|B B'),
                           (23, '4 6 yes 5|7 A|B B'), (24, '5 8 yes 5|7 A|B B'), (32, '5 8 yes 5|7 A|B B'), (33, '5 8 yes 5 A|B B'),
                           (35, '5 8 yes 5 A|B B'), (36, '6 9 yes 5 A|B B'), (50, '6 9 yes 5 A|B B'), (51, '10 18 no 7 A|B none'),
                           (58, '10 18 no 7 A|B none'), (62, '10 32 no 7 A|B none'), (69, '10 34 no 7 A|B none'), (70, '12 34 no 7 A|B none'),
                           (84, '12 38 no 7 A|B none'), (96, '12 44 no 7 A|B none'), (98, '12 48 no 7 A|B none')):
            self.assertEqual(row(z), tuple(printed.split()), z)


class Codes(unittest.TestCase):
    REFUSED = {
        'GEABN0.8-31-5-B-6': 'not in the dimension table', 'GEABN0.8-12-5-K-5': 'face width B is 7 mm', 'GEABN0.8-33-7-B-6': 'face width B is 5 mm',
        'GEABN0.8-20-10-B-5': 'face width B is 5 or 7 mm', 'GEABN0.8-51-7-B-10': 'GEAHBN without the tapped hole is',
        'GEABS0.8-70-7-B-12': 'GEAHBS without the tapped hole is', 'GEAB0.8-60-7-B-12': 'GEAHBN without the tapped hole is',
        'GEAB0.8-13-7-K-5': 'GEABN in carbon steel is', 'GEAHB0.8-60-7-A-10': 'GEAHBN in carbon steel is',
        'GEABN0.8-20-5-A-5': 'write -B-', 'GEABN0.8-15-7-A-5': 'write -K-', 'GEAHBN0.8-15-7-B-5': 'selectable: K',
        'GEAHBN0.8-20-5-K-5': 'selectable: A, B', 'GEABN0.8-20-5-K-5': 'selectable: B', 'GEAHBN0.8-60-7-10': 'write -A- or -B-',
        'GEABN0.8-12-7-K-6': '4 to 5 mm in 1 mm steps', 'GEABN0.8-12-7-K-6.35': '4 to 5 mm in 1 mm steps',
        'GEABN0.8-20-5-B-7': 'steps, and 6.35', 'GEAHBN0.8-51-7-A-6.35': '10 to 18 mm', 'GEAHBN0.8-30-7-A-5.5': 'bore 5.5 mm is not offered',
        'GEAB0.8-30-7-B-6-KC120': 'write GEAB0.8-30-7-B-6', 'GEAHB0.8-40-5-A-8-QTC16-M4': 'write GEAHB0.8-40-5-A-8',
        'GEABN0.8-020-5-B-5': 'ordering code',
    }

    def test_refusals_say_why_in_both_readers(self):
        for code, words in self.REFUSED.items():
            number, message = python(code)
            self.assertIsNone(number, code)
            self.assertIn(words, message, code)
            self.assertEqual(solidcraft(code), (None, message), code)

    def test_every_refused_code_of_codes_txt(self):
        for line in GEN.codes():
            if not line.valid:
                number, message = python(line.code)
                self.assertIsNone(number, line.code)
                self.assertEqual(solidcraft(line.code), (None, message), line.code)

    def test_both_readers_agree_on_every_row(self):
        for i, key in enumerate(cat.SIZES):
            for typ in (list(cat.TYPES)[i % 10], list(cat.TYPES)[(i + 5) % 10]):
                for shape in ('', 'A', 'B', 'K'):
                    for width in ('5', '7'):
                        for bore in ('4', '6.35', '8', '12', '48'):
                            code = f'{typ}0.8-{key}-{width}-' + (shape + '-' if shape else '') + bore
                            self.assertEqual(solidcraft(code), python(code), code)

    def test_the_part_number_examples_of_the_page(self):
        for code, number in (('GEAB0.8-25-5-B-6', 'GEAB0.8-25-5-B-6'), ('GEAHB0.8-30-7-A-8', 'GEAHB0.8-30-7-A-8'),
                             ('GEABS 0.8-15-7-K-5', 'GEABS0.8-15-7-K-5'), ('GEABN0.8-15-7-5', 'GEABN0.8-15-7-K-5'),
                             ('geabn0.8-16-5-5', 'GEABN0.8-16-5-B-5')):
            self.assertEqual(python(code), (number, None))
            self.assertEqual(solidcraft(code), (number, None))


class Model(unittest.TestCase):
    def test_static(self):
        self.assertEqual(rhai_static.check((PKG / 'generator.rhai').read_text()), [])
        self.assertEqual(recipe_static.check(PKG), [])

    def test_the_walls_are_positive_for_every_offered_bore(self):
        for key, row in cat.SIZES.items():
            bore = max(row['bore_max'], 6.35 if row['bore_635'] == 'yes' else 0) / 2
            self.assertLess(bore, row['G'] / 2 - .5, key)        # the tooth foot starts 0.5 inside the root circle
            self.assertLess(bore, row['H'] / 2, key)

    def test_the_tapped_hole_stays_in_the_hub(self):
        for key, row in cat.SIZES.items():
            if row['l2'] is not None:
                for width in str(row['widths']).split('|'):
                    self.assertGreaterEqual(row['L'] - row['l2'] - row['M'] / 2, int(width), key)

    def test_the_features_of_each_variant(self):
        for code, on in (('GEAHBN0.8-20-5-A-5', set()), ('GEAHBN0.8-20-5-B-5', {'Hub'}), ('GEABN0.8-20-5-B-5', {'Hub', 'TapDrill', 'Tap3'}),
                         ('GEABN0.8-40-5-B-8', {'Hub', 'TapDrill', 'Tap4'}), ('GEABN0.8-12-7-K-5', {'Hub', 'TapDrill', 'Tap3'}),
                         ('GEAHBN0.8-120-7-B-12', {'Hub'})):
            _, off = solve(code)
            self.assertEqual({'Hub', 'TapDrill', 'Tap3', 'Tap4'} - off, on, code)

    def test_every_row_and_every_code_of_codes_txt_passes(self):
        codes = [line.code for line in GEN.codes() if line.valid]
        self.assertEqual({GEN.parse(c).teeth for c in codes}, set(LEFT + RIGHT))
        for code in codes:
            self.assertEqual(failed(results(code)), set(), code)

    def test_the_tooth_is_the_involute(self):
        for code in ('GEAHBN0.8-12-7-K-5', 'GEAHBN0.8-42-5-A-8', 'GEAHBN0.8-120-7-A-20'):
            gear = GEN.parse(code)
            flanks = checker.flank_edges(gear, built(code)[2])
            self.assertEqual(len(flanks), 2 * gear.teeth)
            self.assertLess(checker.flank_error(gear, flanks), 0.001, code)     # the three points themselves lie on it
            self.assertAlmostEqual(cat.half_angle(gear.teeth, gear.ref_d / 2) * gear.ref_d, math.pi * .8 / 2, places=9)

    def test_the_thread_is_picked_on_the_wall_of_its_own_row(self):
        """At each solid.thread step the point lies on the tap drill's wall, between the bore and the hub."""
        now, seen = {}, []
        for c in RECIPE:
            if c['command'] == 'parameters.add':
                now[c['params']['name']] = value(c['params']['expression'], now)
            elif c['command'] == 'parameters.change':
                now.update({k: float(v) for k, v in c['params']['changes'].items()})
            elif c['command'] == 'solid.thread':
                x, y, z = c['params']['face']
                axis = now['total_l'] - now['hub_off']
                self.assertAlmostEqual(math.hypot(x - axis, z), now['pilot'] / 2)
                self.assertTrue(now['bore'] / 2 < y < now['hub_d'] / 2)
                self.assertEqual(c['params']['from'], [axis, 1000, 0])
                self.assertEqual(c['params']['designation'], f"M{now['screw_m']:g}")
                seen.append(c['params']['name'])
        self.assertEqual(seen, ['Tap3', 'Tap4'])

    def test_mirrored_models_fail(self):
        code = 'GEABN0.8-20-5-B-5'
        parts = built(code)
        self.assertEqual(failed(results(code, parts)), set())
        self.assertIn('thread ends at the hub surface (+Y)', failed(results(code, mirrored(parts, 1))))
        found = failed(results(code, mirrored(parts, 0, 14.0)))
        self.assertIn('teeth on the x = 0 face', found)
        self.assertIn('l2 tapped hole axis from the hub end (+X)', found)
        self.assertIn('B: the teeth end, the hub (l1) goes on to +X', found)

    def test_wrong_values_fail(self):
        code = 'GEABN0.8-30-5-B-8'
        for other, row in (('GEABN0.8-30-7-B-8', 'B: the teeth end, the hub (l1) goes on to +X'), ('GEABN0.8-32-5-B-8', 'teeth on the x = 0 face'),
                           ('GEABN0.8-32-5-B-8', 'l2 tapped hole axis from the hub end (+X)'), ('GEABN0.8-30-5-B-6', 'P bore'),
                           ('GEAHBN0.8-30-5-A-8', 'L overall length'), ('GEAHBN0.8-30-5-B-8', 'one tapped hole')):
            self.assertIn(row, failed(results(code, built(other))), (other, row))
        self.assertIn('M3 thread', failed(results('GEABN0.8-35-5-B-8', built('GEABN0.8-36-5-B-8'))))
        self.assertIn('no tapped hole', failed(results('GEAHBN0.8-20-5-B-5', built('GEABN0.8-20-5-B-5'))))


if __name__ == '__main__':
    unittest.main()
