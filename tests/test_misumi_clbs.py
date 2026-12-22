"""MISUMI bearing spacers for the outer ring: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.clbs.bearing-spacer'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/outer-ring-spacer'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['outer-ring-spacer']

# 2019 US p.1065, typed from the page: D as in the code -> (d, Dh), and the groups of the L, dash and empty cells.
PRINTED = {'6': (4, 5), '7': (5, 6), '8': (5, 6), '10': (7, 8), '11': (7, 8), '13': (9, 10), '14': (10, 11), '15': (10, 11), '16': (11, 12),
           '17': (12, 13), '19': (14, 15), '19A': (16, 17), '21': (18, 19), '22': (17, 18), '24': (19, 20), '24A': (21, 22), '26': (20, 21),
           '26A': (23, 24), '28': (22, 23), '30': (24, 25), '32': (25, 26), '32A': (29, 30), '35': (29, 30), '37': (34, 32), '37A': (34, 35),
           '42': (34, 35), '42A': (39, 40), '47': (39, 40), '47A': (44, 45), '52': (45, 46), '52A': (49, 50), '55': (46, 47), '62': (55, 56),
           '70': (63, 64)}
FROM_1 = {'6', '7', '8', '10', '11', '13', '14', '15', '16'}
TO_50 = FROM_1 | {'17', '19'}
MODELED = {k: v for k, v in PRINTED.items() if k != '37'}
NUMBER = lambda key: int(key.rstrip('A'))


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
    return json.loads((PKG / 'outer-ring-spacer.recipe.json').read_text())['commands']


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
        self.assertEqual({k: (r['D'], r['d'], r['Dh'], r['l_min'], r['l_max']) for k, r in cat.SIZES.items()},
                         {k: (NUMBER(k), d, rim, 1.0 if k in FROM_1 else 3.0, 50.0 if k in TO_50 else 100.0)
                          for k, (d, rim) in PRINTED.items()})

    def test_only_row_37_contradicts_the_bore_chamfer(self):
        """Dh is the wide end of a C0.5 chamfer, so it is d + 1; the one row that breaks this is refused, not repaired."""
        self.assertEqual([k for k, r in cat.SIZES.items() if r['Dh'] != r['d'] + 1], ['37'])
        self.assertEqual(list(cat.REFUSED), ['37'])

    def test_every_bearing_is_listed_once(self):
        bearings = [b for r in cat.SIZES.values() for b in r['bearings'].split(', ')]
        self.assertEqual((len(bearings), len(set(bearings))), (45, 45))
        for key, first in (('19', '626ZZ, 698ZZ'), ('19A', '6800ZZ'), ('47', '6204ZZ, 6005ZZ, 6906ZZ'), ('70', '6207ZZ')):
            self.assertEqual(cat.SIZES[key]['bearings'], first)

    def test_availability(self):
        """Every material in every size, but D 70 not in stainless steel, and two empty stainless steel cells for 42A."""
        for key, row in cat.SIZES.items():
            full = 'yes|yes|no' if key in TO_50 else 'yes|yes|yes'
            want = (full, full, full, {'42A': 'yes|blank|blank', '70': 'no|no|no'}.get(key, full))
            self.assertEqual((row['aluminum'], row['black_oxide'], row['nickel'], row['stainless']), want, key)

    def test_types_tolerances_and_alterations(self):
        for typ, kind in cat.TYPES.items():
            negative = typ.startswith('CLBS')
            self.assertEqual((kind['l_upper'], kind['l_lower']), (0, -.1) if negative else (.1, 0), typ)
            self.assertEqual(kind['column'], {'': 'aluminum', 'B': 'black_oxide', 'M': 'nickel', 'S': 'stainless'}[typ[4:]])
        self.assertEqual({k: (a['tolerance_side'], a['l_upper'], a['l_lower']) for k, a in cat.ALTERATIONS.items()},
                         {'LKC': ('negative', 0, -.02), 'UKC': ('positive', .02, 0)})
        self.assertEqual(cat.DRAWING, {'d_upper': .3, 'd_lower': .1, 'D_upper': -.1, 'D_lower': -.2, 'chamfer': .5,
                                       'chamfer_short': .2, 'short_below': 3})

    def test_the_number_of_codes_the_readme_states(self):
        counts = {}
        for typ, kind in cat.TYPES.items():
            offered = [(cat.longest(r, kind['column']), r['l_min']) for k, r in cat.SIZES.items()
                       if k not in cat.REFUSED and cat.longest(r, kind['column'])]
            counts[typ] = (len(offered), sum(round(10 * (high - low)) + 1 for high, low in offered))
        self.assertEqual({t: counts['CLBS' + t] for t in ('', 'B', 'M', 'S')},
                         {'': (33, 26723), 'B': (33, 26723), 'M': (33, 26723), 'S': (32, 25002)})
        self.assertEqual(sum(n for _, n in counts.values()), 210342)
        self.assertIn('210,342', (GEN.dir / 'README.md').read_text())


class Shape(unittest.TestCase):
    def test_recipe_rows_are_the_middle_of_the_printed_limits(self):
        rows = {c['params']['name']: c['params']['values'] for c in recipe() if c['command'] == 'config.row'}
        self.assertEqual(rows, {k: {'param:inner_d': f'{d + .2:.1f}', 'param:outer_d': f'{NUMBER(k) - .15:.2f}'}
                                for k, (d, _) in MODELED.items()})

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    bad = [name for name, ok in results(line.code).items() if not ok]
                    self.assertEqual(bad, [])

    def test_the_short_chamfer_starts_below_3_mm(self):
        for length, chamfer in (('1', .2), ('2.9', .2), ('3', .5), ('3.1', .5)):
            self.assertEqual(READER.parse(f'CLBS16-{length}')[0]['parameters']['chamfer'], chamfer)
            self.assertEqual(GEN.parse(f'CLBS16-{length}').chamfer, chamfer)

    def test_a_wrong_dimension_fails(self):
        good = built('CLBS19-25.4')                       # start rim, start outside, end outside, end rim, end bore, start bore

        def changed(edit):
            profile = [list(p) for p in good]
            edit(profile)
            return {name for name, ok in results('CLBS19-25.4', [tuple(p) for p in profile]).items() if not ok}

        def move(indexes, axis, by):
            def edit(profile):
                for i in indexes:
                    profile[i][axis] += by
            return edit
        self.assertEqual(changed(lambda p: None), set())
        self.assertIn('L length', changed(move((2, 3, 4), 0, .02)))
        self.assertEqual(changed(move((0, 3, 4, 5), 1, .11)), {'d bore'})
        self.assertEqual(changed(move((0, 3, 4, 5), 1, -.11)), {'d bore'})
        outside = {'D outer diameter (Y)', 'D outer diameter (Z)', 'D outer diameter (cylinder)'}
        self.assertEqual(changed(move((1, 2), 1, .03)), outside)
        self.assertEqual(changed(move((1, 2), 1, -.03)), outside)              # inside the inner ring's limit -0.3, outside this one's -0.2
        self.assertEqual(changed(move((0,), 1, .05)), {'C bore chamfer, start end, radial leg'})
        self.assertEqual(changed(move((4,), 0, -.05)), {'C bore chamfer, far end, axial leg'})
        self.assertIn('C bore chamfer, start end, radial leg', changed(move((0,), 1, -.5)))      # no chamfer at all

    def test_a_short_spacer_accepts_only_a_chamfer_of_0_2_or_less(self):
        for chamfer, passes in ((.2, True), (.1, True), (.25, False), (0, False)):
            inner, outer, length = 5.6, 7.925, 2.5
            profile = [(0, inner + chamfer), (0, outer), (length, outer), (length, inner + chamfer), (length - chamfer, inner), (chamfer, inner)]
            self.assertEqual(all(results('CLBS16-2.5', profile).values()), passes, chamfer)

    def test_the_inner_ring_shape_fails(self):
        """The chamfer on the outer edges, as the CLBU spacers have it."""
        inner, outer, length, c = 7.1, 9.425, 25.4, .5
        profile = [(0, inner), (0, outer - c), (c, outer), (length - c, outer), (length, outer - c), (length, inner)]
        bad = {name for name, ok in results('CLBS19-25.4', profile).items() if not ok}
        self.assertLessEqual({f'no chamfer on the outside, {end} end' for end in ('start', 'far')}, bad)
        self.assertIn('C bore chamfer, start end, axial leg', bad)

    def test_the_altered_length_tolerance_is_checked(self):
        profile = [(x - .05 if x > 1 else x, r) for x, r in built('CLBS19-25.4-LKC')]
        self.assertTrue(results('CLBS19-25.4', profile)['L length'])
        self.assertFalse(results('CLBS19-25.4-LKC', profile)['L length'])


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def refused(self, code, message):
        self.assertEqual(self.same(code), (None, message))

    def test_printed_examples(self):
        for code in ('CLBS19-25.4', 'CLBS19-25.4-LKC'):
            self.assertEqual(self.same(code), (code, None))

    def test_one_spelling_per_part(self):
        for code in ('CLBS19A-33.0', 'clbs19a-33', 'CLBS-19A-33', 'CLBS 19A-33'):
            self.assertEqual(self.same(code), ('CLBS19A-33', None))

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
                if key in cat.REFUSED:
                    continue
                low, high = int(row['l_min']), 50 if key in TO_50 else 100
                last = {'70': 0, '42A': 25}.get(key, high) if typ[4:] == 'S' else high
                for length, ok in ((f'{low}', last), (f'{low - 1}.9', 0), (f'{last or 10}', last), (f'{(last or 10)}.1', 0)):
                    code = f'{typ}{key}-{length}'
                    self.assertEqual(self.same(code), (code, None) if ok else (None, python(code)[1]))
                    self.assertEqual(python(code)[1] is None, bool(ok), code)

    def test_the_contradictory_row_is_refused_in_every_type(self):
        for typ in cat.TYPES:
            message = self.same(f'{typ}37-20')[1]
            self.assertIn('is not modeled: the page prints d 34 with Dh 32', message)
            self.assertTrue(message.endswith(f'the nearest printed size is {typ}37A'), message)
            self.assertEqual(self.same(f'{typ}37A-20'), (f'{typ}37A-20', None))

    def test_a_missing_hyphen_can_stand_for_two_codes(self):
        self.refused('CLBS625.5', 'CLBS625.5: did you mean CLBS6-25.5 or CLBS62-5.5?')

    def test_the_type_letter_is_not_read_as_the_diameter(self):
        self.refused('CLBSS-1925', 'CLBSS1925: did you mean CLBSS19-25?')
        self.assertIsNone(self.same('CLBS-S-19-5')[0])
        self.assertIsNone(self.same('CLBT-B19-5')[0])

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1065)
        kinds = [*cat.TYPES, 'CLBU', 'clbss']
        lengths = ['1', '1.0', '0.9', '2', '2.9', '3', '25.1', '33.5', '33.50', '50.1', '100', '100.1', '05', '5.', '0', '1234567']
        for _ in range(700):
            code = (rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice([*cat.SIZES, '9', '05', '35A', '100', 'A', '19AA', '19-14'])
                    + rng.choice(['-', '-', '-', '', '--', '.']) + rng.choice(lengths) + rng.choice(['', '', '-LKC', '-UKC', '-XX', 'LKC', '-']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-ABS0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('CLBS19-25.4', 'CLBTS42A-25', 'CLBS19-25.4-LKC'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('outer-ring-spacer').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in recipe() if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        """fields() gives the values resolve() stored, so an edited part keeps its code."""
        for code in ('CLBS19-25.4', 'CLBTS32A-12.5-UKC'):
            reply = READER.parse(code)[0]
            values = reply['parameters']
            again = values['part_type'] + values['outer_code'] + '-' + values['length_code']
            again += '' if values['alt_code'] == 'NONE' else '-' + values['alt_code']
            self.assertEqual(again, code)

    def test_proof_drawing_is_scaled_to_the_drawn_diameter(self):
        proof = GEN.module('proof')
        spec = proof.drawing('CLBS19-25.4')
        self.assertEqual([round(v, 6) for v in spec['size_mm']], [18.85, 18.85])
        self.assertTrue(spec['schematic'])
        build = {'properties': {'bodies': [{'bbox': {'min': [0, -9.425, -9.425], 'max': [25.4, 9.425, 9.425]}}]}}
        for row in proof.dimensions('CLBS19-25.4', None, None, build):
            self.assertLessEqual(abs(row['ours'] - row['printed']), row['tol'] + 1e-9, row['item'])


if __name__ == '__main__':
    unittest.main()
