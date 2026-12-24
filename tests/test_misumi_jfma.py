"""MISUMI flanged oil-free bushings: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.jfma.flanged-bushing'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/jfma-flanged-bushing'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['jfma-flanged-bushing']
COMMANDS = recipe_features.load(PKG)

# 2019 US p.465, typed from the page: d -> limits of d, D, lower limit of D, L, L1, S, H, T, d1, d2, t, P.C.D., F (None: a dash), A.
PRINTED = {6: (.045, .095, 12, -.018, 19, 5, 13, 28, 5, 3.5, 6, 3.1, 20, None, 20), 8: (.06, .12, 15, -.018, 24, 5, 18, 32, 5, 3.5, 6, 3.1, 24, None, 24),
           10: (.06, .12, 19, -.021, 29, 5, 21, 40, 6, 4.5, 7.5, 4.1, 29, None, 29), 12: (.06, .12, 21, -.021, 30, 10, 21.6, 42, 6, 4.5, 7.5, 4.1, 32, None, 32),
           16: (.06, .12, 28, -.021, 37, 10, 26.6, 48, 6, 4.5, 7.5, 4.1, 38, 22, 31)}
CODES = [f'{typ}{d}' for typ in ('JFMA', 'JFRA') for d in PRINTED]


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
    """inspect.measure, model.faces and model.edges of the bushing these solids make. The sleeve is on the +X side of the flange."""
    c = Calculated()
    flange, relief, pilot, bore = (solids[n] for n in ('Flange', 'SleeveRelief', 'SleevePilot', 'ShaftBore'))
    thick, end = flange['height'], relief['height']
    reach = [-flange['diameter'] / 2, flange['diameter'] / 2]
    if 'CompactFlatYPlus' in solids:
        reach[1] = solids['CompactFlatYPlus']['corner'][1]
    if 'CompactFlatYMinus' in solids:
        reach[0] = solids['CompactFlatYMinus']['corner'][1] + solids['CompactFlatYMinus']['width']
    c.wall(0, (0, 0, 0), flange['diameter'] / 2, 0, thick)
    walls = [((0, 0, 0), pilot['diameter'] / 2, thick, pilot['height']), ((0, 0, 0), relief['diameter'] / 2, pilot['height'], end),
             ((0, 0, 0), bore['diameter'] / 2, max(0, bore['base'][0]), min(end, bore['base'][0] + bore['height']))]
    for name, hole in solids.items():
        if 'Hole' not in name or name.endswith('Bore'):
            continue
        wide = solids[name + 'Bore']
        at, wide_at = (0, *hole['base'][1:]), (0, *wide['base'][1:])
        low, high = max(0, wide['base'][0]), min(thick, wide['base'][0] + wide['height'])
        walls.append((wide_at, wide['diameter'] / 2, low, high))
        walls.append((at, hole['diameter'] / 2, *((high, thick) if low == 0 else (0, low))))
    for at, radius, start, stop in walls:
        c.wall(0, at, radius, start, stop)
        c.circle(0, at, radius, start)
        c.circle(0, at, radius, stop)
    box = {'min': [0, reach[0], -flange['diameter'] / 2], 'max': [end, reach[1], flange['diameter'] / 2]}
    return {'bodies': [{'closed': True, 'bbox': box}]}, c.faces, c.edges


def failed(code, edit=lambda solids: None):
    solids = built(code)
    edit(solids)
    return {row[1] for row in checker.evaluate(GEN.parse(code), *measured(solids)).rows if not row[0]}


class Printed(unittest.TestCase):
    def test_every_row(self):
        keys = ('inner_lower', 'inner_upper', 'pilot_d', 'pilot_lower', 'length', 'pilot_l', 'insert_l', 'flange_h', 'flange_t', 'hole_d', 'cbore_d',
                'cbore_t', 'pitch_d', 'hole_f', 'hole_a')
        self.assertEqual({r['key']: tuple(r[k] for k in keys) for r in cat.SIZES.values()}, PRINTED)
        self.assertEqual([l.code for l in GEN.codes() if l.valid], CODES)

    def test_the_printed_hole_patterns_agree_with_each_other(self):
        """P.C.D. of the round flange is A of the two-hole flange and, within the rounding of F and A, the diagonal of the four-hole flange."""
        for d, (*_, pitch, f, a) in PRINTED.items():
            self.assertAlmostEqual(math.hypot(f or 0, a), pitch, delta=.05, msg=d)

    def test_the_counterbores_clear_the_sleeve_and_the_rim(self):
        for code in CODES:
            part = GEN.parse(code)
            for y, z in part.holes:
                self.assertGreater(math.hypot(y, z) - part.cbore / 2, part.pilot / 2, code)
                self.assertLess(math.hypot(y, z) + part.cbore / 2, part.flange / 2, code)
                self.assertLess(abs(y) + part.cbore / 2, part.across[0] / 2, code)


class Shape(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for code in CODES:
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_the_holes_of_each_flange(self):
        self.assertEqual(GEN.parse('JFMA6').holes, [(10, 0), (0, 10), (-10, 0), (0, -10)])
        self.assertEqual(GEN.parse('JFRA12').holes, [(0, 16), (0, -16)])
        self.assertEqual(GEN.parse('JFRA16').holes, [(11, 15.5), (-11, 15.5), (-11, -15.5), (11, -15.5)])

    def test_the_counterbore_from_the_other_side_fails(self):
        def turn(solids):
            for name, solid in solids.items():
                if name.endswith('Bore') and 'Hole' in name:
                    solid['base'][0] = 6 - 4.1
        bad = failed('JFMA12', turn)
        self.assertIn('hole 1 at y +16 z +0: counterbore opens to the free face', bad)

    def test_swapped_letters_fail(self):
        def f_and_a(solids):
            for name, solid in solids.items():
                if name.startswith('CompactHole'):
                    solid['base'][1:] = solid['base'][:0:-1]
        self.assertIn('hole 1 at y +11 z +15.5: d1', failed('JFRA16', f_and_a))
        self.assertIn('hole 1 at y +0 z +16: d1', failed('JFRA12', f_and_a))

        def d1_and_d2(solids):
            one, two = solids['RoundHoleYPlus'], solids['RoundHoleYPlusBore']
            one['diameter'], two['diameter'] = two['diameter'], one['diameter']
        self.assertTrue(failed('JFMA12', d1_and_d2))

        def t_and_the_rest(solids):
            solids['RoundHoleYPlusBore']['height'] = 1 + 6 - 4.1
        self.assertEqual(failed('JFMA12', t_and_the_rest), {'hole 1 at y +16 z +0: t'})

    def test_each_size_has_its_own_row(self):
        for name, field, by, rows in (('ShaftBore', 'diameter', -.09, {'d bore'}), ('SleevePilot', 'diameter', .02, {'D sleeve next to the flange'}),
                                      ('SleeveRelief', 'diameter', .15, {'sleeve relief beyond L1'}),
                                      ('SleeveRelief', 'height', 6, {'L overall length'}),
                                      ('SleevePilot', 'height', -6, {'L1 length of D behind the flange'})):
            def edit(solids):
                solids[name][field] += by
                if (name, field) == ('SleeveRelief', 'height'):
                    solids['ShaftBore']['height'] += by
            with self.subTest(name=name, field=field):
                self.assertEqual(failed('JFMA12', edit), rows)

    def test_a_sleeve_of_one_diameter_fails(self):
        def plain(solids):
            solids['SleeveRelief']['diameter'] = solids['SleevePilot']['diameter']
        self.assertIn('coaxial cylinders (bore, relief, D, H)', failed('JFMA12', plain))

    def test_a_missing_flat_or_a_wrong_flange_fails(self):
        self.assertIn('D+6 over the flats, Y', failed('JFRA12', lambda solids: solids.pop('CompactFlatYPlus')))
        self.assertIn('D+6 over the flats, Y: centered on the bore', failed('JFRA12', lambda solids: solids.pop('CompactFlatYPlus')))
        other = checker.evaluate(GEN.parse('JFRA12'), *measured(built('JFMA12')))
        self.assertIn('mounting holes and counterbores', {row[1] for row in other.rows if not row[0]})


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_bore(self):
        for typ in ('JFMA', 'JFRA'):
            for d in range(1, 32):
                self.assertEqual(self.same(f'{typ}{d}')[1] is None, d in PRINTED, d)

    def test_one_spelling_per_part(self):
        for code in ('jfra10', 'JFRA-10', 'JFRA 10'):
            self.assertEqual(self.same(code), ('JFRA10', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 4)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('JFMA6', 'JFRA16'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('jfma-flanged-bushing').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_the_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])

    def test_a_row_switches_on_only_the_features_of_its_flange(self):
        for code, holes, flats in (('JFMA16', 4, 0), ('JFRA12', 2, 2), ('JFRA16', 4, 2)):
            self.assertEqual(len(built(code)), 4 + 2 * holes + flats, code)


if __name__ == '__main__':
    unittest.main()
