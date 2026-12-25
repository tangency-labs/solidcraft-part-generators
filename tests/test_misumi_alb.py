"""MISUMI ALB L wide blocks: the printed values, the check, the recipe rows and the two code readers."""
import copy
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

ID = 'misumi.alb.l-wide-block'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
VALID = [line.code for line in GEN.codes() if line.valid]


# 2019 US pp.1892-1894, typed from the page: specifications (A-36, 304) -> page, holes, series, M/N of the base, MA/NA of the upright leg, D, DA.
PRINTED = {'100M 101M': ('1892', 'three', 25, 'M10', 'M10', '8F7', '8F7'), '102M 103M': ('1892', 'three', 25, 'M10', 'N11', '8F7', '8F7'),
           '570M 571M': ('1892', 'three', 20, 'M8', 'M8', '8F7', '8H6'), '572M 573M': ('1892', 'three', 20, 'M8', 'N9', '8F7', '8H6'),
           '115M 116M': ('1893', 'standard', 25, 'N11', 'M10', '8F7', '8F7'), '415M 416M': ('1893', 'standard', 20, 'N9', 'M8', '6H6', '6H6'),
           '531M 532M': ('1893', 'standard', 20, 'N9', 'M8', '8H6', '8H6'), '110M 111M': ('1894', 'opposite', 25, 'M10', 'M10', '8F7', '8F7'),
           '112M 113M': ('1894', 'opposite', 25, 'N11', 'M10', '8F7', '8F7'), '410M 411M': ('1894', 'opposite', 20, 'M8', 'M8', '6H6', '6H6'),
           '412M 413M': ('1894', 'opposite', 20, 'N9', 'M8', '6H6', '6H6'), '521M 522M': ('1894', 'opposite', 20, 'M8', 'M8', '8H6', '8H6'),
           '523M 524M': ('1894', 'opposite', 20, 'N9', 'M8', '8H6', '8H6')}


def number(value, names):
    if not isinstance(value, str):
        return float(value)
    return float(eval(value, {'__builtins__': {}, 'sqrt': math.sqrt, 'min': min, 'max': max}, names))


