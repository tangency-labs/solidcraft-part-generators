"""MISUMI spur gears module 1.5: the printed values, the refusals, the two code readers, the recipe and the check."""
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

ID = 'misumi.geahb.spur-gear'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/spur-gear'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['spur-gear']
RECIPE = json.loads((PKG / 'spur-gear.recipe.json').read_text())['commands']

LISTED = [*range(12, 31), 32, 34, 35, 36, 38, 40, 42, 44, 45, 46, 48, 50, 52, 54, 55, 56, 58, 60, 62, 64, 65, 66, 68, 70, 72, 75, 80, 84,
          85, 90, 95, 100, 120]
UNLISTED = [33, 39, 49, 51, 57, 63, 69, 76, 77, 78, 81, 88, 91, 92, 96, 98, 99]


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
    if 'Keyway' not in off:
        box = features['Keyway']
        top, low = at(box['corner'][1]) + at(box['width']), at(box['corner'][2])
        high = low + at(box['height'])
        plane([0, -1, 0], [length / 2, top, (low + high) / 2])
        for z, sign in ((low, 1), (high, -1)):
            plane([0, 0, sign], [length / 2, (bore + top) / 2, z])
    threads = []
    if 'TapDrill' not in off:
        drill = features['TapDrill']
        x = at(drill['base'][0])
        cylinder(at(drill['diameter']) / 2, [x, 0, 0], [0, 1, 0], [x, (bore + at('hub_d') / 2) / 2, 0])
        for name, thread in features.items():
            if name in ('Tap4', 'Tap5', 'Tap6') and name not in off:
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
            self.assertEqual((row['d'], row['D'], row['G']), (1.5 * z, 1.5 * (z + 2), 1.5 * z - 3.75), key)

    def test_the_tooth_counts_and_the_dots(self):
        self.assertEqual(sorted(int(k) for k in cat.SIZES), sorted(LISTED + UNLISTED))
        self.assertEqual([int(k) for k, r in cat.SIZES.items() if r['listed'] == 'yes'], LISTED)
        self.assertEqual([int(k) for k, r in cat.SIZES.items() if r['stainless'] == 'no'], [15, 32, 80])

    def test_hub_lengths_screw(self):
        row = lambda z: tuple(cat.SIZES[str(z)][k] for k in ('H', 'L', 'l1', 'l2', 'M'))
        for z, printed in ((12, (21, 30, 15, 4, 4)), (13, (22.5, 30, 15, 4, 4)), (14, (16, 24, 9, 4, 4)), (17, (21, 24, 9, 4, 4)),
                           (18, (22, 27, 12, 5, 4)), (24, (30, 27, 12, 5, 4)), (25, (30, 27, 12, 5, 5)), (49, (50, 27, 12, 5, 5)),
                           (50, (50, 27, 12, 5, 6)), (58, (50, 27, 12, 5, 6)), (60, (55, 27, 12, 5, 6)), (70, (65, 27, 12, 5, 6)),
                           (100, (65, 27, 12, 5, 6)), (120, (70, 27, 12, 5, 6))):
            self.assertEqual(row(z), printed, z)
        for key, size in cat.SIZES.items():
            self.assertEqual(size['L'], cat.DRAWING['B'] + size['l1'], key)

    def test_bore_ranges(self):
        row = lambda z: tuple(cat.SIZES[str(z)][k] for k in ('straight_min', 'straight_max', 'keyway_min', 'keyway_max'))
        for z, printed in ((12, (6, 12, 8, 8)), (13, (6, 13, 8, 8)), (14, (6, 8, 8, 8)), (15, (6, 12, 8, 12)), (19, (6, 15, 8, 12)),
                           (23, (6, 18, 8, 13)), (30, (6, 24, 8, 19)), (36, (6, 28, 8, 24)), (40, (8, 33, 10, 30)),
                           (52, (8, 38, 10, 33)), (54, (12, 38, 12, 33)), (69, (12, 43, 12, 37)), (100, (12, 50, 12, 44)),
                           (120, (12, 54, 12, 47))):
            self.assertEqual(row(z), printed, z)

    def test_keyway_table(self):
        self.assertNotIn('9N', cat.KEYWAYS)
        got = {k: (r['P'], r['b'], r['t']) for k, r in cat.KEYWAYS.items()}
        for k, printed in (('8N', (8, 3, 1.4)), ('10N', (10, 3, 1.4)), ('10K', (10, 4, 1.8)), ('12N', (12, 4, 1.8)),
                           ('13N', (13, 5, 2.3)), ('18N', (18, 6, 2.8)), ('22N', (22, 6, 2.8)), ('23N', (23, 8, 3.3)),
                           ('31N', (31, 10, 3.3)), ('39N', (39, 12, 3.3)), ('44N', (44, 12, 3.3)), ('45N', (45, 14, 3.8))):
            self.assertEqual(got[k], printed, k)


