"""MISUMI height adjusting spacers for flanged linear bushings: the printed values, the check, the recipe rows and the two code readers."""
import csv
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import recipe_features, rhai_reader
from tests.calculated_replies import Calculated

ID = 'misumi.lcsr.flange-spacer'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/lcsr-flange-spacer'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['lcsr-flange-spacer']
COMMANDS = recipe_features.load(PKG)

# 2019 US p.384, typed from the page: nominal -> D, upper limit of D, d, H, P.C.D., W, F (None: a dash), A.
PRINTED = {6: (12.1, .2, 3.5, 28, 20, 22, None, 20), 8: (15.1, .2, 3.5, 32, 24, 25, None, 24), 10: (19.1, .2, 4.5, 40, 29, 30, None, 29),
           12: (21.1, .2, 4.5, 42, 32, 32, None, 32), 13: (23.1, .2, 4.5, 43, 33, 34, None, 33), 16: (28.1, .2, 4.5, 48, 38, 37, 22, 31),
           20: (32.1, .3, 5.5, 54, 43, 42, 24, 36), 25: (40.1, .3, 5.5, 62, 51, 50, 32, 40), 30: (45.1, .3, 6.6, 74, 60, 58, 35, 49)}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READER.parse(code)[0]['properties']['part_number'], None)


def built(code):
    """The solids of the recipe for this code, as numbers a test can change."""
    return recipe_features.features(COMMANDS, READER.parse(code)[0])


def measured(solids):
    """inspect.measure, model.faces and model.edges of a plate made of these solids: cylinders along X and boxes that cut flats."""
    plate, bore = solids['Plate'], solids['Bore']
    t, radius = plate['height'], plate['diameter'] / 2
    reach, cut = [[-radius, radius], [-radius, radius]], 0.0
    for name, box in solids.items():
        if 'Flat' not in name:
            continue
        axis = 0 if 'FlatY' in name else 1
        low = box['corner'][axis + 1]
        size = box['width'] if axis == 0 else box['height']
        if name.endswith('Plus'):
            reach[axis][1] = low
            half = low
        else:
            reach[axis][0] = low + size
            half = -(low + size)
        cut += checker.segment(radius, half)
    c = Calculated()
    c.wall(0, (0, 0, 0), radius, 0, t)
    area = math.pi * radius ** 2 - cut
    holes = [(n, s) for n, s in solids.items() if 'Hole' in n] + [('Bore', bore)]
    for _, hole in holes:
        at = (0, hole['base'][1], hole['base'][2])
        ends = max(0, hole['base'][0]), min(t, hole['base'][0] + hole['height'])
        c.wall(0, at, hole['diameter'] / 2, *ends)
        for x in ends:
            c.circle(0, at, hole['diameter'] / 2, x)
        area -= math.pi * hole['diameter'] ** 2 / 4
    for sign, x in ((-1, 0), (1, t)):
        c.plane(0, sign, x, 0, 0)
        c.faces[-1]['area'] = area
    box = {'min': [0, reach[0][0], reach[1][0]], 'max': [t, reach[0][1], reach[1][1]]}
    return {'bodies': [{'closed': True, 'bbox': box}]}, c.faces, c.edges


def failed(code, solids=None):
    rows = checker.evaluate(GEN.parse(code), *measured(solids or built(code)))
    return {row[1] for row in rows.rows if not row[0]}