def commands(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def crossings(outline, k, value):
    """Where the line at `value` passes the sides of the outline (X, Z points), along X (k = 0) or Z (k = 1)."""
    other, hits = 1 - k, []
    for a, b in zip(outline, outline[1:] + outline[:1]):
        if (a[other] - value) * (b[other] - value) < 0:
            hits.append(a[k] + (b[k] - a[k]) * (value - a[other]) / (b[other] - a[other]))
    return sorted(hits)


class Solid:
    """The recipe's own steps as plain geometry: one prism along Y, round bores and threads."""

    def __init__(self, steps, values, suppressed, homes=()):
        at = lambda v: number(v, values)
        self.bores, self.threads, self.homes, plane = {}, [], dict(homes), None
        for step in steps:
            p = step['params']
            if p.get('name') in suppressed:
                continue
            if step['command'] == 'solid.box':
                x, y, z = map(at, p['corner'])
                dx, dy, dz = at(p['length']), at(p['width']), at(p['height'])
                self.outline, self.reach = [(x, z), (x + dx, z), (x + dx, z + dz), (x, z + dz)], (y, y + dy)
            elif step['command'] == 'sketch.create':
                plane = p['plane']
                assert (plane['x_dir'], plane['y_dir']) == ([0, 0, 1], [1, 0, 0])            # so the sketch looks along +Y
            elif step['command'] == 'sketch.line':
                assert p['closed']
                self.outline = [(at(b) + at(plane['origin'][0]), at(a) + at(plane['origin'][2])) for a, b in p['points']]
            elif step['command'] == 'solid.extrude':
                start = at(plane['origin'][1])
                self.reach = (start, start + at(p['distance']))
            elif step['command'] == 'solid.cylinder':
                self.bores[p['name']] = (p['axis'], [at(v) for v in p['base']], at(p['height']), at(p['diameter']) / 2)
            elif step['command'] == 'solid.thread':
                self.threads.append((p['designation'], p['name']))

    def wall(self, name):
        """(low, high) of the wall a bore leaves along its axis, and which of its two ends stop inside the material."""
        axis, base, height, radius = self.bores[name]
        k = 'XYZ'.index(axis)
        low, high = base[k], base[k] + height
        if axis == 'Y':
            inside = {self.reach}
            assert all(len(crossings(self.outline, 0, base[2] + d)) >= 2 for d in (-radius, 0, radius))
        else:
            inside = set()
            for d in (-radius, 0, radius):                # the whole circle meets the same two flat faces
                hits = crossings(self.outline, k // 2, (base[2] if axis == 'X' else base[0]) + d)
                inside.add(next((a, b) for a, b in zip(hits[::2], hits[1::2]) if a < high and b > low))
            assert self.reach[0] < base[1] - radius and base[1] + radius < self.reach[1]
        assert len({(round(a, 6), round(b, 6)) for a, b in inside}) == 1, (name, inside)
        a, b = next(iter(inside))
        assert low < a or high > b, f'{name} opens nowhere'
        return (max(low, a), min(high, b)), (low > a, high < b)

    def bore_at(self, point):
        """The bore whose wall holds the point."""
        found = []
        for name, (axis, base, _, radius) in self.bores.items():
            k = 'XYZ'.index(axis)
            u, v = [i for i in range(3) if i != k]
            low, high = self.wall(name)[0]
            if abs(math.hypot(point[u] - base[u], point[v] - base[v]) - radius) < 1e-6 and low < point[k] < high:
                found.append(name)
        assert len(found) == 1, (point, found)
        return found[0]

    def replies(self):
        """What inspect.measure, model.faces, model.edges and model.threads answer."""
        faces, edges, threads = [], [], []
        pairs = list(zip(self.outline, self.outline[1:] + self.outline[:1]))
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in pairs) / 2
        turn, middle = math.copysign(1, area), sum(self.reach) / 2
        for a, b in pairs:
            dx, dz = b[0] - a[0], b[1] - a[1]
            size = math.hypot(dx, dz) * turn
            faces.append(flat([dz / size, 0, -dx / size], [(a[0] + b[0]) / 2, middle, (a[1] + b[1]) / 2]))
        faces += [flat([0, -1, 0], [0, self.reach[0], 0]), flat([0, 1, 0], [0, self.reach[1], 0])]
        volume = abs(area) * (self.reach[1] - self.reach[0])
        for name, (axis, base, _, radius) in self.bores.items():
            k = 'XYZ'.index(axis)
            u, v = [i for i in range(3) if i != k]
            (low, high), stops = self.wall(name)
            volume -= math.pi * radius ** 2 * (high - low)
            along = [float(i == k) for i in range(3)]
            faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': put(base, k, low), 'axis': along}})
            for place, inside, sign in ((low, stops[0], 1), (high, stops[1], -1)):
                near, far = put(base, k, place), put(base, k, place)
                near[u] += radius
                far[u] -= radius
                edges.append({'start': near, 'mid': far, 'end': near})
                if inside:
                    faces.append(flat([sign * c for c in along], put(base, k, place)))
        for size, thread in self.threads:
            name = self.homes[thread]
            axis, base = self.bores[name][:2]
            k = 'XYZ'.index(axis)
            low, high = self.wall(name)[0]
            threads.append({'designation': size, 'axis_point': put(base, k, low), 'axis': [float(i == k) for i in range(3)],
                            'start': 0, 'end': high - low})
        return [{'name': 'Main', 'closed': True, 'volume_mm3': volume}], faces, edges, threads


def flat(normal, center):
    return {'surface_type': 'plane', 'plane_normal': normal, 'centroid': center}


def put(point, k, value):
    out = [float(v) for v in point]
    out[k] = value
    return out


def moved(replies, turn):
    """The same answers with every point and direction passed through `turn`."""
    bodies, faces, edges, threads = copy.deepcopy(replies)
    for face in faces:
        if 'cylinder' in face:
            face['cylinder'].update(origin=turn(face['cylinder']['origin']), axis=turn(face['cylinder']['axis']))
        else:
            face.update(plane_normal=turn(face['plane_normal']), centroid=turn(face['centroid']))
    edges = [{name: turn(point) for name, point in edge.items()} for edge in edges]
    for thread in threads:
        thread.update(axis_point=turn(thread['axis_point']), axis=turn(thread['axis']))
    return bodies, faces, edges, threads


def mirrored(replies, k):
    """The mirror image: every coordinate along axis k changes sign."""
    return moved(replies, lambda p: [-v if i == k else v for i, v in enumerate(p)])


def history(steps):
    """(step index, parameter texts, suppressed features) before every step."""
    values, suppressed = {}, set()
    for i, step in enumerate(steps):
        yield i, dict(values), set(suppressed)
        p = step['params']
        if step['command'] in ('parameters.add', 'parameters.change'):
            values[p['name']] = p['expression']
        elif step['command'] == 'timeline.suppress':
            (suppressed.add if p['suppressed'] else suppressed.discard)(p['feature'])


def numbers(values, steps):
    texts = {s['params']['name'] for s in steps if s['command'] == 'parameters.add' and s['params']['unit'] == 'text'}
    return {k: number(v, {}) for k, v in values.items() if k not in texts}


def homes(steps):
    """{thread: the bore its wall point picks at that step}: SolidCraft keeps the face, also when a row moves or resizes it."""
    return {steps[i]['params']['name']: Solid(steps[:i], numbers(values, steps), suppressed).bore_at(steps[i]['params']['faces'][0]['point'])
            for i, values, suppressed in history(steps) if steps[i]['command'] == 'solid.thread'}


def built(code, **changes):
    """The part SolidCraft should build for `code`; `changes` replaces parameters, to make a wrong part."""
    design = rhai_reader.read(GEN.dir, code)[0]
    reply = READERS[design].parse(code)[0]
    steps = commands(design)
    *_, (_, values, _) = history(steps)
    row = next(s['params']['values'] for s in steps if s['command'] == 'config.row' and s['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')})
    values.update({k: str(v) for k, v in reply['parameters'].items()})
    suppressed = {k.removeprefix('suppress:') for k, v in row.items() if k.startswith('suppress:') and v}
    values = numbers(values, steps) | changes
    return Solid(steps, values, suppressed, homes(steps))


