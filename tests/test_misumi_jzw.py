"""MISUMI oil-free resin washers: the printed values, the check, the recipe rows and the two code readers."""
import csv
import math
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import recipe_features, rhai_reader
from tests.calculated_replies import Calculated

ID = 'misumi.jzw.resin-washer'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/jzw-resin-washer'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['jzw-resin-washer']
COMMANDS = recipe_features.load(PKG)

# 2019 US p.465, typed from the page: No. -> T, d, D.
PRINTED = {8: (1.5, 8.5, 17), 10: (2, 10.5, 24), 12: (2, 12.5, 28), 17: (2, 17, 30), 21: (2, 21, 37), 23: (2, 23, 39)}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READER.parse(code)[0]['properties']['part_number'], None)


def built(code):
    """T, d and D as the recipe draws them."""
    solids = recipe_features.features(COMMANDS, READER.parse(code)[0])
    disc, hole = solids['WasherDisc'], solids['WasherHole']
    assert disc['base'] == [0, 0, 0] and hole['base'][0] < 0 and hole['base'][0] + hole['height'] > disc['height'], 'the hole goes through'
    return disc['height'], hole['diameter'], disc['diameter']


def measured(t, d, outer, chamfer=0, shift=0):
    """inspect.measure and model.faces of a washer; `chamfer` on the outside of the first end, `shift` of the hole along Y."""
    c = Calculated()
    c.wall(0, (0, shift, 0), d / 2, 0, t)
    c.wall(0, (0, 0, 0), outer / 2, chamfer, t)
    for sign, x, rim in ((-1, 0, outer / 2 - chamfer), (1, t, outer / 2)):
        c.plane(0, sign, x, 0, 0)
        c.faces[-1]['area'] = math.pi * (rim ** 2 - d ** 2 / 4)
    return {'bodies': [{'closed': True, 'bbox': {'min': [0, -outer / 2, -outer / 2], 'max': [t, outer / 2, outer / 2]}}]}, c.faces


def failed(code, *size, **edit):
    return {row[1] for row in checker.evaluate(GEN.parse(code), *measured(*(size or built(code)), **edit)).rows if not row[0]}


class Printed(unittest.TestCase):
    def test_every_row(self):
        self.assertEqual({r['key']: (r['thickness'], r['hole_d'], r['outer_d']) for r in cat.SIZES.values()}, PRINTED)
        self.assertEqual({l.code for l in GEN.codes() if l.valid}, {f'JZW{n}' for n in PRINTED})

    def test_the_recipe_draws_the_printed_row(self):
        for number, row in PRINTED.items():
            self.assertEqual(built(f'JZW{number}'), row)


class Shape(unittest.TestCase):
    def test_every_size_passes_its_check(self):
        for number in PRINTED:
            self.assertEqual(failed(f'JZW{number}'), set())

    def test_the_number_is_not_the_hole(self):
        self.assertEqual(failed('JZW10', 2, 10, 24), {'d hole'})

    def test_each_size_outside_its_limits_fails(self):
        self.assertEqual(failed('JZW12', 2.2, 12.5, 28), {'T thickness'})
        self.assertEqual(failed('JZW12', 2, 12.9, 28), {'d hole'})
        self.assertEqual(failed('JZW12', 2, 12.5, 27.5), {'D outside diameter', 'D over Y', 'D over Z'})
        self.assertEqual(failed('JZW12', 1.95, 12.7, 28.2), set())

    def test_the_row_of_another_number_fails(self):
        for number in PRINTED:
            for other, row in PRINTED.items():
                if other != number:
                    self.assertTrue(failed(f'JZW{number}', *row), (number, other))

    def test_a_chamfer_fails(self):
        self.assertEqual(failed('JZW12', chamfer=.5), {'first end face flat from the hole to the outside'})

    def test_a_hole_off_the_axis_fails(self):
        self.assertIn('coaxial cylinders (hole, outside)', failed('JZW12', shift=.5))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_number(self):
        for number in range(1, 45):
            self.assertEqual(self.same(f'JZW{number}')[1] is None, number in PRINTED, number)

    def test_one_spelling_per_part(self):
        for code in ('jzw10', 'JZW-10', 'JZW 10'):
            self.assertEqual(self.same(code), ('JZW10', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 4)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('JZW8', 'JZW23'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('jzw-resin-washer').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_the_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])


if __name__ == '__main__':
    unittest.main()