class Printed(unittest.TestCase):
    def test_every_size_row(self):
        self.assertEqual({r['key']: (r['bore_d'], r['bore_upper'], r['hole_d'], r['flange_h'], r['pitch_d'], r['square_w'], r['hole_f'],
                                     r['hole_a']) for r in cat.SIZES.values()}, PRINTED)
        self.assertEqual({r['bore_lower'] for r in cat.SIZES.values()}, {0})
        self.assertEqual(list(cat.THICKNESSES), ['1', '3', '5'])

    def test_the_printed_hole_patterns_agree_with_each_other(self):
        """P.C.D. of the round flange is A of the two-hole flange and, within the rounding of F and A, the diagonal of the four-hole flange."""
        for nominal, (_, _, _, _, pitch, _, f, a) in PRINTED.items():
            self.assertAlmostEqual(math.hypot(f or 0, a), pitch, delta=.5, msg=nominal)


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_the_holes_of_each_shape(self):
        self.assertEqual(GEN.parse('LCSR6-1').holes, [(10, 0), (0, 10), (-10, 0), (0, -10)])
        self.assertEqual(GEN.parse('LCSC13-1').holes, [(0, 16.5), (0, -16.5)])
        self.assertEqual(GEN.parse('LCSC16-1').holes, [(11, 15.5), (-11, 15.5), (-11, -15.5), (11, -15.5)])
        for y, z in GEN.parse('LCSS30-1').holes:
            self.assertAlmostEqual(abs(y), 30 / math.sqrt(2))
            self.assertAlmostEqual(abs(z), 30 / math.sqrt(2))

    def test_swapped_letters_fail(self):
        def swapped(code, edit):
            solids = built(code)
            edit(solids)
            return failed(code, solids)

        def turn(solids):                      # F and A change places
            for name, solid in solids.items():
                if name.startswith('CompactHole'):
                    solid['base'][1], solid['base'][2] = solid['base'][2], solid['base'][1]
        self.assertTrue(any(': d' in name for name in swapped('LCSC20-3', turn)))
        self.assertTrue(any(': d' in name for name in swapped('LCSC8-3', turn)))

        def exchange(solids):                  # D and H change places
            solids['Plate']['diameter'], solids['Bore']['diameter'] = solids['Bore']['diameter'], solids['Plate']['diameter']
        self.assertIn('H outside diameter over Y', swapped('LCSR12-5', exchange))

    def test_a_wrong_size_fails_its_own_row(self):
        for code, name, field, by, row in (('LCSR12-5', 'Plate', 'height', .02, 'T thickness'), ('LCSR12-5', 'Bore', 'diameter', .02, 'D bore'),
                                           ('LCSC25-3', 'Plate', 'diameter', .02, 'H outside diameter'),
                                           ('LCSR12-5', 'RoundHoleYPlus', 'diameter', .02, 'hole 1 at y +16 z +0: d'),
                                           ('LCSR12-5', 'RoundHoleYPlus', 'height', -3, 'hole 1 at y +16 z +0: through')):
            solids = built(code)
            solids[name][field] += by
            with self.subTest(code=code, name=name, field=field):
                self.assertIn(row, failed(code, solids))

    def test_a_missing_or_a_moved_flat_fails(self):
        solids = built('LCSC25-3')
        solids.pop('CompactFlatYPlus')
        self.assertIn('D+5.9 over the flats, Y', failed('LCSC25-3', solids))
        solids = built('LCSS25-3')
        solids['SquareFlatZPlus']['corner'][2] += .1
        self.assertIn('W over the flats, Z', failed('LCSS25-3', solids))

    def test_the_bushing_diameter_is_not_the_bore(self):
        """D + 5.9 starts from the bore of the spacer: 28.1 + 5.9 = 34 for nominal 16."""
        self.assertAlmostEqual(GEN.parse('LCSC16-1').across[0], 34)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_offered_code(self):
        for typ in cat.TYPES:
            for nominal in PRINTED:
                for thickness in (1, 3, 5):
                    code = f'{typ}{nominal}-{thickness}'
                    self.assertEqual(self.same(code), (code, None))

    def test_one_spelling_per_part(self):
        for code in ('lcsr12-5', 'LCSR-12-5', 'LCSR 12-5'):
            self.assertEqual(self.same(code), ('LCSR12-5', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 6)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(384)
        for _ in range(500):
            code = (rng.choice(['LCSR', 'LCSS', 'LCSC', 'LCSX', 'lcsr']) + rng.choice(['', '', '-', ' ', '--']) + rng.choice([*cat.SIZES, '9', '06', '120'])
                    + rng.choice(['-', '-', '', '--', '.']) + rng.choice(['1', '3', '5', '5.0', '4', '', '33', '.5']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0S.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs[1] and theirs[1].startswith('`') or theirs == (None, 'no template'):       # SolidCraft's own words
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('LCSR12-5', 'LCSS6-1', 'LCSC30-3'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('lcsr-flange-spacer').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])

    def test_a_row_switches_on_only_the_features_of_its_shape(self):
        count = {'LCSR16-1': 6, 'LCSS16-1': 10, 'LCSC13-1': 6, 'LCSC16-1': 8}      # plate, bore, flats and holes
        for code, number in count.items():
            self.assertEqual(len(built(code)), number, code)


if __name__ == '__main__':
    unittest.main()
