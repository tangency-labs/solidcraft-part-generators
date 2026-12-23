"""MISUMI round magnets: the printed values, the check, the recipe rows and the two code readers."""
import csv
import json
from math import pi
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.hxn.round-magnet'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/round-magnet'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['round-magnet']

# 2019 US p.2474, typed from the page: D -> the offered L of the nickel plated types, and the pairs HXMS shows as a dash.
PRINTED = {'1': '2 3 5', '2': '2 3 4 5', '3': '1 2 3 4 5 6', '4': '1 2 3 4 5 8 10', '5': '1 2 3 4 5 6 8 10', '6': '2 3 4 5 6 8 10',
           '8': '2 3 5 6 8 10', '10': '2 3 5 8 10', '12': '2 3 5 8 10', '15': '2 3 5 8 10', '20': '3 10'}
HXMS_DASH = '2-4 3-1 3-6 4-1 4-8 4-10 5-1 5-8 5-10 6-8 6-10 8-6 8-10 20-3 20-10'.split()
NICKEL = [f'{D}-{L}' for D, lengths in PRINTED.items() for L in lengths.split()]
EPOXY = {'3': '5', '4': '5', '5': '6', '6': '6', '8': '8', '10': '10'}
DIAMETRAL = ['5-5', '5-10', '5-15', '10-15', '10-20']
EVERY = ([t + k for t in ('HXNN', 'HXN', 'HXNH') for k in NICKEL] + ['HXMS' + k for k in NICKEL if k not in HXMS_DASH]
         + ['HXNJ' + D for D in EPOXY] + ['RHXN' + k for k in DIAMETRAL])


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
    return json.loads((PKG / 'round-magnet.recipe.json').read_text())['commands']


def built(code):
    """(D, L) of the cylinder the recipe's configuration row draws for `code`."""
    name = READER.parse(code)[0]['configuration']
    row = next(c['params'] for c in recipe() if c['command'] == 'config.row' and c['params']['name'] == name)['values']
    return float(row['param:dia']), float(row['param:length'])


def measured(D, L, z0=0.0):
    """inspect.measure and model.faces of a plain cylinder along Z."""
    body = {'closed': True, 'volume_mm3': pi * D * D / 4 * L,
            'bbox': {'min': [-D / 2, -D / 2, z0], 'max': [D / 2, D / 2, z0 + L]}}
    faces = [{'cylinder': {'radius': D / 2, 'origin': [0, 0, z0], 'axis': [0, 0, 1]}}]
    faces += [{'plane_normal': [0, 0, sign], 'centroid': [0, 0, z]} for sign, z in ((-1, z0), (1, z0 + L))]
    return {'bodies': [body]}, faces


def failed(code, *shape):
    rows = checker.evaluate(GEN.parse(code), *measured(*(shape or built(code))))
    return {r[1] for r in rows.rows if not r[0]}


class Printed(unittest.TestCase):
    def test_sizes_and_availability(self):
        self.assertEqual({t: [f'{D}-{L}' for D, ls in cat.offered(t).items() for L in ls] for t in ('HXNN', 'HXN', 'HXNH')},
                         {t: NICKEL for t in ('HXNN', 'HXN', 'HXNH')})
        self.assertEqual([f'{D}-{L}' for D, ls in cat.offered('HXMS').items() for L in ls],
                         [k for k in NICKEL if k not in HXMS_DASH])
        self.assertEqual(cat.offered('HXNJ'), {D: [L] for D, L in EPOXY.items()})
        self.assertEqual([f'{D}-{L}' for D, ls in cat.offered('RHXN').items() for L in ls], DIAMETRAL)
        self.assertEqual((len(EVERY), len(set(EVERY))), (228, 228))
        self.assertIn('228 codes', (GEN.dir / 'README.md').read_text())

    def test_cells_table_check_reads_only_as_keys(self):
        """The wide HXNN cells and the RHXN diameters, which table-check does not compare."""
        cells = {r['key']: r['hxnn_N'] for r in cat.TABLES['main']}
        wide = {'4-1': '1.86{0.190}', '5-6': '10.57{1.08}', '6-4': '12.48{1.27}', '6-6': '15.29{1.56}', '6-8': '15.34{1.66}',
                '6-10': '15.39{1.69}', '20-10': '112.78{11.50}'}
        self.assertEqual({k: cells[k] for k in wide}, wide)
        self.assertEqual([(r['D'], r['L']) for r in cat.TABLES['diametral']], [tuple(k.split('-')) for k in DIAMETRAL])

    def test_types_and_tolerances(self):
        got = {t: (int(k['heat_c']), k['pole_color'], k['magnetized'], float(k['d_lower']), float(k['l_upper']), float(k['l_lower']))
               for t, k in cat.TYPES.items()}
        self.assertEqual(got, {'HXNN': (60, 'green', 'axial', -.2, 0, -.1), 'HXN': (80, 'red', 'axial', -.2, 0, -.1),
                               'HXNH': (150, 'black', 'axial', -.2, 0, -.1), 'HXMS': (200, 'blue', 'axial', -.2, 0, -.1),
                               'HXNJ': (80, 'white', 'axial', -.2, .1, -.1), 'RHXN': (80, 'red', 'diametral', -.2, 0, -.2)})


