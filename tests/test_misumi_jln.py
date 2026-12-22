"""MISUMI lock nuts for bearings: the printed values, the check on the recipe's own shape, the recipe rows and the two code readers."""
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

ID = 'misumi.jln.lock-nut'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/lock-nut'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['lock-nut']
TAN30 = 1 / math.sqrt(3)

# 2019 US p.1060, typed from the page: No. -> M, pitch, D1, D2, B, d, S, T, weight JLN, weight JLNS.
PRINTED = {10: (10, .75, 18, 13, 4, 14, 3, 2, 3.7, 4.1), 12: (12, 1, 22, 17, 4, 18, 3, 2, 6.4, 6.6), 15: (15, 1, 25, 21, 5, 21, 4, 2, 10, 10.3),
           17: (17, 1, 28, 24, 5, 24, 4, 2, 12.4, 13), 20: (20, 1, 32, 26, 6, 28, 4, 2, 19, 19.5), 25: (25, 1.5, 38, 32, 7, 34, 5, 2, 25, 31.2),
           30: (30, 1.5, 45, 38, 7, 41, 5, 2, 40, 41.1), 35: (35, 1.5, 52, 44, 8, 48, 5, 2, 53, 64.3), 40: (40, 1.5, 58, 50, 9, 53, 6, 2.5, 85, 86.5),
           45: (45, 1.5, 65, 56, 10, 60, 6, 2.5, 119, 121), 50: (50, 1.5, 70, 61, 11, 65, 6, 2.5, 146.5, 147)}
COLUMNS = ('M', 'pitch', 'D1', 'D2', 'B', 'd', 'S', 'T', 'weight_steel', 'weight_stainless')
SLOTS = {'SlotPlusY': '+Y', 'SlotPlusZ': '+Z', 'SlotMinusY': '-Y', 'SlotMinusZ': '-Z'}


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
    return json.loads((PKG / 'lock-nut.recipe.json').read_text())['commands']