def results(code, replies=None):
    rows = checker.evaluate(GEN.parse(code), *(replies or built(code).replies()))
    return {r[1]: r[0] for r in rows.rows}


def failed(code, replies):
    return {name for name, ok in results(code, replies).items() if not ok}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


class Printed(unittest.TestCase):
    def test_every_specification_of_the_tables(self):
        wanted = {f'ALB{spec}': (*row, material) for pair, row in PRINTED.items() for spec, material in zip(pair.split(), ('A36', '304'))}
        self.assertEqual({k: (r['page'], r['form'], r['series'], r['base_hole'], r['upright_hole'], r['base_dowel'], r['upright_dowel'], r['material'])
                          for k, r in cat.SPECS.items()}, wanted)
        self.assertEqual(len(wanted), 26)
        self.assertEqual(sorted(VALID), sorted(wanted))
        self.assertEqual({k: r['page'] for k, r in cat.REFUSED.items()},
                         {f'ALB{n}': page for page, all_ in (('1892', range(100, 104)), ('1893', (115, 116)), ('1894', range(110, 114))) for n in all_})

    def test_outline_and_places(self):
        self.assertEqual({k: (r['outer'], r['inner'], r['free']) for k, r in cat.SERIES.items()}, {'25': (32.5, 13, 12.5), '20': (35, 15, 10)})
        self.assertEqual({k: (r['low_y'], r['high_y'], str(r['selection_y'])) for k, r in cat.FORMS.items()},
                         {'three': (9, 39, '15'), 'standard': (24, 39, '-15|15'), 'opposite': (9, 54, '15|45')})
        self.assertEqual(cat.DRAWING, {'dowel_2': 30.0, 'overall': 45.0, 'chamfer': 1.5})
        self.assertEqual({k: (r['nominal'], r['lower'], r['upper']) for k, r in cat.DOWELS.items()},
                         {'8F7': (8, .013, .028), '8H6': (8, 0, .009), '6H6': (6, 0, .008)})
        self.assertEqual({k: (r['kind'], r['diameter']) for k, r in cat.SELECTION.items()},
                         {'M10': ('tapped', 8.5), 'M8': ('tapped', 6.8), 'N11': ('through', 11), 'N9': ('through', 9)})

    def test_both_legs_add_up_to_the_printed_45(self):
        for row in cat.SERIES.values():
            self.assertEqual(row['outer'] + row['free'], cat.DRAWING['overall'])


