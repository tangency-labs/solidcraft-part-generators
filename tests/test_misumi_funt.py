"""MISUMI fine U nuts: the printed values, the check, the recipe rows and the two code readers."""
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
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.funt.fine-u-nut'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/fine-u-nut'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['fine-u-nut']

# 2019 US p.1061, typed from the page: M -> (pitch, D, D1, d, T, S, H, tolerance of H, h).
PRINTED = {8: (.75, 16, 12, 13, 1.5, 3, 5.3, .3, 4.3), 10: (.75, 18, 13.5, 14.4, 1.8, 3, 5.2, .3, 4), 12: (1, 22, 17, 18.4, 1.8, 3, 5.4, .3, 4),
           15: (1, 25, 21, 21.4, 1.8, 4, 6.5, .5, 5), 17: (1, 28, 24, 24.2, 1.9, 4, 6.4, .5, 5), 20: (1, 32, 26, 28.4, 1.8, 4, 7.7, .5, 6),
           25: (1.5, 38, 32, 34, 2, 5, 9.1, .5, 7), 30: (1.5, 45, 38, 41, 2, 5, 9.1, .8, 7), 35: (1.5, 52, 44, 48, 2, 5, 10.2, .8, 8),
           40: (1.5, 58, 50, 53, 2.5, 6, 11.2, .8, 9), 45: (1.5, 65, 56, 60, 2.5, 6, 12.5, 1, 10), 50: (1.5, 70, 61, 65, 2.5, 6, 13.5, 1, 11)}
SLOTS = {'SlotTop': (0, 1), 'SlotBottom': (0, -1), 'SlotLeft': (1, 0), 'SlotRight': (-1, 0)}      # the (y, z) side each cutter opens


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


def recipe():
    return json.loads((PKG / 'fine-u-nut.recipe.json').read_text())['commands']


def number(expression, values):
    if not isinstance(expression, str):
        return float(expression)
    names = {**values, 'tan': math.tan, 'deg': math.pi / 180}
    return float(eval(re.sub(r'(\d) deg', r'\1*deg', expression), {'__builtins__': {}}, names))