def built(code):
    """The recipe's profile [(x, r)] and its slot boxes {name: (low corner, high corner)}, with the row the reader gives for `code`."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in recipe() if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in recipe() if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    numbers = {k: float(v) for k, v in values.items() if k not in ('part_type', 'size_code')}
    at = lambda v: float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}, 'sqrt': math.sqrt}, numbers)
    profile = [(at(x), at(r)) for x, r in next(c['params'] for c in recipe() if c['command'] == 'sketch.line')['points']]
    boxes = {}
    for c in recipe():
        if c['command'] == 'solid.box':
            low = [at(v) for v in c['params']['corner']]
            boxes[c['params']['name']] = (low, [a + at(c['params'][k]) for a, k in zip(low, ('length', 'width', 'height'))])
    return profile, boxes


def measured(profile, boxes):
    """inspect.measure, model.faces and model.edges of the profile revolved about X, less the boxes."""
    (x0, bore), (_, outer), (shoulder, _), (x1, rim), _ = profile

    def reach(r):                                         # the last x with material at radius r
        return x1 if r <= rim else shoulder + (outer - r) / (outer - rim) * (x1 - shoulder)
    faces = [{'cylinder': {'radius': r, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}} for r in (bore, outer)]
    arc = lambda x, r: {'start': [x, r * .6, r * .8], 'mid': [x, r * math.sqrt(.5), r * math.sqrt(.5)], 'end': [x, r * .8, r * .6]}
    edges = [arc(x0, bore), arc(x1, bore), arc(x0, outer), arc(shoulder, outer), arc(x1, rim)]
    volume = 0
    for (a, r), (b, s) in zip(profile, profile[1:] + profile[:1]):
        volume += math.pi * (b - a) * (r * r + r * s + s * s) / 3
    for name, (low, high) in boxes.items():
        axis = 1 if name.endswith('Y') else 2
        across, sign = 3 - axis, 1 if 'Plus' in name else -1
        floor = low[axis] if sign > 0 else -high[axis]
        start, stop = max(low[0], x0), high[0]

        def point(x, along, side):
            p = [x, 0, 0]
            p[axis], p[across] = sign * along, side
            return p
        normal = lambda i: [float(i == k) for k in range(3)]
        faces.append({'plane_normal': normal(axis), 'centroid': point((x0 + x1) / 2, floor, (low[across] + high[across]) / 2)})
        for side in (low[across], high[across]):
            faces.append({'plane_normal': normal(across), 'centroid': point((x0 + x1) / 2, (floor + outer) / 2, side)})
            end = min(stop, reach(math.hypot(floor, side)))
            edges.append({'start': point(start, floor, side), 'mid': point((start + end) / 2, floor, side), 'end': point(end, floor, side)})
        n = 60                                            # midpoint rule: independent of the checker's own integration
        dz = (high[across] - low[across]) / n
        for i in range(n):
            z = low[across] + (i + .5) * dz
            dy = (math.sqrt(outer**2 - z * z) - floor) / n
            volume -= sum(max(0, min(stop, reach(math.hypot(floor + (j + .5) * dy, z))) - start) for j in range(n)) * dy * dz
    size = max(outer, 0)
    return {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': {'min': [x0, -size, -size], 'max': [x1, size, size]}}]}, faces, edges


def results(code, shape=None):
    rows = checker.evaluate(GEN.parse(code), *measured(*(shape or built(code))))
    return {r[1]: r[0] for r in rows.rows}


class Printed(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual({int(k): tuple(r[c] for c in COLUMNS) for k, r in cat.SIZES.items()}, PRINTED)

    def test_the_slot_floors_agree_with_the_slot_depth(self):
        for key, row in cat.SIZES.items():
            self.assertEqual(row['d'], row['D1'] - 2 * row['T'], key)

    def test_materials(self):
        for size in PRINTED:
            self.assertEqual(GEN.parse(f'JLN{size}').material, '1018 carbon steel or equivalent')
            self.assertEqual(GEN.parse(f'JLNS{size}').material, ('303' if size <= 20 else '304') + ' stainless steel')

    def test_properties_follow_the_page(self):
        """The reader states the material, the thread and the weight of its own type."""
        for size, row in PRINTED.items():
            for typ, weight in (('JLN', row[8]), ('JLNS', row[9])):
                props = READER.parse(f'{typ}{size}')[0]['properties']
                self.assertEqual(props['material'], GEN.parse(f'{typ}{size}').material)
                self.assertEqual(float(props['reference_weight'].removesuffix(' g')), weight)
                m, pitch = re.fullmatch(r'M(\d+) x ([0-9.]+), JIS B 0211 6H \(Class 2\)', props['thread_size']).groups()
                self.assertEqual((int(m), float(pitch)), row[:2])


class Shape(unittest.TestCase):
    def test_recipe_rows_are_the_printed_values(self):
        rows = {c['params']['name']: {k: float(v) for k, v in c['params']['values'].items()} for c in recipe() if c['command'] == 'config.row'}
        self.assertEqual(rows, {str(k): dict(zip(('param:thread_d', 'param:outer_d', 'param:face_d', 'param:thickness', 'param:slot_floor_d',
                                                  'param:slot_w'), (v[0], *v[2:7]))) for k, v in PRINTED.items()})

    def test_every_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual([name for name, ok in results(line.code).items() if not ok], [])

    def test_the_chamfer_is_at_the_far_end_only(self):
        """(D1 - D2)/2 is the radial leg; the 30 degrees are measured from the end face, so the axial leg is the shorter one."""
        for size in (10, 30, 50):
            m, _, outer, face, b = PRINTED[size][:5]
            want = [(0, m / 2), (0, outer / 2), (b - (outer - face) / 2 * TAN30, outer / 2), (b, face / 2), (b, m / 2)]
            for got, point in zip(built(f'JLN{size}')[0], want):
                self.assertAlmostEqual(math.dist(got, point), 0)

    def test_every_slot_cuts_past_both_ends_and_the_outside(self):
        for size, (_, _, outer, _, b, floor, width, *_) in PRINTED.items():
            _, boxes = built(f'JLNS{size}')
            self.assertEqual(set(boxes), set(SLOTS))
            for name, (low, high) in boxes.items():
                axis = 1 if name.endswith('Y') else 2
                near, far = (low[axis], high[axis]) if 'Plus' in name else (-high[axis], -low[axis])
                self.assertAlmostEqual(near, floor / 2)
                self.assertGreater(far, outer / 2)
                self.assertTrue(low[0] < 0 and high[0] > b)
                self.assertAlmostEqual(low[3 - axis], -width / 2)
                self.assertAlmostEqual(high[3 - axis], width / 2)

    def test_the_expected_volume_against_a_closed_form(self):
        """A cylinder ring less the chamfer cone, from the two frustums; the slots by the midpoint rule in measured()."""
        for size in PRINTED:
            body = measured(*built(f'JLN{size}'))[0]['bodies'][0]
            self.assertAlmostEqual(checker.volume(GEN.parse(f'JLN{size}')) / body['volume_mm3'], 1, places=5)

    def changed(self, profile=None, slot=None, code='JLN30'):
        """The rows that fail after moving profile points {index: (dx, dr)} or a slot's corners {name: (which corner, axis, by)}."""
        points, boxes = built(code)
        for i, (dx, dr) in (profile or {}).items():
            points[i] = (points[i][0] + dx, points[i][1] + dr)
        for name, moves in (slot or {}).items():
            for corner, axis, by in moves:
                boxes[name][corner][axis] += by
        return {name for name, ok in results(code, (points, boxes)).items() if not ok}

    def test_a_wrong_dimension_fails(self):
        self.assertEqual(self.changed(), set())
        self.assertIn('B thickness', self.changed({2: (.01, 0), 3: (.01, 0), 4: (.01, 0)}))
        self.assertIn('M nominal thread diameter (plain bore)', self.changed({0: (0, -.75), 4: (0, -.75)}))
        self.assertIn('D1 outside diameter', self.changed({1: (0, .01), 2: (0, .01)}))
        self.assertIn('D2 rim diameter of the chamfered end', self.changed({3: (0, .5)}))
        self.assertIn('30 degree outer chamfer, from the end face', self.changed({2: (-.1, 0)}))

    def test_the_chamfer_angle_from_the_axis_instead_of_the_face_fails(self):
        self.assertIn('30 degree outer chamfer, from the end face', self.changed({2: (3.5 * TAN30 - 3.5 / TAN30, 0)}))

    def test_a_mirrored_nut_fails(self):
        points, boxes = built('JLN30')
        body, faces, edges = measured(points, boxes)
        for edge in edges:
            for p in edge.values():
                p[0] = 7 - p[0]
        bad = {r[1] for r in checker.evaluate(GEN.parse('JLN30'), body, faces, edges).rows if not r[0]}
        self.assertIn('no chamfer on the plain end: rim diameter', bad)
        self.assertIn('D2 rim diameter of the chamfered end', bad)

    def test_a_wrong_slot_fails(self):
        self.assertLessEqual({'T depth of the +Y slot, from D1', 'd between the floors of the +Y and -Y slots'},
                             self.changed(slot={'SlotPlusY': [(0, 1, .1)]}))
        self.assertIn('S width of the -Z slot', self.changed(slot={'SlotMinusZ': [(0, 1, -.1)]}))
        self.assertIn('+Z slot centered on the axis', self.changed(slot={'SlotPlusZ': [(0, 1, .1), (1, 1, .1)]}))
        self.assertIn('-Y slot runs from the plain end to the chamfer', self.changed(slot={'SlotMinusY': [(1, 0, -5)]}))
        self.assertIn('+Y slot runs from the plain end to the chamfer', self.changed(slot={'SlotPlusY': [(0, 0, 3)]}))

    def test_a_missing_slot_fails(self):
        points, boxes = built('JLN30')
        del boxes['SlotMinusZ']
        bad = {name for name, ok in results('JLN30', (points, boxes)).items() if not ok}
        self.assertLessEqual({'S width of the -Z slot', 'T depth of the -Z slot, from D1', 'volume of the nominal shape'}, bad)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_number_from_0_to_120_in_every_type(self):
        listed = ', '.join(map(str, PRINTED))
        for typ in ('JLN', 'JLNS', 'JLNK', 'JLNSK'):
            for size in range(121):
                code = f'{typ}{size}'
                got = self.same(code)
                if size not in PRINTED:
                    self.assertEqual(got, (None, f'{code}: No. {size} is not listed (2019 US catalog p.1060); listed: {listed}'))
                elif typ.endswith('K'):
                    self.assertEqual(got, (None, f'{code}: the set with the tooth lock washer is not modeled (2019 US catalog p.1060); '
                                                 f'the nut alone is {typ[:-1]}{size}'))
                else:
                    self.assertEqual(got, (code, None))

    def test_one_spelling_per_part(self):
        for code in ('jln25', 'JLN-25', 'JLN 25'):
            self.assertEqual(self.same(code), ('JLN25', None))
        self.assertEqual(self.same('jlns-10'), ('JLNS10', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 5)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message))

    def test_codes_txt_builds_every_offered_code(self):
        self.assertEqual({l.code for l in GEN.codes() if l.valid}, {f'{t}{n}' for t in ('JLN', 'JLNS') for n in PRINTED})

    def test_garbled_codes_are_read_by_neither(self):
        for code in ('JLN', 'JLNS-', 'JLN1.0', 'JLN10-0.75', 'JLN--10', 'JLN1000', 'XJLN10', 'JLN\u0661\u0660'):
            self.assertEqual(solidcraft(code), (None, 'no template'), code)
            self.assertRegex(python(code)[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)

    def test_letters_in_the_number_are_refused_in_the_same_words(self):
        for code, shown in (('JLN10K', 'JLN10K'), ('jln-10k', 'JLN10K'), ('JLNKS10', 'JLNKS10'), ('JLNS1K', 'JLNS1K'), ('JLNX', 'JLNX'), ('JLNSKK9', 'JLNSKK9')):
            self.assertEqual(self.same(code), (None, f'`{shown}` is not a MISUMI JLN and JLNS lock nuts for bearings ordering code'))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1060)
        for _ in range(1500):
            code = rng.choice(['JLN', 'JLNS', 'JLNK', 'JLNSK', 'jlnsk']) + rng.choice(['', '', '-', ' ', '.', '--']) + rng.choice(['10', '25', '50', '11', '0', '100'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code[:at] + code[at + 1:], code[:at] + rng.choice('-KSN05.') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('JLN25', 'JLNS10'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('lock-nut').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in recipe() if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        for code in ('JLN25', 'JLNS10'):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['size_code'], code)

    def test_proof_compares_only_the_drawn_size(self):
        proof = GEN.module('proof')
        self.assertFalse(proof.drawing('JLN30')['schematic'])
        self.assertTrue(proof.drawing('JLN50')['schematic'])
        self.assertAlmostEqual(proof.drawing('JLN30')['size_mm'][0], 44.7214, places=4)


if __name__ == '__main__':
    unittest.main()