class Shape(unittest.TestCase):
    def test_a_wrong_dimension_fails(self):
        for code, change, row in (('ALB110M', {'outer': 33}, '45.0 overall, X'), ('ALB110M', {'inner': 12}, 'thickness of the base'),
                                  ('ALB110M', {'free': 13}, '45.0 overall, Z'), ('ALB110M', {'chamfer': 1}, '1.5 x 45 degrees at the outer lower corner'),
                                  ('ALB110M', {'high_y': 53}, 'width along the holes'), ('ALB110M', {'far_y': 44}, 'base: selection hole at 45: Y of its axis'),
                                  ('ALB115M', {'near_y': 14}, 'upright leg: selection hole at -15: Y of its axis'), ('ALB110M', {'dowel_2': 31}, 'upright leg: dowel hole at 30.000: Y of its axis'),
                                  ('ALB570M', {'up_dowel_d': 8.0205}, 'upright leg: first dowel hole: diameter'), ('ALB570M', {'base_dowel_d': 8.0045}, 'base: first dowel hole: diameter'),
                                  ('ALB112M', {'base_sel_d': 9}, 'base: selection hole at 15: diameter')):
            with self.subTest(code=code, change=change):
                self.assertIn(row, failed(code, built(code, **change).replies()))

    def test_the_legs_are_not_exchanged(self):
        """102M has M10 in the base and 11 through in the upright leg; turning the part over its corner exchanges them."""
        for code in ('ALB102M', 'ALB570M', 'ALB115M'):
            turned = moved(built(code).replies(), lambda p: [p[2], p[1], p[0]])
            self.assertTrue(failed(code, turned), code)

    def test_the_mirror_image_fails(self):
        for code in ('ALB115M', 'ALB531M', 'ALB110M', 'ALB412M'):
            for k in (0, 1, 2):
                self.assertTrue(failed(code, mirrored(built(code).replies(), k)), (code, k))

    def test_standard_and_opposite_are_not_the_same_part(self):
        for code, other in (('ALB115M', 'ALB112M'), ('ALB415M', 'ALB412M'), ('ALB531M', 'ALB523M')):
            self.assertTrue(failed(code, built(other).replies()), code)
            self.assertTrue(failed(other, built(code).replies()), other)

    def test_a_missing_or_wrong_thread_fails(self):
        bodies, faces, edges, threads = built('ALB110M').replies()
        self.assertEqual(len(threads), 4)
        self.assertIn('threads', failed('ALB110M', (bodies, faces, edges, threads[1:])))
        for thread in threads:
            thread['designation'] = 'M8'
        self.assertIn('base: selection hole at 45: thread', failed('ALB110M', (bodies, faces, edges, threads)))

    def test_the_tap_drill_is_never_a_pass(self):
        self.assertEqual(results('ALB110M')['base: selection hole at 15: tap drill'], checker.GAP)