def built(code):
    """The recipe's numbers with the row and the parameters the reader gives for `code`: the profile (x, radius) and the four cutters."""
    reply = READER.parse(code)[0]
    texts = {c['params']['name']: c['params'] for c in recipe() if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in recipe() if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    given = {**{k.removeprefix('param:'): v for k, v in row['values'].items()}, **reply['parameters']}
    values = {}
    for name, p in texts.items():
        if p['unit'] != 'text':
            values[name] = number(given.get(name, p['expression']), values)
    points = next(c['params'] for c in recipe() if c['command'] == 'sketch.line')['points']
    cutters = {c['params']['name']: {**{k: number(c['params'][k], values) for k in ('length', 'width', 'height')},
                                     'corner': [number(v, values) for v in c['params']['corner']]}
               for c in recipe() if c['command'] == 'solid.box'}
    return [[number(x, values), number(r, values)] for x, r in points], cutters


def measured(profile, cutters):
    """inspect.measure, model.faces and model.edges of the profile revolved about X, less the cutters."""
    outer = max(r for _, r in profile)
    xs = [x for x, _ in profile]
    body = {'closed': True, 'bbox': {'min': [min(xs), -outer, -outer], 'max': [max(xs), outer, outer]}}
    faces = [{'cylinder': {'radius': a[1], 'origin': [a[0], 0, 0], 'axis': [1, 0, 0]}}
             for a, b in zip(profile, profile[1:] + profile[:1]) if abs(a[1] - b[1]) < 1e-9 and a != b]
    at = lambda x, r, degrees: [x, r * math.cos(math.radians(degrees)), r * math.sin(math.radians(degrees))]
    edges = []
    for x, r in profile:
        if r == outer:                                    # arcs between the slots
            edges += [{'start': at(x, r, a + 15), 'mid': at(x, r, a + 45), 'end': at(x, r, a + 75)} for a in (0, 90, 180, 270)]
        else:
            edges.append({'start': at(x, r, 0), 'mid': at(x, r, 180), 'end': at(x, r, 0)})
    rim = [p for p in profile if p[1] == outer]
    seat, step = profile[1], profile[4]

    def ends(radius):
        """Where a line parallel to X at this radius enters and leaves the main body, on its two chamfers."""
        left = seat[0] + (radius - seat[1]) / (outer - seat[1]) * (rim[0][0] - seat[0]) if outer > seat[1] else seat[0]
        return left, step[0] - (radius - step[1]) / (outer - step[1]) * (step[0] - rim[1][0])
    for name, box in cutters.items():
        side = SLOTS[name]
        low = [box['corner'][1], box['corner'][2]]
        high = [low[0] + box['width'], low[1] + box['height']]
        axis = 0 if side[0] else 1
        floor = low[axis] if side[axis] > 0 else high[axis]
        assert max(abs(low[axis]), abs(high[axis])) > outer, name + ' is not open to the outside'
        for wall in (low[1 - axis], high[1 - axis]):
            for distance in (floor, math.copysign(math.sqrt(outer**2 - wall**2), floor)):
                y, z = (distance, wall) if axis == 0 else (wall, distance)
                left, right = ends(math.hypot(y, z))
                left, right = max(left, box['corner'][0]), min(right, box['corner'][0] + box['length'])
                edges.append({'start': [left, y, z], 'mid': [(left + right) / 2, y, z], 'end': [right, y, z]})
    # The seam of a round face is a straight edge too and must not be taken for a slot.
    edges.append({'start': [0, profile[0][1], 0], 'mid': [1, profile[0][1], 0], 'end': [2, profile[0][1], 0]})
    return {'bodies': [body]}, faces, edges


def failed(code, change=None):
    profile, cutters = built(code)
    if change:
        change(profile, cutters)
    rows = checker.evaluate(GEN.parse(code), *measured(profile, cutters))
    return {r[1] for r in rows.rows if not r[0]}


class Printed(unittest.TestCase):
    def test_sizes(self):
        got = {int(k): tuple(float(r[c]) for c in ('pitch', 'D', 'D1', 'd', 'T', 'S', 'H', 'H_tol', 'h')) for k, r in cat.SIZES.items()}
        self.assertEqual(got, PRINTED)
        for key, row in cat.SIZES.items():
            self.assertEqual((row['M'], row['thread'], row['perpendicularity']), (key, f"{key} x {row['pitch']}", '0.05'))

    def test_d_is_the_diameter_across_the_slot_bottoms(self):
        """The drawing prints the letter d on two features; only this one fits the table."""
        for key, row in cat.SIZES.items():
            self.assertAlmostEqual(float(row['d']) + 2 * float(row['T']), float(row['D']), msg=key)

    def test_types_and_drawing_labels(self):
        self.assertEqual({k: (t['material'], t['hardness'], t['ring_material']) for k, t in cat.TYPES.items()},
                         {'FUNT': ('1018 carbon steel equivalent', 'none printed', '301 stainless steel'),
                          'FUNTC': ('1045 carbon steel or equivalent, thermal refined', '22-28 HRC', '301 stainless steel'),
                          'FUNTS': ('304 stainless steel', 'none printed', '301 stainless steel')})
        self.assertEqual(cat.DRAWING, {'D_lower': -.5, 'D1_lower': -.5, 'd_lower': -.5, 'S_tol': .2, 'chamfer_angle': 30, 'slots': 4,
                                       'opening_parts': 3, 'ring_parts': 3})


class Shape(unittest.TestCase):
    def test_recipe_rows_are_the_printed_values(self):
        rows = {c['params']['name']: {k: float(v) for k, v in c['params']['values'].items()} for c in recipe() if c['command'] == 'config.row'}
        self.assertEqual(rows, {str(m): {'param:thread_d': m, 'param:outer_d': D, 'param:face_d': D1, 'param:slot_d': d, 'param:slot_w': S,
                                         'param:height': H, 'param:body_h': h} for m, (_, D, D1, d, _, S, H, _, h) in PRINTED.items()})

    def test_every_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_the_profile_of_a_small_and_a_large_nut(self):
        """Followed by hand from the page: 30 degrees from the end face gives an axial leg of (D - D1) / 2 x tan 30."""
        for code, leg, want in (('FUNT8', 1.154701, [(0, 4), (0, 6), (None, 8), (None, 8), (4.3, 6), (5.3, 6)]),
                                ('FUNTS50', 2.598076, [(0, 25), (0, 30.5), (None, 35), (None, 35), (11, 30.5), (13.5, 30.5)])):
            profile, _ = built(code)
            want[2], want[3] = (leg, want[2][1]), (want[4][0] - leg, want[3][1])
            for got, expected in zip(profile, want):
                self.assertAlmostEqual(got[0], expected[0], 5)
                self.assertAlmostEqual(got[1], expected[1], 5)

    def test_the_slots_miss_the_seat_face_and_the_clamp(self):
        for key, row in cat.SIZES.items():
            self.assertGreater(float(row['d']), float(row['D1']), key)

    def test_the_two_chamfers_leave_a_rim(self):
        for key in cat.SIZES:
            profile, _ = built('FUNT' + key)
            self.assertGreater(profile[3][0] - profile[2][0], .5, key)

    def test_a_wrong_dimension_fails(self):
        def move(indexes, axis, by):
            def change(profile, cutters):
                for i in indexes:
                    profile[i][axis] += by
            return change

        def cutter(name, edit):
            return lambda profile, cutters: edit(cutters[name])

        def shallow(box):
            box['corner'][2] += .1

        def wide(box):
            box['width'] += .1
            box['corner'][1] -= .05

        def aside(box):
            box['corner'][1] += .5

        def short(box):
            box['length'] = 3

        self.assertIn('H overall height', failed('FUNT20', move((5, 6), 0, .1)))
        self.assertIn('h height of the main body', failed('FUNT20', move((3, 4), 0, .1)))
        self.assertIn('D outer diameter', failed('FUNT20', move((2, 3), 1, .05)))
        self.assertEqual(failed('FUNT20', move((2, 3), 0, .1)), {'30 degree chamfer, seat side'})
        self.assertIn('D1 seat face diameter', failed('FUNT20', move((1,), 1, .05)))
        self.assertIn('M nominal thread hole (M20 x 1.0)', failed('FUNT20', move((0, 8), 1, -.5)))
        self.assertIn('T slot depth, +Z', failed('FUNT20', cutter('SlotTop', shallow)))
        self.assertIn('d across the slot bottoms, Z', failed('FUNT20', cutter('SlotTop', shallow)))
        self.assertEqual(failed('FUNT20', cutter('SlotBottom', wide)), {'S slot width, -Z'})
        self.assertIn('S slot width, +Z', failed('FUNT20', cutter('SlotTop', aside)))
        self.assertEqual(failed('FUNT20', cutter('SlotTop', short)), {'the slot runs through the main body, +Z'})
        self.assertIn('slots at 90 degrees', failed('FUNT20', lambda profile, cutters: cutters.pop('SlotLeft')))

    def test_a_chamfer_measured_from_the_axis_fails(self):
        """30 degrees from the axis instead of the end face: the legs change places."""
        def change(profile, cutters):
            leg = (profile[2][1] - profile[1][1]) / math.tan(math.radians(30))
            profile[2][0], profile[3][0] = min(leg, 2.9), max(6 - leg, 3.1)
        self.assertEqual(failed('FUNT20', change), {'30 degree chamfer, seat side'})

    def test_a_nut_turned_around_fails(self):
        def change(profile, cutters):
            height = profile[5][0]
            turned = [[height - x, r] for x, r in profile]
            profile[:] = [turned[i] for i in (7, 5, 3, 2, 1, 1, 0, 0, 8)]
        self.assertIn('h height of the main body', failed('FUNT20', change))

    def test_appearance_is_never_counted_as_a_pass(self):
        rows = checker.evaluate(GEN.parse('FUNT20'), *measured(*built('FUNT20'))).rows
        self.assertEqual([r[1] for r in rows if r[0] == 'GAP'], ['clamp outer diameter', 'clamp opening', 'friction ring thickness',
                                                                 'perpendicularity of the seat face'])
        for row in rows:
            if row[1] in ('clamp opening', 'friction ring thickness', 'clamp outer diameter'):
                self.assertAlmostEqual(float(row[2]), float(row[3]), 2, row[1])      # the recipe follows data/drawing.csv


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_printed_code_and_no_other_size(self):
        for typ in cat.TYPES:
            for m in range(1, 100):
                got = self.same(f'{typ}{m}')
                self.assertEqual(got[1] is None, m in PRINTED, (typ, m))
        self.assertEqual(sum(1 for l in GEN.codes() if l.valid), 36)

    def test_one_spelling_per_part(self):
        for code in ('FUNTC10', 'funtc10', 'FUNTC-10', 'FUNTC 10'):
            self.assertEqual(self.same(code), ('FUNTC10', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 10)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_a_near_code_is_named_and_a_far_one_is_not(self):
        for code, meant in (('FUNTM10', 'FUNT10'), ('FUNTSM8', 'FUNTS8'), ('FUNT010', 'FUNT10'), ('FUNT12X1', 'FUNT12'), ('FUNT12X1.0', 'FUNT12'),
                            ('FUNTCM25X1.5', 'FUNTC25'), ('FUNT-S-50', 'FUNTS50')):
            self.assertTrue(self.same(code)[1].endswith(f': did you mean {meant}?'), code)
        for code in ('FUNT12X1.5', 'FUNTM11', 'FUNT0', 'FUNTX', 'FUNT10X', 'FUNT10X0.75X', 'FUNTS', 'FUNTCS10', 'FUNT10.'):
            self.assertNotIn('did you mean', self.same(code)[1], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1061)
        for _ in range(700):
            code = (rng.choice([*cat.TYPES, 'funts', 'FUNTU']) + rng.choice(['', '', '-', ' ', 'M', '0', '--', '-C-'])
                    + rng.choice([*cat.SIZES, '9', '100']) + rng.choice(['', '', '', 'X0.75', 'X1', 'X1.0', 'X1.5', '-1', '.0']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-CSMX0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('FUNT10', 'FUNTC8', 'FUNTS50'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('fine-u-nut').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in recipe() if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        """fields() gives the values resolve() stored, so an edited part keeps its code."""
        for code in ('FUNT10', 'FUNTS45'):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['size_code'], code)

    def test_part_properties(self):
        props = READER.parse('FUNTC30')[0]['properties']
        self.assertEqual((props['material'], props['hardness'], props['thread_size'], props['h_tolerance']),
                         ('1045 carbon steel or equivalent, thermal refined', '22-28 HRC', 'M30 x 1.5, JIS 6H (class 2)', '+-0.8 mm'))
        self.assertIn('appearance, approximate', props['description'])

    def test_proof_drawing_is_scaled_to_the_printed_diameter(self):
        proof = GEN.module('proof')
        spec = proof.drawing('FUNT20')
        self.assertEqual(spec['size_mm'], (32, 32))
        self.assertTrue(spec['schematic'])
        build = {'properties': {'bodies': [{'bbox': {'min': [0, -16, -16], 'max': [7.7, 16, 16]}}]}}
        for row in proof.dimensions('FUNT20', None, None, build):
            self.assertLessEqual(abs(row['ours'] - row['printed']), row['tol'], row['item'])


if __name__ == '__main__':
    unittest.main()
