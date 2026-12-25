"""MISUMI ARL rough locators: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.arl.rough-locator'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
VALID = [line.code for line in GEN.codes() if line.valid]


# 2019 US pp.1932, 1935 and 1936, typed from the page: shape -> page, letter, A, numbers of the wide bar, numbers of the narrow bar.
PRINTED = {'inside': ('1932', 'R', '65 90 115 140 165 190 215 240', '075 100 125 150 175 200 225 250', '076 101 126 151 176 201 226 251'),
           'outside': ('1935', 'L', '75 100 125 150 175 200 225 250', '075 100 125 150 175 200 225 250', '076 101 126 151 176 201 226 251'),
           'straight': ('1936', '', '145 170 195 220 245 270 295 320', '145 170 195 220 245 270 298 320', '146 171 196 221 246 271 299 321')}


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


def built(code, **changes):
    """What inspect.measure and model.faces answer for the part SolidCraft should build; `changes` replaces parameters, to make a wrong part."""
    design = rhai_reader.read(GEN.dir, code)[0]
    reply = READERS[design].parse(code)[0]
    steps = commands(design)
    *_, (_, values, _) = history(steps)
    row = next(s['params']['values'] for s in steps if s['command'] == 'config.row' and s['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')})
    names = numbers(values, steps) | changes
    starts = [i for i, s in enumerate(steps) if s['command'] == 'sketch.create']
    ends = [i for i, s in enumerate(steps) if s['command'] == 'solid.extrude']
    bar, slot = [Sketch(steps[a:b + 1], lambda v: number(v, names)) for a, b in zip(starts, ends)]
    faces = bar.walls(1) + slot.walls(-1)
    for w, sign in ((0.0, -1), (bar.length, 1)):
        faces.append({'surface_type': 'plane', 'plane_normal': [sign * float(v) for v in bar.z], 'centroid': bar.place(1, 1, w)})
    volume = abs(bar.area) * bar.length - abs(slot.area) * names['thick_t']
    return [{'name': 'Main', 'closed': True, 'volume_mm3': volume}], faces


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
    def test_every_number_of_the_tables(self):
        wanted = {}
        for shape, (page, letter, lengths, wide, narrow) in PRINTED.items():
            for size, column in (('wide', wide), ('narrow', narrow)):
                for a, spec in zip(lengths.split(), column.split()):
                    for hard in ('', 'H'):
                        wanted[f'ARL-{spec}{letter}{hard}'] = (page, shape, size, int(a), 'yes' if hard else 'no')
        self.assertEqual({k: (r['page'], r['shape'], r['size'], r['A'], r['hardened']) for k, r in cat.SPECS.items()}, wanted)
        self.assertEqual(len(wanted), 96)
        self.assertEqual(sorted(VALID), sorted(wanted))

    def test_the_bar_and_the_drawing(self):
        self.assertEqual({k: (r['T_min'], r['T_max'], r['W'], r['S_min'], r['S_max']) for k, r in cat.SIZES.items()},
                         {'wide': (9, 10, 32, 10.5, 11), 'narrow': (6, 7, 19, 9, 9.5)})
        self.assertEqual(cat.DRAWING, {'arm': 35.0, 'angle': 60.0, 'bend_r': 25.0, 'foot_r': 10.0, 'foot': 100, 'slot': 60.0, 'slot_middle': 45.0})

    def test_the_resin_guide_locators_are_refused(self):
        wanted = {f'ARL-{n:03}{end}' for end in ('RP', 'LP') for n in range(75, 251, 25)} | {f'ARL-{n}P' for n in range(145, 321, 25)}
        self.assertEqual({k for k in cat.REFUSED if k.endswith('P')}, wanted)
        self.assertEqual(set(cat.REFUSED) - wanted, {'ARL-295', 'ARL-295H'})


class Shape(unittest.TestCase):
    CODES = ('ARL-100R', 'ARL-100L', 'ARL-170')

    def test_every_sample_code_passes_its_check(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failed(code, built(code)), set())

    def test_the_height_of_the_bend_starts_where_the_page_draws_it(self):
        """A 100 of the L numbers includes the foot, A 90 of the R numbers does not."""
        self.assertAlmostEqual(checker.Expected(GEN.parse('ARL-100R')).level, 99.5)
        self.assertAlmostEqual(checker.Expected(GEN.parse('ARL-100L')).level, 100)

    def test_a_wrong_dimension_fails(self):
        for code in self.CODES:
            for change, row in (({'height_a': 91}, 'to the center of the bend'), ({'thick_t': 10.1}, 'T, thickness of the bar'), ({'width_w': 31}, 'W, width of the bar'),
                                ({'slot_s': 11.1}, 'S, width of the slot'), ({'arm': 34}, '35.0, start of the bend to the end face'), ({'bend_r': 24}, 'bend, inner radius'),
                                ({'slot_l': 50}, 'S x 60.0, between the centers of the slot ends'), ({'slot_at': 44}, '45.0, middle of the slot to the end of the bar')):
                with self.subTest(code=code, change=change):
                    self.assertTrue(any(name.endswith(row) or name == row for name in failed(code, built(code, **change))))
        for code in self.CODES[:2]:
            self.assertIn('100, inner face of the upright to the end of the foot', failed(code, built(code, foot_l=99)))
            self.assertIn('corner to the foot, inner radius', failed(code, built(code, foot_r=9)))

    def test_swapped_letters_fail(self):
        for code in self.CODES:
            wrong = failed(code, built(code, thick_t=10.75, slot_s=9.5))
            self.assertIn('T, thickness of the bar', wrong)
            self.assertIn('S, width of the slot', wrong)

    def test_the_mirror_image_and_the_other_bend_fail(self):
        for code in self.CODES:
            for k in (0, 2):
                self.assertTrue(failed(code, mirrored(built(code), k)), (code, k))
        self.assertIn('the end is bent toward the foot side', failed('ARL-100R', built('ARL-100L')))
        self.assertIn('the end is bent away from the foot', failed('ARL-100L', built('ARL-100R')))

    def test_a_wide_bar_is_no_narrow_one(self):
        self.assertTrue(failed('ARL-101R', built('ARL-100R')))
        self.assertTrue(failed('ARL-299', built('ARL-298')))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_spellings(self):
        for code in ('ARL-075R', 'arl-075r', 'ARL075R', 'ARL 075R', 'ARL-075R'):
            self.assertEqual(self.same(code), ('ARL-075R', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 12)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_number_up_to_329(self):
        for n in range(330):
            for end in ('', 'H', 'R', 'L', 'LP'):
                code = f'ARL-{n:03}{end}'
                self.assertEqual(self.same(code)[0], code if code in cat.SPECS else None)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1932)
        for _ in range(600):
            code = rng.choice(['ARL', 'ARL', 'arl', 'ANL', 'AR']) + rng.choice(['-', '-', '', ' ', '--', '.']) + rng.choice(VALID)[4:]
            at = rng.randrange(len(code))
            code = rng.choice([code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0O8RLHP.') + code[at:], code + rng.choice('-M0H')])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in VALID:
            reader = READERS[rhai_reader.read(GEN.dir, code)[0]]
            reply = reader.parse(code)[0]
            again = reader.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['part_type'] + '-' + again['spec'], code)


class Recipe(unittest.TestCase):
    def test_each_recipe_ends_on_a_row(self):
        for design in READERS:
            steps = commands(design)
            self.assertEqual(steps[-1]['command'], 'config.activate')
            names = [s['params']['name'] for s in steps if s['command'] == 'config.row']
            self.assertIn(steps[-1]['params']['row'], names)
            self.assertEqual(len(names), 16)

    def test_the_slot_is_cut_through_the_bar(self):
        for design in READERS:
            slot = [s['params'] for s in commands(design) if s['command'] == 'solid.extrude'][1]
            origin = [s['params']['plane']['origin'] for s in commands(design) if s['command'] == 'sketch.create'][1]
            self.assertEqual((slot['operation'], slot['distance']), ('cut', 'thick_t+2'))
            self.assertEqual(origin, ['-thick_t-1', 0, 0] if design == 'arl-straight-locator' else [0, 0, -1])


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
