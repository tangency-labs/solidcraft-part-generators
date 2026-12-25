"""MISUMI ACH6 slotted shims: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.ach6.slotted-shim'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
VALID = [line.code for line in GEN.codes() if line.valid]


def number(value, names):
    if not isinstance(value, str):
        return float(value)
    return float(eval(value, {'__builtins__': {}, 'sqrt': math.sqrt}, names))


def commands(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def circle(p, m, q):
    """(center, radius) of the arc from p through m to q."""
    (ax, ay), (bx, by), (cx, cy) = p, m, q
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    x = ((ax**2 + ay**2) * (by - cy) + (bx**2 + by**2) * (cy - ay) + (cx**2 + cy**2) * (ay - by)) / d
    y = ((ax**2 + ay**2) * (cx - bx) + (bx**2 + by**2) * (ax - cx) + (cx**2 + cy**2) * (bx - ax)) / d
    return (x, y), math.hypot(ax - x, ay - y)


class Sketch:
    """One closed outline of lines and arcs, on its plane, and the length it is extruded."""

    def __init__(self, steps, at):
        plane = steps[0]['params']['plane']
        self.origin, self.x, self.y = [at(v) for v in plane['origin']], plane['x_dir'], plane['y_dir']
        self.z = [self.x[1] * self.y[2] - self.x[2] * self.y[1], self.x[2] * self.y[0] - self.x[0] * self.y[2], self.x[0] * self.y[1] - self.x[1] * self.y[0]]
        self.parts, ends, lines, arcs = [], {}, 0, 0

        def point(p):
            return ends[p] if isinstance(p, str) else (at(p[0]), at(p[1]))
        for step in steps[1:]:
            p = step['params']
            if step['command'] == 'sketch.line':
                points = [point(v) for v in p['points']]
                for a, b in zip(points, points[1:]):
                    lines += 1
                    ends[f'l{lines}.start'], ends[f'l{lines}.end'] = a, b
                    self.parts.append((a, None, b))
            elif step['command'] == 'sketch.arc.three_point':
                arcs += 1
                a, b = point(p['start']), point(p['end'])
                ends[f'a{arcs}.start'], ends[f'a{arcs}.end'] = a, b
                self.parts.append((a, point(p['through']), b))
            elif step['command'] == 'solid.extrude':
                self.length = at(p['distance'])
        for one, two in zip(self.parts, self.parts[1:] + self.parts[:1]):
            assert math.dist(one[2], two[0]) < 1e-9, (one, two)            # the outline is closed, every end on the next start
            assert math.dist(one[0], one[2]) > 1e-6, one
        self.area = sum(a[0] * b[1] - b[0] * a[1] for a, _, b in self.parts) / 2 + sum(self.cap(*p) for p in self.parts if p[1])

    def cap(self, a, m, b):
        """The signed area between an arc and its chord."""
        (x, y), r = circle(a, m, b)
        turn = math.copysign(1, (m[0] - a[0]) * (b[1] - a[1]) - (m[1] - a[1]) * (b[0] - a[0]))      # +1: counterclockwise
        angle = (math.atan2(b[1] - y, b[0] - x) - math.atan2(a[1] - y, a[0] - x)) * turn % (2 * math.pi)
        return turn * r * r * (angle - math.sin(angle)) / 2

    def place(self, a, b, w=0.0):
        return [o + a * x + b * y + w * z for o, x, y, z in zip(self.origin, self.x, self.y, self.z)]

    def direction(self, a, b):
        return [a * x + b * y + 0.0 for x, y in zip(self.x, self.y)]

    def walls(self, sign):
        """The faces an extrusion leaves; sign -1 for a cut, whose walls look into the outline."""
        out, turn = [], math.copysign(1, self.area) * sign
        for a, m, b in self.parts:
            if m:
                (x, y), r = circle(a, m, b)
                out.append({'surface_type': 'cylinder', 'cylinder': {'radius': r, 'origin': self.place(x, y), 'axis': [float(v) for v in self.z]}})
                continue
            du, dv = b[0] - a[0], b[1] - a[1]
            size = math.hypot(du, dv) * turn
            out.append({'surface_type': 'plane', 'plane_normal': self.direction(dv / size, -du / size),
                        'centroid': self.place((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, self.length / 2)})
        return out


def built(code, **changes):
    """What inspect.measure and model.faces answer for the part SolidCraft should build; `changes` replaces parameters, to make a wrong part."""
    reply = READERS['ach6-slotted-shim'].parse(code)[0]
    steps = commands('ach6-slotted-shim')
    values = {s['params']['name']: s['params']['expression'] for s in steps if s['command'] == 'parameters.add' and s['params']['unit'] != 'text'}
    row = next(s['params']['values'] for s in steps if s['command'] == 'config.row' and s['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')})
    names = {k: number(v, {}) for k, v in values.items()} | changes
    start = next(i for i, s in enumerate(steps) if s['command'] == 'sketch.create')
    end = next(i for i, s in enumerate(steps) if s['command'] == 'solid.extrude')
    shim = Sketch(steps[start:end + 1], lambda v: number(v, names))
    faces = shim.walls(1)
    for w, sign in ((0.0, -1), (shim.length, 1)):
        faces.append({'surface_type': 'plane', 'plane_normal': [sign * float(v) for v in shim.z], 'centroid': shim.place(1, 1, w)})
    return [{'name': 'Main', 'closed': True, 'volume_mm3': abs(shim.area) * shim.length}], faces


def results(code, replies=None):
    return {r[1]: r[0] for r in checker.evaluate(GEN.parse(code), *(replies or built(code))).rows}


def failed(code, replies):
    return {name for name, ok in results(code, replies).items() if not ok}


def mirrored(replies, k):
    turn = lambda p: [-v if i == k else v for i, v in enumerate(p)]
    bodies, faces = copy.deepcopy(replies)
    for face in faces:
        if 'cylinder' in face:
            face['cylinder'].update(origin=turn(face['cylinder']['origin']), axis=turn(face['cylinder']['axis']))
        else:
            face.update(plane_normal=turn(face['plane_normal']), centroid=turn(face['centroid']))
    return bodies, faces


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
    def test_the_table_and_the_drawing(self):
        self.assertEqual({k: (r['A'], r['finish'], r['pack_quantity']) for k, r in cat.SPECS.items()},
                         {'ACH602': (.25, 'none', 2), 'ACH605': (.5, 'yellow zinc dichromate', 3), 'ACH610': (1, 'black oxide', 1), 'ACH620': (2, 'none', 1)})
        self.assertEqual(cat.DRAWING, {'width': 110, 'height': 110, 'slot_w': 10.6, 'slot_x': 20, 'pitch': 70, 'slot_y': 20})
        self.assertEqual(sorted(VALID), sorted(cat.SPECS))

    def test_the_pack_is_seven_pieces_and_five_millimeters(self):
        """The heading of the table, `7 Piece / 5 mm Shim Set`, agrees with its rows."""
        self.assertEqual(sum(r['pack_quantity'] for r in cat.SPECS.values()), 7)
        self.assertAlmostEqual(sum(r['pack_quantity'] * r['A'] for r in cat.SPECS.values()), 5)


class Shape(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failed(code, built(code)), set())

    def test_a_wrong_dimension_fails(self):
        for change, row in (({'thick_a': 1.1}, 'A, thickness'), ({'width': 111}, '110.0, left edge to right edge'), ({'height': 109}, '110.0, lower edge to the open edge'),
                            ({'slot_w': 10}, 'left slot: 10.6, width'), ({'slot_w': 10}, 'right slot: radius of the round end'),
                            ({'slot_x': 21}, '20.0, left edge to the left slot'), ({'pitch': 71}, '70.0, left slot to right slot'),
                            ({'slot_y': 21}, 'left slot: 20.0, lower edge to the center of the round end')):
            with self.subTest(change=change):
                self.assertIn(row, failed('ACH610', built('ACH610', **change)))

    def test_swapped_sizes_fail(self):
        wrong = failed('ACH610', built('ACH610', slot_x=70, pitch=20))
        self.assertIn('20.0, left edge to the left slot', wrong)
        self.assertIn('70.0, left slot to right slot', wrong)

    def test_slots_that_open_to_the_other_side_fail(self):
        """The shim is its own mirror image left to right, but not from the lower edge to the open one."""
        self.assertTrue(failed('ACH610', mirrored(built('ACH610'), 1)))

    def test_one_thickness_is_not_another(self):
        self.assertIn('A, thickness', failed('ACH602', built('ACH605')))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_spellings(self):
        for code in ('ACH602', 'ach602', 'ACH602', 'ACH 602', 'ACH-602'):
            self.assertEqual(self.same(code), ('ACH602', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 10)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_number_up_to_999(self):
        for n in range(1000):
            code = f'ACH{n:03}'
            self.assertEqual(self.same(code)[0], code if code in cat.SPECS else None)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1899)
        for _ in range(600):
            code = rng.choice(['ACH', 'ACH', 'ach', 'ACK', 'AH']) + rng.choice(['-', '-', '', ' ', '--', '.']) + rng.choice(VALID)[3:]
            at = rng.randrange(len(code))
            code = rng.choice([code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0O6KIT.') + code[at:], code + rng.choice('-M0H')])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        reader = READERS['ach6-slotted-shim']
        for code in VALID:
            reply = reader.parse(code)[0]
            again = reader.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['part_type'] + '' + again['spec'], code)


class Recipe(unittest.TestCase):
    def test_the_recipe_ends_on_a_row(self):
        steps = commands('ach6-slotted-shim')
        names = [s['params']['name'] for s in steps if s['command'] == 'config.row']
        self.assertEqual((steps[-1]['command'], names), ('config.activate', ['602', '605', '610', '620']))
        self.assertIn(steps[-1]['params']['row'], names)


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