class Codes(unittest.TestCase):
    REFUSED = {
        'GEAB1.5-33-15-B-8': 'p.1481 has none', 'GEAHB1.5-99-15-A-20': 'p.1481 has none', 'GEAB1.5-31-15-B-8': 'not in the dimension table',
        'GEAB1.5-20-10-B-8': 'face width B is 15', 'GEAS1.5-32-15-B-10': 'GEAB in carbon steel', 'GEAHS1.5-15-15-A-8': 'GEAHB in carbon',
        'GEAKS1.5-80-15-A-12N': 'GEAKB in carbon', 'GEAB1.5-20-15-A-8': 'write -B-', 'GEAB1.5-12-15-A-8': 'write -K-',
        'GEAHB1.5-12-15-B-8': 'selectable: A, K', 'GEAHB1.5-20-15-K-8': 'selectable: A, B', 'GEAB1.5-13-15-B-8': 'selectable: K',
        'GEAKB1.5-20-15-K-8N': 'selectable: A, B', 'GEAKB1.5-20-15-B-9N': 'no 9 mm row',
        'GEAKB1.5-20-15-B-10': 'write 10N', 'GEAKB1.5-20-15-A-10K': 'write 10N', 'GEAKB1.5-20-15-B-13N': '8N to 12N',
        'GEAKB1.5-20-15-B-6.35': 'written with N', 'GEAB1.5-20-15-B-8N': 'without N or K', 'GEAB1.5-20-15-B-17': '6 to 16 mm',
        'GEAHB1.5-40-15-A-6.35': '8 to 33 mm', 'GEAB1.5-20-15-B-6.5': 'not offered with 20 teeth', 'GEAB1.5-020-15-B-8': 'ordering code',
    }

    def test_refusals_say_why_in_both_readers(self):
        for code, words in self.REFUSED.items():
            number, message = python(code)
            self.assertIsNone(number, code)
            self.assertIn(words, message, code)
            self.assertEqual(solidcraft(code), (None, message), code)

    def test_both_readers_agree_on_every_bore_of_every_row(self):
        for i, key in enumerate(cat.SIZES):
            typ = list(cat.TYPES)[i % 12]
            for shape in ('', 'A', 'B', 'K'):
                for bore in ('6', '6.35', '9', '10', '24', '8N', '10K', '12N', '30N', '47N'):
                    code = f'{typ}1.5-{key}-15-' + (shape + '-' if shape else '') + bore
                    self.assertEqual(solidcraft(code), python(code), code)

    def test_the_part_number_examples_of_the_page(self):
        for code, number in (('GEAB1.5-20-15-B-8', 'GEAB1.5-20-15-B-8'), ('GEAKBG1.5-30-15-A-10N', 'GEAKBG1.5-30-15-A-10N'),
                             ('GEAS1.5-12-15-K-8', 'GEAS1.5-12-15-K-8'), ('GEAB1.5-20-15-8', 'GEAB1.5-20-15-B-8'),
                             ('geab1.5-12-15-8', 'GEAB1.5-12-15-K-8')):
            self.assertEqual(python(code), (number, None))
            self.assertEqual(solidcraft(code), (number, None))