class Shape(unittest.TestCase):
    def test_every_offered_code_is_drawn_at_its_printed_size_and_passes(self):
        for code in EVERY:
            with self.subTest(code=code):
                part = GEN.parse(code)
                self.assertEqual(built(code), (part.D, part.L))
                self.assertEqual(failed(code), set())

    def test_swapped_diameter_and_length_fail(self):
        for code in EVERY:
            D, L = built(code)
            if D != L:
                self.assertIn('D outer diameter (cylinder)', failed(code, L, D), code)
                self.assertIn('L length', failed(code, L, D), code)

    def test_a_mirrored_magnet_and_a_wrong_length_fail(self):
        self.assertIn('one end face at z = 0', failed('HXN6-3', 6, 3, -3))
        self.assertEqual(failed('HXN6-3', 6, 2.85), {'L length', 'two flat end faces at z = 0 and z = L',
                                                     'volume of the plain cylinder'})
        self.assertIn('D outer diameter (X)', failed('HXN6-3', 6.2, 3))

    def test_nothing_unmodeled_is_counted_as_verified(self):
        rows = checker.evaluate(GEN.parse('RHXN5-10'), *measured(5, 10)).rows
        gaps = {r[1] for r in rows if r[0] == checker.GAP}
        # The page sizes no chamfer: the sharp edges are appearance, so no row may count them as verified.
        self.assertEqual([r[1] for r in rows if r[0] != checker.GAP and any(w in r[1] for w in ('sharp', 'chamfer', 'edge'))], [])
        self.assertEqual(gaps, {'magnetization direction and pole marking', 'edge chamfer or plating radius',
                                'material, surface treatment and heat resistant temperature',
                                'attraction force and surface flux density'})


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def refused(self, code, message):
        self.assertEqual(self.same(code), (None, message))

    def test_every_offered_code_is_read_by_both(self):
        for code in EVERY:
            self.assertEqual(self.same(code), (code, None))

    def test_one_spelling_per_part(self):
        for code in ('hxn6-3', 'HXN-6-3', 'HXN 6-3'):
            self.assertEqual(self.same(code), ('HXN6-3', None))
        self.assertEqual(self.same('HXNJ-3'), ('HXNJ3', None))

    def test_refusals(self):
        page = ' (2019 US catalog p.2474)'
        self.refused('HXMS3-1', 'HXMS3-1: HXMS with D 3 is offered with L 2, 3, 4, 5' + page)
        self.refused('HXMS20-3', 'HXMS20-3: HXMS is offered with D 1, 2, 3, 4, 5, 6, 8, 10, 12, 15' + page)
        self.refused('HXNJ3-5', 'HXNJ3-5: the catalog writes this code without L and leading zeros; did you mean HXNJ3?')
        self.refused('HXNJ3-6', 'HXNJ3-6: HXNJ with D 3 comes only with L 5 and is ordered as HXNJ3' + page)
        self.refused('HXN06-3', 'HXN06-3: the catalog writes this size 6-3; did you mean HXN6-3?')
        self.refused('HXN6', 'HXN is ordered as HXN<D>-<L>' + page)
        self.refused('HXN63', 'HXN63: did you mean HXN6-3?')

    def test_every_pair_the_page_does_not_print_is_refused_alike(self):
        sizes = sorted({part for key in NICKEL for part in key.split('-')} | {'0', '7', '9', '25'}, key=int)
        for typ in cat.TYPES:
            for D in sizes:
                for L in sizes:
                    code = f'{typ}{D}-{L}'
                    self.assertEqual(self.same(code)[1] is None, code in EVERY, code)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 10)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.refused(code, message)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2474)
        for _ in range(1500):
            code = rng.choice(EVERY)
            for _ in range(rng.randint(1, 2)):
                at = rng.randrange(len(code) + 1)
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice('-0.57 HXNJ_') + code[at:]])
            code = code.strip()
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^(`.*` is not a .* ordering code|.* is ordered as .*)$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('HXN6-3', 'HXNN3-3', 'HXN8-5', 'HXNJ3', 'RHXN5-10'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('round-magnet').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), [[str(v) for v in r] for r in rows], name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])

    def test_a_design_reads_back_as_its_code(self):
        for code in ('HXN6-3', 'HXNJ10', 'RHXN10-20'):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['size'], code)

    def test_proof_dimensions_are_the_middle_of_the_limits(self):
        proof = GEN.module('proof')
        build = {'properties': {'bodies': [{'bbox': {'min': [-3, -3, 0], 'max': [3, 3, 3]}}]}}
        self.assertEqual(proof.drawing('HXN6-3')['size_mm'], (6.0, 6.0))
        for row in proof.dimensions('HXN6-3', None, None, build):
            self.assertLessEqual(abs(row['ours'] - row['printed']), row['tol'] + 1e-9, row['item'])


if __name__ == '__main__':
    unittest.main()
