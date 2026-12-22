"""MISUMI bearing spacers for the inner ring: the printed values, the check, the recipe rows and the two code readers."""
import csv
import json
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.clbu.bearing-spacer'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/inner-ring-spacer'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['inner-ring-spacer']

# 2019 US p.1064, typed from the page: d -> D values, and (shortest, longest) L per group of sizes.
PRINTED = {3: [5], 4: [7], 5: [8], 6: [9], 8: [10, 11], 10: [12, 13, 14, 17], 12: [15, 16, 18], 15: [18, 19, 21, 23],
           17: [20, 22, 24, 26], 20: [23, 25, 27, 29], 25: [28, 29, 31, 33, 36], 30: [33, 35, 38, 40, 43],
           35: [38, 42, 44, 46, 48], 40: [43, 46, 49, 52, 54], 45: [53, 55], 50: [56, 60]}
TO_50 = {'3-5', '4-7', '5-8', '6-9', '8-10', '8-11', '10-12'}
FROM_1 = TO_50 | {'10-13', '10-14', '12-15', '12-16'}
STEEL_ONLY = {'8-10', '10-12', '15-23', '17-26', '20-29', '25-36', '30-43', '35-46', '35-48', '40-52', '40-54', '45-53', '45-55',
              '50-56', '50-60'}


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
    return json.loads((PKG / 'inner-ring-spacer.recipe.json').read_text())['commands']


