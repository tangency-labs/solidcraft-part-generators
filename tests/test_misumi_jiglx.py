"""MISUMI motor adapter centering tools: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.jiglx.centering-tool'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/jiglx-centering-tool'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['jiglx-centering-tool']
COMMANDS = recipe_features.load(PKG)

# 2019 US pp.528, 532, 536 and 540, typed from the pages: code -> D, d, D1, d1, L, T, l.
PRINTED = {'20-20': (20, 8, 15, 4, 43, 17, 10), '20-30': (30, 8, 15, 4, 47, 13, 10), '26-20': (20, 8, 15, 5, 47.5, 17, 12),
           '26-30': (30, 8, 15, 5, 49.5, 13, 11), '30-30': (30, 10, 20, 6, 52.5, 13, 10), '30-38.1': (38.1, 10, 20, 6, 51, 12, 10),
           '30-36': (36, 10, 20, 6, 53, 12, 10), '45-30': (30, 15, 25, 10, 62, 22, 20), '45-50': (50, 15, 25, 10, 61.5, 13.5, 20),
           '45-36': (36, 15, 25, 10, 62, 22, 20)}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READER.parse(code)[0]['properties']['part_number'], None)


def built(code):
    """D, d, D1, d1, L, T and l as the recipe draws them."""
    solids = recipe_features.features(COMMANDS, READER.parse(code)[0])
    thick, thin, bore, pin = (solids[n] for n in ('ThickEnd', 'ThinEnd', 'Bore', 'PinHole'))
    assert thick['base'] == thin['base'] == [0, 0, 0] and pin['base'][0] < 0 and pin['base'][0] + pin['height'] > thin['height']
    depth = bore['base'][0] + bore['height']
    return thick['diameter'], bore['diameter'], thin['diameter'], pin['diameter'], thin['height'], thick['height'], thin['height'] - depth


def measured(size, turned=False):
    """inspect.measure, model.faces and model.edges of a tool; `turned` puts the thin end at x = 0."""
    head, bore, neck, pin, length, head_t, pin_l = size
    c, place = Calculated(), (lambda x: length - x) if turned else (lambda x: x)
    for diameter, a, b in ((head, 0, head_t), (neck, head_t, length), (bore, 0, length - pin_l), (pin, length - pin_l, length)):
        a, b = sorted((place(a), place(b)))
        c.wall(0, (0, 0, 0), diameter / 2, a, b)
        c.circle(0, (0, 0, 0), diameter / 2, a)
        c.circle(0, (0, 0, 0), diameter / 2, b)
    box = {'min': [0, -head / 2, -head / 2], 'max': [length, head / 2, head / 2]}
    return {'bodies': [{'closed': True, 'bbox': box}]}, c.faces, c.edges


def failed(code, size=None, **how):
    return {row[1] for row in checker.evaluate(GEN.parse(code), *measured(size or built(code), **how)).rows if not row[0]}


class Printed(unittest.TestCase):
    def test_every_row(self):
        keys = ('head_d', 'bore_d', 'neck_d', 'pin_d', 'length', 'head_t', 'pin_l')
        self.assertEqual({key: tuple(r[k] for k in keys) for key, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual({l.code for l in GEN.codes() if l.valid}, {f'JIGLX{key}' for key in PRINTED})
        for key, row in cat.SIZES.items():
            self.assertEqual(float(key.split('-')[1]), row['head_d'])

    def test_the_recipe_draws_the_printed_row(self):
        for key, row in PRINTED.items():
            for got, want in zip(built(f'JIGLX{key}'), row, strict=True):
                self.assertAlmostEqual(got, want, msg=key)


class Shape(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for key in PRINTED:
            with self.subTest(key=key):
                self.assertEqual(failed(f'JIGLX{key}'), set())

    def test_the_row_of_another_code_fails(self):
        for key in PRINTED:
            for other, row in PRINTED.items():
                if other != key:
                    self.assertTrue(failed(f'JIGLX{key}', row), (key, other))

    def test_a_turned_tool_fails(self):
        bad = failed('JIGLX20-20', turned=True)
        self.assertLessEqual({'D thick end: begins at x', 'd bore: begins at x', 'd1 hole: ends at x'}, bad)

    def test_swapped_letters_fail(self):
        self.assertIn('d1 hole: begins at x', failed('JIGLX26-20', (20, 8, 15, 5, 47.5, 12, 17)))       # T and l
        self.assertIn('d bore: ends at x', failed('JIGLX20-20', (20, 4, 15, 8, 43, 17, 10)))            # d and d1
        self.assertIn('D thick end: ends at x', failed('JIGLX20-20', (15, 8, 20, 4, 43, 17, 10)))       # D and D1

    def test_each_size_has_its_own_rows(self):
        good = PRINTED['30-38.1']
        for index, rows in ((0, {'D thick end', 'D thick end: begins at x', 'D thick end: ends at x'}),
                            (5, {'D thick end: ends at x', 'D1 thin end: begins at x'}), (6, {'d bore: ends at x', 'd1 hole: begins at x'})):
            size = list(good)
            size[index] += .1
            with self.subTest(index=index):
                self.assertEqual(failed('JIGLX30-38.1', tuple(size)), rows)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_series_with_every_diameter(self):
        for series in ('15', '20', '26', '30', '45'):
            for head in ('15', '20', '25', '30', '36', '38', '38.1', '50'):
                self.assertEqual(self.same(f'JIGLX{series}-{head}')[1] is None, f'{series}-{head}' in PRINTED, (series, head))

    def test_one_spelling_per_part(self):
        for code in ('jiglx30-38.1', 'JIGLX-30-38.1', 'JIGLX 30-38.1'):
            self.assertEqual(self.same(code), ('JIGLX30-38.1', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 8)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(528)
        for _ in range(500):
            code = (rng.choice(['JIGLX', 'JIGLX', 'JIGL', 'jiglx']) + rng.choice(['', '', '-', ' ', '--']) + rng.choice([*cat.SERIES, '15', '020'])
                    + rng.choice(['-', '-', '', '--']) + rng.choice(['20', '30', '36', '38.1', '381', '50', '', '.5', '30.0']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0B.3') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs[1] and theirs[1].startswith('`') or theirs == (None, 'no template'):       # SolidCraft's own words
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for key in PRINTED:
            self.assertEqual(registry.find(f'JIGLX{key}').id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('jiglx-centering-tool').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_the_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])


if __name__ == '__main__':
    unittest.main()
