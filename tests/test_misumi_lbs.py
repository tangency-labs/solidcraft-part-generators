"""MISUMI spacers for linear bushings: the printed values, the check, the recipe rows and the two code readers."""
import csv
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

ID = 'misumi.lbs.bushing-spacer'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/lbs-bushing-spacer'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['lbs-bushing-spacer']
COMMANDS = recipe_features.load(PKG)

# 2019 US p.384, typed from the page: No. -> D, d; then the ranges of L and the rows A, B, d1 of the oil groove table.
PRINTED = {3: (7, 4), 4: (8, 5), 5: (10, 6), 6: (12, 7), 8: (15, 9), 10: (19, 11), 12: (21, 13), 13: (23, 14), 16: (28, 17), 20: (32, 22),
           25: (40, 27), 30: (45, 32), 35: (52, 37), 40: (60, 42), 50: (80, 52)}


def span(number):
    return (5, 50) if number <= 8 else (10, 100) if number <= 25 else (10, 150)


def groove(number):
    return (1.5, .3, 1) if number <= 4 else (2.5, .5, 2) if number <= 8 else (5, 1, 3)


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READER.parse(code)[0]['properties']['part_number'], None)


def built(code):
    """The numbers of the recipe's solids for this code: first and last x, radii, groove and holes."""
    reply = READER.parse(code)[0]
    solids = recipe_features.features(COMMANDS, reply)
    out = {'length': solids['Sleeve']['height'], 'outer': solids['Sleeve']['diameter'], 'bore': solids['Bore']['diameter'], 'groove': None}
    if 'OilGroove' in solids:
        points = recipe_features.outline(COMMANDS, 'GrooveProfile', recipe_features.values(COMMANDS, reply)[0])
        holes = solids['OilHoles']
        out.update(groove=(min(x for x, _ in points), max(x for x, _ in points), min(r for _, r in points)), hole=holes['diameter'],
                   at=holes['base'][0], sides=(1, -1))
    return out


def measured(size):
    """inspect.measure, model.faces and model.edges of a sleeve with these numbers."""
    c, o = Calculated(), (0, 0, 0)
    outer, bore, length = size['outer'] / 2, size['bore'] / 2, size['length']
    for radius in (outer, bore):
        c.wall(0, o, radius, 0, length)
        for x in (0, length):
            c.circle(0, o, radius, x)
    if size['groove']:
        a, b, bottom = size['groove']
        c.wall(0, o, bottom, a, b)
        for x in (a, b):
            c.circle(0, o, bottom, x)
            c.circle(0, o, outer, x)
        for side in size['sides']:
            low, high = sorted((side * bore, side * bottom))
            c.wall(2, (size['at'], 0, 0), size['hole'] / 2, low, high)
    return {'bodies': [{'closed': True, 'bbox': {'min': [0, -outer, -outer], 'max': [length, outer, outer]}}]}, c.faces, c.edges


def failed(code, **changes):
    rows = checker.evaluate(GEN.parse(code), *measured({**built(code), **changes}))
    return {row[1] for row in rows.rows if not row[0]}