class Model(unittest.TestCase):
    def test_static(self):
        source = (PKG / 'generator.rhai').read_text()
        self.assertEqual(rhai_static.check(source), [])
        self.assertEqual(recipe_static.check(PKG), [])

    def test_the_walls_are_positive_for_every_offered_bore(self):
        for key, row in cat.SIZES.items():
            if row['listed'] != 'yes':
                continue
            self.assertLess(row['straight_max'] / 2, row['G'] / 2, key)
            keyway = max((k['P'] / 2 + k['t'] for name, k in cat.KEYWAYS.items()
                          if row['keyway_min'] <= k['P'] <= row['keyway_max']), default=0)
            self.assertLess(keyway, row['G'] / 2, key)
            hub = row['H'] / 2
            self.assertLess(max(row['straight_max'] / 2, keyway), hub, key)

    def test_the_features_of_each_variant(self):
        for code, on in (('GEAHB1.5-20-15-A-8', set()), ('GEAHB1.5-20-15-B-8', {'Hub'}), ('GEAB1.5-20-15-B-8', {'Hub', 'TapDrill', 'Tap4'}),
                         ('GEAB1.5-30-15-B-8', {'Hub', 'TapDrill', 'Tap5'}), ('GEAB1.5-50-15-B-8', {'Hub', 'TapDrill', 'Tap6'}),
                         ('GEAKB1.5-20-15-A-10N', {'Keyway'}), ('GEAKB1.5-20-15-B-10N', {'Keyway', 'Hub', 'TapDrill', 'Tap4'})):
            _, off = solve(code)
            self.assertEqual({'Hub', 'Keyway', 'TapDrill', 'Tap4', 'Tap5', 'Tap6'} - off, on, code)

    def test_keyway_and_tap_in_shape_k(self):
        for code, number in (('GEAKB1.5-12-15-8N', 'GEAKB1.5-12-15-K-8N'), ('GEAKBG1.5-13-15-K-8N', 'GEAKBG1.5-13-15-K-8N')):
            self.assertEqual(python(code), (number, None))
            self.assertEqual(solidcraft(code), (number, None))
            names, off = solve(code)
            self.assertEqual({'Hub', 'Keyway', 'TapDrill', 'Tap4'} & off, set(), code)
            self.assertEqual(names['hub_d'], names['tip_d'], code)
            self.assertEqual(failed(results(code)), set(), code)

    def test_every_row_and_every_code_of_codes_txt_passes(self):
        codes = [line.strip() for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.strip() and line[0] not in '!#']
        self.assertEqual({GEN.parse(c).teeth for c in codes}, set(LISTED))
        for code in codes:
            self.assertEqual(failed(results(code)), set(), code)

    def test_the_tooth_is_the_involute(self):
        for code in ('GEAHB1.5-12-15-A-6', 'GEAHB1.5-42-15-A-10', 'GEAHB1.5-120-15-A-20'):
            gear = GEN.parse(code)
            flanks = checker.flank_edges(gear, built(code)[2])
            self.assertEqual(len(flanks), 2 * gear.teeth)
            self.assertLess(checker.flank_error(gear, flanks), 0.001, code)     # the three points themselves lie on it
            # the pitch-circle tooth thickness of an unshifted gear is half the pitch
            self.assertAlmostEqual(cat.half_angle(gear.teeth, gear.ref_d / 2) * gear.ref_d, math.pi * 1.5 / 2, places=9)

    def test_mirrored_models_fail(self):
        code = 'GEAKB1.5-20-15-B-10N'
        parts = built(code)
        self.assertEqual(failed(results(code, parts)), set())
        found = failed(results(code, mirrored(parts, 1)))
        self.assertIn('t keyway floor above the bore center line (+Y)', found)
        self.assertIn('thread ends at the hub surface (+Y)', found)
        found = failed(results(code, mirrored(parts, 0, 27.0)))
        self.assertIn('teeth on the x = 0 face', found)
        self.assertIn('l2 tapped hole axis from the hub end', found)

    def test_a_tip_or_root_face_at_z_is_not_a_keyway_wall(self):
        """As SolidCraft measures: the face of a tooth (or gap) on +Z reports a normal along Z and a centroid just above y = 0."""
        for code in ('GEAHB1.5-12-15-A-12', 'GEAKB1.5-20-15-A-8N'):
            measurement, faces, edges, threads = built(code)
            tooth = {'surface_type': 'cylinder', 'plane_normal': [0, 0, 1], 'centroid': [7.5, 1e-15, GEN.parse(code).tip_d / 2 - .003]}
            self.assertEqual(failed(results(code, (measurement, faces + [tooth], edges, threads))), set(), code)
        # a real flat there still counts: a keyway on a gear that orders none
        measurement, faces, edges, threads = built('GEAHB1.5-20-15-A-8')
        wall = {'surface_type': 'plane', 'plane_normal': [0, 0, 1], 'centroid': [7.5, 4.5, 1.5]}
        self.assertIn('no keyway', failed(results('GEAHB1.5-20-15-A-8', (measurement, faces + [wall], edges, threads))))

    def test_wrong_values_fail(self):
        code = 'GEAKB1.5-20-15-B-10N'
        for other, row in (('GEAKB1.5-20-15-B-10K', 'b keyway width'), ('GEAKB1.5-20-15-B-10K', 't keyway floor above the bore center line (+Y)'),
                           ('GEAKB1.5-21-15-B-10N', 'teeth on the x = 0 face'), ('GEAKB1.5-20-15-B-12N', 'P bore'),
                           ('GEAKB1.5-20-15-A-10N', 'L overall length')):
            self.assertIn(row, failed(results(code, built(other))), (other, row))
        self.assertIn('M4 thread', failed(results('GEAB1.5-20-15-B-8', built('GEAB1.5-30-15-B-8'))))
        self.assertIn('no tapped hole', failed(results('GEAHB1.5-20-15-B-8', built('GEAB1.5-20-15-B-8'))))


if __name__ == '__main__':
    unittest.main()