def built(code):
    """What SolidCraft measures on the recipe's own profile, with the row and the parameters the reader gives for `code`."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in recipe() if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in recipe() if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    values.update(reply['parameters'])
    numbers = {k: float(values[k]) for k in ('inner_d', 'outer_d', 'length', 'chamfer')}
    points = next(c['params'] for c in recipe() if c['command'] == 'sketch.line')['points']
    at = lambda v: float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}}, numbers)
    return [(at(x), at(r)) for x, r in points]


def measured(profile):
    """inspect.measure, model.faces and model.edges of the closed profile revolved about X."""
    xs, radii = [p[0] for p in profile], [p[1] for p in profile]
    outer = max(radii)
    body = {'closed': True, 'bbox': {'min': [min(xs), -outer, -outer], 'max': [max(xs), outer, outer]}}
    faces = [{'cylinder': {'radius': a[1], 'origin': [a[0], 0, 0], 'axis': [1, 0, 0]}}
             for a, b in zip(profile, profile[1:] + profile[:1]) if a[1] == b[1]]
    edges = [{'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]} for x, r in profile]
    return {'bodies': [body]}, faces, edges


def results(code, profile=None):
    rows = checker.evaluate(GEN.parse(code), *measured(profile or built(code)))
    return {r[1]: r[0] for r in rows.rows}


class Printed(unittest.TestCase):
    def test_sizes_and_length_ranges(self):
        self.assertEqual({k: (r['l_min'], r['l_max']) for k, r in cat.SIZES.items()},
                         {f'{d}-{D}': (1.0 if f'{d}-{D}' in FROM_1 else 3.0 if d >= 35 else 2.0, 50.0 if f'{d}-{D}' in TO_50 else 100.0)
                          for d, outers in PRINTED.items() for D in outers})

    def test_end_face_diameter_is_two_chamfers_less_than_the_outside(self):
        for key, row in cat.SIZES.items():
            self.assertEqual(row['Ds'], row['D'] - 1, key)

    def test_availability(self):
        """Steel in every size; aluminum and stainless steel not in the fifteen sizes with a dash; two empty cells in stainless steel."""
        for key, row in cat.SIZES.items():
            full = 'yes|yes|no' if key in TO_50 else 'yes|yes|yes'
            light = 'no|no|no' if key in STEEL_ONLY else full
            want = (light, full, full, 'yes|blank|blank' if key == '25-31' else light)
            self.assertEqual((row['aluminum'], row['black_oxide'], row['nickel'], row['stainless']), want, key)

    def test_types_tolerances_and_alterations(self):
        for typ, kind in cat.TYPES.items():
            negative = typ.startswith('CLBU')
            self.assertEqual((kind['l_upper'], kind['l_lower']), (0, -.1) if negative else (.1, 0), typ)
            self.assertEqual(kind['column'], {'': 'aluminum', 'B': 'black_oxide', 'M': 'nickel', 'S': 'stainless'}[typ[4:]])
        self.assertEqual({k: (a['tolerance_side'], a['l_upper'], a['l_lower']) for k, a in cat.ALTERATIONS.items()},
                         {'LKC': ('negative', 0, -.02), 'UKC': ('positive', .02, 0)})
        self.assertEqual(cat.DRAWING, {'d_upper': .3, 'd_lower': .1, 'D_upper': -.1, 'D_lower': -.3, 'chamfer': .5,
                                       'chamfer_short': .2, 'short_below': 3})

    def test_the_number_of_codes_the_readme_states(self):
        counts = {}
        for typ, kind in cat.TYPES.items():
            offered = [(cat.longest(r, kind['column']), r['l_min']) for r in cat.SIZES.values() if cat.longest(r, kind['column'])]
            counts[typ] = (len(offered), sum(round(10 * (high - low)) + 1 for high, low in offered))
        self.assertEqual({t: counts['CLBU' + t] for t in ('', 'B', 'M', 'S')},
                         {'': (34, 30884), 'B': (49, 44539), 'M': (49, 44539), 'S': (34, 30134)})
        self.assertEqual(sum(n for _, n in counts.values()), 300192)
        self.assertIn('300,192', (GEN.dir / 'README.md').read_text())


class Shape(unittest.TestCase):
    def test_recipe_rows_are_the_middle_of_the_printed_limits(self):
        rows = {c['params']['name']: c['params']['values'] for c in recipe() if c['command'] == 'config.row'}
        self.assertEqual(rows, {f'{d}-{D}': {'param:inner_d': f'{d + .2:g}', 'param:outer_d': f'{D - .2:g}'}
                                for d, outers in PRINTED.items() for D in outers})

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    bad = [name for name, ok in results(line.code).items() if not ok]
                    self.assertEqual(bad, [])

    def test_the_short_chamfer_starts_below_3_mm(self):
        for length, chamfer in (('1', .2), ('2.9', .2), ('3', .5), ('3.1', .5)):
            self.assertEqual(READER.parse(f'CLBU10-13-{length}')[0]['parameters']['chamfer'], chamfer)
            self.assertEqual(GEN.parse(f'CLBU10-13-{length}').chamfer, chamfer)

    def test_a_wrong_dimension_fails(self):
        good = built('CLBU10-17-33.5')                    # start bore, start rim, start wall, end wall, end rim, end bore

        def changed(edit):
            profile = [list(p) for p in good]
            edit(profile)
            return {name for name, ok in results('CLBU10-17-33.5', [tuple(p) for p in profile]).items() if not ok}

        def move(indexes, axis, by):
            def edit(profile):
                for i in indexes:
                    profile[i][axis] += by
            return edit
        self.assertEqual(changed(lambda p: None), set())
        self.assertIn('L length', changed(move((3, 4, 5), 0, .02)))
        self.assertIn('d bore', changed(move((0, 5), 1, .11)))                 # radius: the nominal bore is 0.1 too small, this 0.12 too big
        self.assertIn('d bore', changed(move((0, 5), 1, -.1)))                 # the nominal bore d lies outside its own limits
        self.assertIn('D outer diameter (cylinder)', changed(move((1, 2, 3, 4), 1, .1)))
        self.assertEqual(changed(move((1,), 1, -.05)), {'C chamfer, start end, radial leg'})
        self.assertEqual(changed(move((3,), 0, .05)), {'C chamfer, far end, axial leg'})
        self.assertIn('C chamfer, start end, radial leg', changed(move((1,), 1, .5)))      # no chamfer at all

    def test_swapped_inner_and_outer_diameters_fail(self):
        # Swap nominal d/D while keeping each feature's specified deviation.
        # Its bore becomes D+0.2 and its outside d-0.2: both printed features fail.
        for code in ('CLBUB3-5-25', 'CLBPM50-60-100'):
            part = GEN.parse(code)
            bore, outside = (part.outer + .2) / 2, (part.d - .2) / 2
            c, length = part.chamfer, part.length
            profile = [(0, bore), (0, outside-c), (c, outside),
                       (length-c, outside), (length, outside-c), (length, bore)]
            verdict = results(code, profile)
            self.assertFalse(verdict['d bore'], code)
            self.assertFalse(verdict['D outer diameter (Y)'], code)

    def test_a_short_spacer_accepts_only_a_chamfer_of_0_2_or_less(self):
        for chamfer, passes in ((.2, True), (.1, True), (.25, False), (0, False)):
            inner, outer, length = 5.1, 8.4, 2.5
            profile = [(0, inner), (0, outer - chamfer), (chamfer, outer), (length - chamfer, outer), (length, outer - chamfer), (length, inner)]
            self.assertEqual(all(results('CLBU10-17-2.5', profile).values()), passes, chamfer)

    def test_a_chamfered_bore_fails(self):
        profile = built('CLBU10-17-33.5')
        profile = [(0, profile[0][1] + .3)] + profile[1:] + [(.3, profile[0][1])]
        self.assertFalse(results('CLBU10-17-33.5', profile)['no chamfer on the bore, start end'])

    def test_the_altered_length_tolerance_is_checked(self):
        profile = [(x - .05 if x > 1 else x, r) for x, r in built('CLBU10-17-26.3-LKC')]
        self.assertTrue(results('CLBU10-17-26.3', profile)['L length'])
        self.assertFalse(results('CLBU10-17-26.3-LKC', profile)['L length'])


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def refused(self, code, message):
        self.assertEqual(self.same(code), (None, message))

    def test_printed_examples(self):
        for code in ('CLBU10-17-33.5', 'CLBU10-17-26.3-LKC'):
            self.assertEqual(self.same(code), (code, None))

    def test_one_spelling_per_part(self):
        for code in ('CLBU10-17-33.0', 'clbu10-17-33', 'CLBU-10-17-33', 'CLBU 10-17-33'):
            self.assertEqual(self.same(code), ('CLBU10-17-33', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 15)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.refused(code, message)

    def test_every_size_and_type_at_the_ends_of_its_range(self):
        """The offered lengths end where the page's columns end, in both readers."""
        for typ, kind in cat.TYPES.items():
            for key, row in cat.SIZES.items():
                low, high = int(row['l_min']), 50 if key in TO_50 else 100
                last = 0 if key in STEEL_ONLY and typ[4:] in ('', 'S') else 25 if key == '25-31' and typ[4:] == 'S' else high
                for length, ok in ((f'{low}', last), (f'{low - 1}.9', 0), (f'{last or 10}', last), (f'{(last or 10)}.1', 0)):
                    code = f'{typ}{key}-{length}'
                    self.assertEqual(self.same(code), (code, None) if ok else (None, python(code)[1]))
                    self.assertEqual(python(code)[1] is None, bool(ok), code)

    def test_the_type_letter_is_not_read_as_the_bore(self):
        self.refused('CLBUS-10-175', 'CLBUS10-175: did you mean CLBUS10-17-5?')
        self.assertIsNone(self.same('CLBU-S-10-17-5')[0])
        self.assertIsNone(self.same('CLBP-B10-17-5')[0])

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1064)
        kinds = [*cat.TYPES, 'CLBS', 'CLBTM', 'clbus']
        lengths = ['1', '1.0', '0.9', '2', '2.9', '3', '25.1', '33.5', '33.50', '50.1', '100', '100.1', '05', '5.', '0', '1234567']
        for _ in range(700):
            code = (rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice([*cat.SIZES, '9-12', '05-8', '100-120'])
                    + rng.choice(['-', '-', '-', '', '--', '.']) + rng.choice(lengths) + rng.choice(['', '', '-LKC', '-UKC', '-XX', 'LKC', '-']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BS0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('CLBU10-17-33.5', 'CLBPS25-31-25', 'CLBU10-17-26.3-LKC'):
            self.assertEqual(registry.find(code).id, ID)

    def test_outer_ring_codes_are_left_to_their_own_generator(self):
        for code in ('CLBS19-25.4', 'CLBTM42A-10'):
            self.assertEqual(rhai_reader.read(GEN.dir, code), (None, 'no template'))
            self.assertEqual(registry.find(code).id, 'misumi.clbs.bearing-spacer')


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('inner-ring-spacer').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in recipe() if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        """fields() gives the values resolve() stored, so an edited part keeps its code."""
        for code in ('CLBU10-17-33.5', 'CLBPS25-28-12.5-UKC'):
            reply = READER.parse(code)[0]
            values = reply['parameters']
            again = values['part_type'] + values['d_code'] + '-' + values['outer_code'] + '-' + values['length_code']
            again += '' if values['alt_code'] == 'NONE' else '-' + values['alt_code']
            self.assertEqual(again, code)

    def test_proof_drawing_is_scaled_to_the_drawn_diameter(self):
        proof = GEN.module('proof')
        spec = proof.drawing('CLBU10-17-33.5')
        self.assertEqual([round(v, 6) for v in spec['size_mm']], [16.8, 16.8])
        self.assertTrue(spec['schematic'])
        build = {'properties': {'bodies': [{'bbox': {'min': [0, -8.4, -8.4], 'max': [33.5, 8.4, 8.4]}}]}}
        for row in proof.dimensions('CLBU10-17-33.5', None, None, build):
            self.assertLessEqual(abs(row['ours'] - row['printed']), row['tol'] + 1e-9, row['item'])


if __name__ == '__main__':
    unittest.main()