class Printed(unittest.TestCase):
    def test_every_row(self):
        for number, sizes in PRINTED.items():
            row = cat.SIZES[str(number)]
            self.assertEqual((row['outer_d'], row['inner_d']), sizes, number)
            self.assertEqual((row['l_min'], row['l_max']), span(number), number)
            self.assertEqual((row['groove_w'], row['groove_t'], row['oil_hole_d']), groove(number), number)
        self.assertEqual(len(cat.SIZES), len(PRINTED))
        self.assertEqual(cat.LIMITS, {'L': (-.2, -.1), 'D': (-.3, -.1), 'd': (0, .3)})

    def test_the_groove_leaves_a_wall_in_every_size(self):
        for row in cat.SIZES.values():
            self.assertGreater((row['outer_d'] - .3 - row['inner_d'] - .3) / 2, row['groove_t'], row['key'])
            self.assertGreater(row['l_min'], row['groove_w'], row['key'])

    def test_the_number_of_codes_the_readme_states(self):
        count = 2 * sum(high - low + 1 for low, high in map(span, PRINTED))
        self.assertIn(f'{count:,} codes', (GEN.dir / 'README.md').read_text())


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_a_nominal_length_or_outside_is_outside_its_limits(self):
        self.assertEqual(failed('LBSA12-55', length=55), {'L length'})
        self.assertIn('D outside diameter (cylinder)', failed('LBSA12-55', outer=21))

    def test_swapped_diameters_fail(self):
        # the check reads the smaller cylinder as the bore, so a wrong bore and a wrong outside are tried one at a time
        good = built('LBSA12-55')
        self.assertIn('d bore', failed('LBSA12-55', bore=(good['bore'] + good['outer']) / 2))
        bad = failed('LBSA12-55', outer=(good['bore'] + good['outer']) / 2)
        self.assertLessEqual({'D outside diameter (Y)', 'D outside diameter (cylinder)'}, bad)

    def test_the_groove(self):
        good = built('LBSA12-55-MC')
        a, b, bottom = good['groove']
        self.assertIn('L/2: middle of the oil groove', failed('LBSA12-55-MC', groove=(a + 1, b + 1, bottom)))
        self.assertIn('A width of the oil groove', failed('LBSA12-55-MC', groove=(a - .5, b + .5, bottom)))
        self.assertIn('B depth of the oil groove', failed('LBSA12-55-MC', groove=(a, b, bottom + .1)))
        swapped = failed('LBSA12-55-MC', groove=((a + b - 1) / 2, (a + b + 1) / 2, good['outer'] / 2 - 3.9))      # A and B change places
        self.assertLessEqual({'A width of the oil groove', 'B depth of the oil groove'}, swapped)
        self.assertIn('d1 oil hole, +Z side', failed('LBSA12-55-MC', hole=3.2))

    def test_both_oil_holes_are_needed(self):
        bad = failed('LBSA12-55-MC', sides=(1,))
        self.assertIn('walls of the oil holes', bad)
        self.assertIn('d1 oil hole, -Z side', bad)
        self.assertNotIn('d1 oil hole, +Z side', bad)

    def test_the_groove_is_ordered_only_with_mc(self):
        with_groove = {k: v for k, v in built('LBSA12-55-MC').items() if k in ('groove', 'hole', 'at', 'sides')}
        self.assertIn('oil holes', failed('LBSA12-55', **with_groove))
        self.assertIn('walls of the oil holes', failed('LBSA12-55-MC', groove=None))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_the_ends_of_every_range(self):
        for typ in cat.TYPES:
            for number in PRINTED:
                low, high = span(number)
                for length, offered in ((low - 1, False), (low, True), (high, True), (high + 1, False)):
                    for tail in ('', '-MC'):
                        code = f'{typ}{number}-{length}{tail}'
                        self.assertEqual(self.same(code)[1] is None, offered, code)

    def test_one_spelling_per_part(self):
        for code in ('lbsa12-55', 'LBSA-12-55', 'LBSA 12-55'):
            self.assertEqual(self.same(code), ('LBSA12-55', None))
        self.assertEqual(self.same('lbs12-55-mc'), ('LBS12-55-MC', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 9)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(3841)
        for _ in range(600):
            code = (rng.choice(['LBS', 'LBSA', 'LBSB', 'lbsa', 'LBS-A']) + rng.choice(['', '', '-', ' ', '--']) + rng.choice([*cat.SIZES, '14', '05', '100'])
                    + rng.choice(['-', '-', '', '--']) + rng.choice(['5', '10', '50', '55', '55.0', '055', '100', '151', '.5']) + rng.choice(['', '', '-MC', '-XX', 'MC', '-']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0A.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs[1] and theirs[1].startswith('`') or theirs == (None, 'no template'):       # SolidCraft's own words
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('LBSA12-55', 'LBS3-5', 'LBS50-150-MC'):
            self.assertEqual(registry.find(code).id, ID)
        self.assertEqual(registry.find('CLBS19-25.4').id, 'misumi.clbs.bearing-spacer')


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('lbs-bushing-spacer').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])


if __name__ == '__main__':
    unittest.main()