class Codes(unittest.TestCase):
    def same(self, code):
        """Both readers: the same part, or the same words. A specification the pages do not print is no choice of the template."""
        theirs, ours = solidcraft(code), python(code)
        if theirs == (None, 'no template'):
            self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a MISUMI ALB L wide block ordering code$', code)
        else:
            self.assertEqual(theirs, ours, code)
        return ours

    def test_spellings(self):
        for code in ('ALB110M', 'alb110m', 'ALB 110M', 'ALB-110M'):
            self.assertEqual(self.same(code), ('ALB110M', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 12)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_number_up_to_999(self):
        for n in range(1000):
            for code in (f'ALB{n:03}', f'ALB{n:03}M'):
                self.assertEqual(self.same(code)[0], code if code in cat.SPECS else None)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1892)
        for _ in range(600):
            code = rng.choice(['ALB', 'ALB', 'alb', 'ALL', 'AB']) + rng.choice(['-', '', '', ' ', '--', '.']) + rng.choice([*VALID, *cat.REFUSED])[3:]
            at = rng.randrange(len(code))
            code = rng.choice([code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0O8MA.') + code[at:], code + rng.choice('-M0H')])
            self.same(code)

    def test_a_design_reads_back_as_its_code(self):
        reader = READERS['alb-l-wide-block']
        for code in VALID:
            reply = reader.parse(code)[0]
            again = reader.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['part_type'] + again['spec'], code)


class Recipe(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failed(code, built(code).replies()), set())

    def test_every_thread_finds_its_wall_when_the_recipe_is_built(self):
        """At its own step the hole exists with the tap drill of that size, nothing hides it, and `from` lies beyond the open end."""
        for design in READERS:
            steps = commands(design)
            for i, values, suppressed in history(steps):
                if steps[i]['command'] != 'solid.thread':
                    continue
                p = steps[i]['params']
                with self.subTest(design=design, thread=p['name']):
                    solid = Solid(steps[:i], numbers(values, steps), suppressed)
                    bore = solid.bore_at(p['faces'][0]['point'])
                    self.assertAlmostEqual(2 * solid.bores[bore][3], cat.SELECTION[p['designation']]['diameter'])
                    self.assertTrue(all(isinstance(v, (int, float)) for v in p['from'] + p['faces'][0]['point']))
                    k = 'XYZ'.index(solid.bores[bore][0])
                    (low, high), stops = solid.wall(bore)
                    self.assertTrue(p['from'][k] < low - 100 if not stops[0] else p['from'][k] > high + 100)
                    self.assertEqual(steps[i + 1], {'command': 'timeline.suppress', 'params': {'feature': p['name'], 'suppressed': True}})

    def test_the_recipe_ends_on_a_row(self):
        for design in READERS:
            steps = commands(design)
            self.assertEqual(steps[-1]['command'], 'config.activate')
            self.assertIn(steps[-1]['params']['row'], [s['params']['name'] for s in steps if s['command'] == 'config.row'])
            self.assertLessEqual(sum(s['command'] == 'parameters.add' for s in steps), 64)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in READERS:
            written = GEN.module('tables').tables(design)
            folder = GEN.dir / 'parametric' / design / 'tables'
            self.assertEqual(set(written), {p.name for p in folder.glob('*.csv')})
            for name, rows in written.items():
                with (folder / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipes_and_readers_are_sound(self):
        for design in READERS:
            package = GEN.dir / 'parametric' / design
            self.assertEqual(recipe_static.check(package), [])
            self.assertNotIn('g', [s['params']['name'] for s in commands(design) if s['command'] == 'parameters.add'])
            text = (package / 'generator.rhai').read_text()
            self.assertEqual(rhai_static.check(text), [])
            for name, depth, limit in rhai_static.nesting(text):
                self.assertLessEqual(depth, limit, name)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in VALID:
            self.assertEqual(registry.find(code).id, ID)


if __name__ == '__main__':
    unittest.main()
