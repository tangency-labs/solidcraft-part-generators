"""MISUMI crowned mold bearings: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.umbbr.mold-bearing'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/umbbr-mold-bearing'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['umbbr-mold-bearing']

# 2019 US p.1170, typed from the page: d-D -> (B, D1, r, R, bearing) and (B, D1, B1, r, R, bearing).
SHAPE_A = {'3-12': (3, 7, .1, 5, 'W683ZZA'), '4-13': (4, 9, .15, 5, 'W684AX50ZZ'), '4-16': (5, 13, .2, 5, '624ZZ'), '5-16': (5, 13, .2, 5, 'WBC5-13ZZ'),
           '5-20': (5, 16, .3, 5, '625ZZ'), '6-20': (5, 15, .2, 5, '696ZZ'), '6-28': (6, 19, .3, 5, '626ZZ'), '8-28': (7, 22, .3, 5, '608ZZ')}
SHAPE_B = {'8-30': (11, 22, 7, .3, 15, '608ZZ'), '10-30': (11, 26, 8, .3, 15, '6000ZZ'), '10-40': (11, 30, 9, .6, 15, '6200ZZ'),
           '15-40': (12, 32, 9, .3, 15, '6002ZZ'), '15-45': (15, 35, 11, .6, 15, '6202ZZ'), '20-45': (12, 37, 9, .3, 15, '6904ZZ'),
           '20-55': (18, 47, 14, 1, 20, '6204ZZ'), '25-65': (19, 52, 15, 1, 20, '6205ZZ')}
STAINLESS = ['4-13', '4-16', '5-16', '5-20', '6-20', '6-28', '8-28', '8-30']       # the dots on p.1171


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
    return json.loads((PKG / 'umbbr-mold-bearing.recipe.json').read_text())['commands']


def number(expression, values):
    return float(expression) if not isinstance(expression, str) else float(eval(expression, {'__builtins__': {}, 'sqrt': math.sqrt}, values))


def built(code):
    """The recipe's numbers with the row the reader picks for `code`: both profiles as [(x, radius)] and the middle points of their arcs."""
    reply = READER.parse(code)[0]
    row = next(c['params'] for c in recipe() if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])['values']
    values = {}
    for c in recipe():
        if c['command'] == 'parameters.add' and c['params']['unit'] != 'text':
            name = c['params']['name']
            values[name] = number(row.get('param:' + name, c['params']['expression']), values)
    point = lambda p: (number(p[0], values), number(p[1], values))
    profiles, arcs, name = {}, {}, None
    for c in recipe():
        p = c['params']
        if c['command'] == 'sketch.create':
            name = p['name']
            profiles[name], arcs[name] = [], []
        elif c['command'] == 'sketch.line':
            profiles[name].append((point(p['points'][0]), point(p['points'][-1])))
        elif c['command'] == 'sketch.arc.three_point':
            profiles[name].append((point(p['start']), point(p['end'])))
            arcs[name].append((point(p['start']), point(p['through']), point(p['end'])))
    seat = None
    if not row['suppress:BearingSeat']:
        cut = next(c['params'] for c in recipe() if c['params'].get('name') == 'BearingSeat')
        x = number(cut['base'][0], values)
        seat = (x, x + number(cut['height'], values), number(cut['diameter'], values) / 2)
    return profiles, arcs, seat


def solid(code):
    """The numbers of the two solids by feature, read from the recipe's own profiles, so that a test can move one feature."""
    profiles, arcs, seat = built(code)
    for name, segments in profiles.items():
        for (_, end), (start, _) in zip(segments, segments[1:] + segments[:1]):
            assert math.dist(end, start) < 1e-9, name + ' is not closed'
    (start, top, end), = arcs['TireProfile']
    assert abs(top[0] - (start[0] + end[0]) / 2) < 1e-9
    opening = min(p[1] for s in profiles['TireProfile'] for p in s)
    ring = [p for s in profiles['BearingProfile'] for p in s]
    bore = min(r for _, r in ring)
    x0, x1 = min(x for x, _ in ring), max(x for x, _ in ring)
    return dict(tire=[start[0], end[0]], edge=[start[1], end[1]], top=top[1], opening=opening, seat=seat and list(seat),
                ring=[x0, x1], outside=max(r for _, r in ring), bore=bore,
                face_bore=[min(r for x, r in ring if x == face) for face in (x0, x1)],
                straight=[f(x for x, r in ring if r == bore) for f in (min, max)])


def measured(s):
    """inspect.measure, model.faces and model.edges of the two solids."""
    box = lambda xs, r: {'closed': True, 'bbox': {'min': [xs[0], -r, -r], 'max': [xs[1], r, r]}}
    wall = lambda r, x: {'cylinder': {'radius': r, 'origin': [x, 0, 0], 'axis': [1, 0, 0]}}
    circle = lambda x, r: {'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]}
    (a, b), seat = s['tire'], s['seat']
    tire_edges = [circle(x, r) for x, r in ((a, s['edge'][0]), (b, s['edge'][1]), (a, s['opening']), (b, s['opening']))]
    tire_faces = [wall(s['opening'], a)]
    if seat:
        tire_faces.append(wall(seat[2], seat[0]))
        tire_edges += [circle(x, r) for x in seat[:2] for r in (seat[2], s['opening'])]
    ring_edges = [circle(x, s['outside']) for x in s['ring']] + [circle(x, r) for x, r in zip(s['ring'], s['face_bore'])]
    ring_edges += [circle(x, s['bore']) for x in s['straight']]
    seam = {'start': [a, s['opening'], 0], 'mid': [(a + b) / 2, s['opening'], 0], 'end': [b, s['opening'], 0]}
    return ({'bodies': [box(s['tire'], s['top']), box(s['ring'], s['outside'])]},
            {'Tire': tire_faces, 'Bearing': [wall(s['bore'], s['ring'][0]), wall(s['outside'], s['ring'][0])]},
            {'Tire': tire_edges + [seam], 'Bearing': ring_edges})


def rows(code, change=None, as_code=None):
    s = solid(code)
    if change:
        change(s)
    return checker.evaluate(GEN.parse(as_code or code), *measured(s)).rows


def failed(code, change=None, as_code=None):
    return {r[1] for r in rows(code, change, as_code) if not r[0]}


class Printed(unittest.TestCase):
    def test_shape_a(self):
        got = {k: (*(float(r[c]) for c in ('B', 'D1', 'r', 'R')), r['bearing']) for k, r in cat.SIZES.items() if r['shape'] == 'A'}
        self.assertEqual(got, SHAPE_A)

    def test_shape_b(self):
        got = {k: (*(float(r[c]) for c in ('B', 'D1', 'B1', 'r', 'R')), r['bearing']) for k, r in cat.SIZES.items() if r['shape'] == 'B'}
        self.assertEqual(got, SHAPE_B)

    def test_the_key_is_d_and_outer_diameter(self):
        for key, row in cat.SIZES.items():
            self.assertEqual(key, f"{row['d']}-{row['D']}")

    def test_types_available_sizes_and_tolerances(self):
        self.assertEqual({k: (t['bearing_steel'], t['tire'], t['hardness'], t['color']) for k, t in cat.TYPES.items()},
                         {'UMBBR': ('52100 bearing steel', 'urethane', 'Shore A90', 'black'), 'UMBWR': ('52100 bearing steel', 'urethane', 'Shore A90', 'white'),
                          'UMSBR': ('440C stainless steel', 'urethane', 'Shore A90', 'black'), 'UMSWR': ('440C stainless steel', 'urethane', 'Shore A90', 'white'),
                          'SUMBBR': ('52100 bearing steel', 'silicone rubber', 'Shore A70', 'light gray')})
        for typ in cat.TYPES:
            self.assertEqual([k for k in cat.SIZES if cat.offered(typ, k)], STAINLESS if typ.startswith('UMS') else [*SHAPE_A, *SHAPE_B], typ)
        self.assertEqual({k: (s['D_tol'], s['B_tol']) for k, s in cat.SHAPES.items()}, {'A': ('0.1', '0.2'), 'B': ('0.3', '0.5')})

    def test_the_bearing_fits_the_ball_bearing_table(self):
        """D1 and the bearing's width are the outside and the width of the named bearing, which p.1028 prints on its own."""
        with (ROOT / 'vendors/misumi/brg/ball-bearing/data/bearings.csv').open(newline='') as f:
            table = {r['series'] + 'ZZ': r for r in csv.DictReader(f) if r['part_type'] == 'B'}
        compared = 0
        for key, row in cat.SIZES.items():
            if other := table.get(row['bearing']):
                compared += 1
                width = row['B1'] if row['shape'] == 'B' else row['B']
                self.assertEqual([float(v) for v in (row['d'], row['D1'], width)], [float(other[c]) for c in ('d', 'D', 'B')], key)
        self.assertEqual(compared, 6)

    def test_the_lip_is_the_smallest_scaled_result_rounded_down(self):
        """Lengths in the shape B figure in PDF points: the lip against D, D1 and d."""
        lip = ((256.32 - 190.72) - (253.17 - 193.20)) / 2
        drawn = {'D': 262.42 - 184.58, 'D1': 256.32 - 190.72, 'd': 238.72 - 207.99}
        self.assertEqual(set(cat.LIPS), set(SHAPE_B))
        for key, row in cat.LIPS.items():
            smallest = min(lip * float(cat.SIZES[key][c]) / points for c, points in drawn.items())
            self.assertEqual(float(row['lip_h']), math.floor(10 * smallest) / 10, key)
            self.assertEqual(row['status'], 'derived')


class Shape(unittest.TestCase):
    def test_recipe_rows_are_the_printed_values(self):
        got = {c['params']['name']: c['params']['values'] for c in recipe() if c['command'] == 'config.row'}
        self.assertEqual(list(got), [*SHAPE_A, *SHAPE_B])
        for key, values in got.items():
            d, outer = map(float, key.split('-'))
            if key in SHAPE_A:
                B, D1, r, R, _ = SHAPE_A[key]
                B1, opening = B, D1
            else:
                B, D1, B1, r, R, _ = SHAPE_B[key]
                opening = round(D1 - 2 * float(cat.LIPS[key]['lip_h']), 6)
            want = dict(bore_d=d, tire_d=outer, bearing_d=D1, tire_b=B, bearing_b=B1, crown_r=R, corner_r=r, opening_d=opening)
            self.assertEqual({k[6:]: float(v) for k, v in values.items() if k.startswith('param:')}, want, key)
            self.assertIs(values['suppress:BearingSeat'], key in SHAPE_A, key)

    def test_every_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_a_small_and_a_large_size_by_hand(self):
        a, b = solid('UMBBR3-12'), solid('UMBBR25-65')
        self.assertEqual((a['tire'], a['ring'], a['seat'], a['opening']), ([0, 3], [0, 3], None, 3.5))
        self.assertAlmostEqual(a['edge'][0], 6 - 5 + math.sqrt(25 - 2.25))
        self.assertEqual((b['tire'], b['ring'], b['seat']), ([0, 19], [2, 17], [2, 17, 26]))
        self.assertAlmostEqual(b['edge'][0], 32.5 - 20 + math.sqrt(400 - 90.25))
        self.assertAlmostEqual(b['opening'], 23.8)
        self.assertEqual((b['bore'], b['face_bore'], b['straight']), (12.5, [13.5, 13.5], [3, 16]))

    def test_the_tire_has_a_wall_everywhere(self):
        for key in cat.SIZES:
            s = solid('UMBBR' + key)
            self.assertGreater(s['edge'][0] - s['outside'], .5, key)
            self.assertGreater(s['opening'], s['face_bore'][0] + .5, key)

    def test_the_arcs_have_the_printed_radii(self):
        for key, row in cat.SIZES.items():
            _, arcs, _ = built('UMBBR' + key)
            for name, printed in (('TireProfile', 'R'), ('BearingProfile', 'r')):
                for p, q, r in arcs[name]:
                    a, b, c = math.dist(p, q), math.dist(q, r), math.dist(p, r)
                    area = abs((q[0] - p[0]) * (r[1] - p[1]) - (r[0] - p[0]) * (q[1] - p[1])) / 2
                    self.assertAlmostEqual(a * b * c / (4 * area), float(row[printed]), 6, f'{key} {name}')

    def test_a_moved_feature_fails_its_own_row(self):
        def add(name, by, i=None):
            def change(s):
                if i is None:
                    s[name] += by
                else:
                    s[name][i] += by
            return change
        code = 'UMBBR15-45'
        self.assertEqual(failed(code, add('bore', .05)) & {'d bore of the bearing'}, {'d bore of the bearing'})
        self.assertEqual(failed(code, add('outside', .05)), {'D1 outside of the bearing'})
        self.assertEqual(failed(code, add('seat', .05, 2)), {'D1 bore of the tire around the bearing'})
        self.assertIn('D over the crown (Y)', failed(code, add('top', .05)))
        self.assertIn('B width of the tire', failed(code, add('tire', .05, 1)))
        self.assertEqual(failed(code, add('edge', .05, 0)), {'R crown, x = 0 side'})
        self.assertEqual(failed(code, add('edge', .05, 1)), {'R crown, x = B side'})
        self.assertEqual(failed(code, add('seat', -.05, 0)), {'D1 bore of the tire ends at the bearing, x = 0 side'})
        self.assertEqual(failed(code, add('face_bore', .05, 1)), {'r round at the bore, x = B side, radial'})
        self.assertEqual(failed(code, add('straight', .05, 0)), {'r round at the bore, x = 0 side, axial'})

    def test_swapped_letters_fail(self):
        def swap(**new):
            def change(s):
                s.update(new)
            return change
        s = solid('UMBBR20-55')                      # B 18, B1 14, D1 47, d 20
        narrow = failed('UMBBR20-55', swap(ring=s['tire'], straight=[1, 17]))
        self.assertIn('B1 width of the bearing', narrow)
        self.assertIn('B width of the tire', failed('UMBBR20-55', swap(tire=s['ring'])))
        self.assertIn('D1 outside of the bearing', failed('UMBBR20-55', swap(outside=s['opening'])))
        self.assertIn('D1 bore of the tire around the bearing', failed('UMBBR20-55', swap(seat=None)))       # D1 taken for the opening
        self.assertIn('d bore of the bearing', failed('UMBBR20-55', swap(bore=23.5)))
        flat = 27.5 - 1 + math.sqrt(1)                # r taken for R leaves no crown
        self.assertIn('R crown, x = 0 side', failed('UMBBR20-55', swap(edge=[flat, flat])))
        fifteen = 27.5 - 15 + math.sqrt(225 - 81)     # R of the size above
        self.assertIn('R crown, x = B side', failed('UMBBR20-55', swap(edge=[fifteen, fifteen])))

    def test_the_two_shapes_are_told_apart(self):
        """8-28 and 8-30 hold the same 608ZZ bearing."""
        self.assertIn('cylinders of the tire', failed('UMBBR8-28', as_code='UMBBR8-30'))
        self.assertIn('cylinders of the tire', failed('UMBBR8-30', as_code='UMBBR8-28'))

    def test_a_bearing_flush_with_one_side_fails_on_that_side(self):
        """The part is its own mirror image; a bearing that is not centered is what a mirrored reading would show."""
        def shift(by):
            def change(s):
                for name in ('ring', 'straight'):
                    s[name] = [x + by for x in s[name]]
                s['seat'][0] += by
                s['seat'][1] += by
            return change
        self.assertIn('tire beyond the bearing, x = 0 side', failed('UMBBR25-65', shift(-2)))
        self.assertIn('tire beyond the bearing, x = B side', failed('UMBBR25-65', shift(2)))
        def mirrored(s):
            width = s['tire'][1]
            for name in ('ring', 'straight', 'tire'):
                s[name] = [width - x for x in reversed(s[name])]
            s['seat'][:2] = [width - s['seat'][1], width - s['seat'][0]]
            s['edge'].reverse()
            s['face_bore'].reverse()
        self.assertEqual(failed('UMBBR25-65', mirrored), set())

    def test_scaled_and_missing_sizes_are_never_a_pass(self):
        names = lambda code: [r[1] for r in rows(code) if r[0] == 'GAP']
        self.assertEqual(names('UMBBR5-16'), ['balls, cage, shields, ring lands'])
        self.assertEqual(names('UMBBR25-65'), ['lip of the tire below D1, x = 0 side', 'lip of the tire below D1, x = B side', 'balls, cage, shields, ring lands'])
        for row in rows('UMBBR25-65'):
            if row[1].startswith('lip'):
                self.assertAlmostEqual(float(row[2]), float(row[3]), msg=row[1])


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_printed_code_and_no_other_size(self):
        accepted = []
        for typ in cat.TYPES:
            for d in (2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 25, 30):
                for outer in (12, 13, 16, 20, 28, 30, 35, 40, 45, 55, 65):
                    if self.same(f'{typ}{d}-{outer}')[1] is None:
                        accepted.append(f'{typ}{d}-{outer}')
        self.assertEqual(len(accepted), 64)
        self.assertEqual(sorted(accepted), sorted(l.code for l in GEN.codes() if l.valid))

    def test_one_spelling_per_part(self):
        for code in ('UMBBR25-65', 'umbbr25-65', 'UMBBR-25-65', 'UMBBR 25-65'):
            self.assertEqual(self.same(code), ('UMBBR25-65', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 10)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_a_stainless_steel_type_names_the_steel_code(self):
        for typ, steel in (('UMSBR', 'UMBBR'), ('UMSWR', 'UMBWR')):
            for key in cat.SIZES:
                code, message = self.same(typ + key)
                if key in STAINLESS:
                    self.assertEqual(code, typ + key)
                else:
                    self.assertTrue(message.endswith(f'it is {steel}{key}'), message)
                    self.assertIsNone(python(steel + key)[1])

    def test_a_near_code_is_named_and_a_far_one_is_not(self):
        for code, meant in (('UMBBR312', 'UMBBR3-12'), ('SUMBBR830', 'SUMBBR8-30'), ('UMBWR15X45', 'UMBWR15-45'), ('UMSBR05-20', 'UMSBR5-20')):
            self.assertEqual(self.same(code)[1], f'{code}: did you mean {meant}?')
        for code in ('UMBBR8', 'UMBBR12-8', 'UMBBR25-65-1', 'UMBBR25--65', 'UMBBR0', 'UMBBRX', 'UMBBR25-', 'UMBBR25.65'):
            self.assertNotIn('did you mean', self.same(code)[1], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1170)
        for _ in range(700):
            code = (rng.choice([*cat.TYPES, 'umsbr', 'UMBB']) + rng.choice(['', '', '', '-', ' ', '0', '--'])
                    + rng.choice([*cat.SIZES, '9-30', '8', '100-120']) + rng.choice(['', '', '', '-1', '.0', 'X', '-']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BSX0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('UMBBR25-65', 'UMSWR8-28', 'SUMBBR3-12'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, table in GEN.module('tables').tables('umbbr-mold-bearing').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), table, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in recipe() if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        """fields() gives the values resolve() stored, so an edited part keeps its code."""
        for code in ('UMBBR25-65', 'SUMBBR3-12'):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['size_code'], code)

    def test_part_properties(self):
        props = READER.parse('UMSWR8-30')[0]['properties']
        self.assertEqual([props[k] for k in ('tire_material', 'tire_hardness', 'tire_color', 'bearing_material', 'bearing_number', 'tolerances')],
                         ['urethane', 'Shore A90', 'white', '440C stainless steel', '608ZZ', 'D +-0.3 mm, B +-0.5 mm'])
        lip = 'measured from the drawing; not a printed dimension'
        self.assertIn(lip, props['description'])
        self.assertNotIn(lip, READER.parse('UMSWR8-28')[0]['properties']['description'])

    def test_proof_rows_follow_the_two_bodies(self):
        proof = GEN.module('proof')
        for code in ('UMBBR5-20', 'UMBBR25-65'):
            self.assertTrue(proof.drawing(code)['schematic'])
            build = {'properties': measured(solid(code))[0]}
            table = proof.dimensions(code, None, None, build)
            self.assertEqual(len(table), 3 if code == 'UMBBR5-20' else 4)
            for row in table:
                self.assertLessEqual(abs(row['ours'] - row['printed']), row['tol'], row['item'])


if __name__ == '__main__':
    unittest.main()
