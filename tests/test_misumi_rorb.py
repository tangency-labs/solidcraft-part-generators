"""MISUMI rollers with bearings, straight and crowned (pp.1148-1149): the printed values, the check, the recipe rows and the two code readers."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests.roller_recipe import Shared, WithBearings, model, replies

TO_50, TO_100 = [25, 30, 40, 50], [25, 30, 40, 50, 60, 70, 80, 90, 100]
# 2019 US p.1148, typed from the page. L Selectable: No. -> D, L values, d, D1, dh, B, bearing.
LISTED = {'20': (20, [15, 20, *TO_50], 6, 15, 10, 5, '696ZZ'), '25': (25, [20, *TO_100], 6, 15, 10, 5, '696ZZ'), '30': (30, [20, *TO_100], 8, 19, 15, 6, '698ZZ'),
          '35A': (35, TO_50, 8, 22, 15, 7, '608ZZ'), '35': (35, TO_100, 10, 22, 18, 6, '6900ZZ'), '40A': (40, TO_50, 10, 26, 18, 8, '6000ZZ'),
          '40': (40, TO_100, 12, 28, 24, 8, '6001ZZ'), '50A': (50, TO_50, 12, 32, 24, 10, '6201ZZ'), '50': (50, TO_100, 15, 32, 28, 9, '6002ZZ')}
# L Configurable: No. -> D, lowest and highest L, d, D1, dh, B, bearing. p.1149 splits L of 50 and 50A at 50/51, p.1148 does not: both must allow it.
STEPS = {'25': (25, (21, 49), 6, 15, 10, 5, '696ZZ'), '30': (30, (21, 49), 8, 19, 15, 6, '698ZZ'), '35A': (35, (26, 49), 8, 22, 18, 7, '608ZZ'),
         '35': (35, (26, 49), 10, 22, 18, 6, '6900ZZ'), '40A': (40, (26, 49), 10, 26, 18, 8, '6000ZZ'), '40': (40, (26, 49), 12, 28, 24, 8, '6001ZZ'),
         '50A': (50, (51, 99), 12, 32, 24, 10, '6201ZZ'), '50': (50, (26, 50), 15, 32, 28, 9, '6002ZZ')}
PLAIN, CROWNED_PLAIN = ['RORB', 'RORM', 'RORS', 'RORA'], ['ROCRB', 'ROCRM', 'ROCRS', 'ROCRA']
URETHANE = ['RORKS', 'RORKA', 'RORUS', 'RORUZ', 'RORUA', 'RORUP', 'RORGS', 'RORGA', 'RORHS', 'RORHA']
SOFT = ['RORSS', 'RORSA', 'RORJS', 'RORJA', 'RORWS', 'RORTS', 'RORTA', 'RORNS', 'RORNA']
CROWNED = ['ROCRUS', 'ROCRUA', 'ROCRGS', 'ROCRGA', 'ROCRHS', 'ROCRSS']
IN_STEPS = {'ROFRUS': 'RORUS', 'ROFRUA': 'RORUA', 'ROFRGA': 'RORGA', 'ROFRHA': 'RORHA', 'ROFRSS': 'RORSS', 'ROFRTS': 'RORTS'}
ANTISTATIC = ['RORUS', 'RORUZ', 'RORUA', 'RORUP', 'ROFRUS', 'ROFRUA', 'ROCRUS', 'ROCRUA']


def offered(name, size, length):
    if name in IN_STEPS:
        return size in STEPS and STEPS[size][1][0] <= length <= STEPS[size][1][1]
    if size not in LISTED or length not in LISTED[size][1] or (size == '20' and name not in PLAIN + CROWNED_PLAIN) or (name == 'RORUP' and size.endswith('A')):
        return False
    return length <= 50 or size == '50' or name in PLAIN + URETHANE         # p.1149: the longer rollers of the other types


class Rorb(Shared, WithBearings, unittest.TestCase):
    ID = 'misumi.rorb.bearing-roller'
    KINDS = ['ROLB', 'ROUS', 'RORUSP']
    LINED = 'RORUS40-30'

    def test_sizes_and_types(self):
        size = lambda r: (r['d'], r['D1'], r['dh'], r['B'], r['bearing'])
        rows = self.cat.SIZES
        self.assertEqual({k[5:]: (r['D'], [int(v) for v in r['lengths'].split('|')], *size(r)) for k, r in rows.items() if k.startswith('full-')}, LISTED)
        self.assertEqual({k[13:]: (r['D'], (r['l_min'], r['l_max']), *size(r)) for k, r in rows.items() if k.startswith('configurable-')}, STEPS)
        self.assertEqual({k[6:]: size(r) for k, r in rows.items() if k.startswith('short-')}, {k: v[2:] for k, v in LISTED.items()})
        self.assertEqual(set(self.cat.TYPES), {*PLAIN, *CROWNED_PLAIN, *URETHANE, *SOFT, *CROWNED, *IN_STEPS})
        for name, kind in self.cat.TYPES.items():
            self.assertEqual((kind['lined'], kind['shape']), ('no' if name in PLAIN + CROWNED_PLAIN else 'yes', 'crowned' if name.startswith('ROC') else 'straight'), name)
            self.assertEqual(kind['bearing'], 'stainless steel' if name == 'RORUZ' else 'steel', name)

    def test_recipe_rows_hold_the_printed_sizes(self):
        def rows(design, *keys):
            return {name: [row['param:' + k] for k in keys] for name, row in self.rows(design).items()}

        def want(prefix, table, lining, core=True):
            return {f'{prefix}-{no}': [str(v) for v in (D, *([D - 2 * lining] if core else []), dh, D1, B, d)] for no, (D, _, d, D1, dh, B, _) in table.items()}
        lined, bore = {k: v for k, v in LISTED.items() if k != '20'}, ('inner_d', 'seat_d', 'seat_l', 'bore_d')
        self.assertEqual(rows('rorb-straight-roller', 'outer_d', 'core_d', *bore), {**want('C', LISTED, 0), **want('U', lined, 3), **want('F', STEPS, 3)})
        self.assertEqual(rows('rorb-crowned-core', 'outer_d', *bore), want('C', LISTED, 0, core=False))
        self.assertEqual(rows('rorb-crowned-lined', 'outer_d', 'core_d', *bore), want('U', lined, 3))
        for name, row in self.rows('rorb-straight-roller').items():
            self.assertEqual((row['suppress:LiningBlank'], row['suppress:LiningBore']), (name[0] == 'C',) * 2, name)

    def test_every_type_reads_every_size_the_same_in_both_readers(self):
        for name in self.cat.TYPES:
            for size in (*LISTED, '30A', '60'):
                for length in (15, 20, 21, 27, 50, 60, 99, 100):
                    code = f'{name}{size}-{length}'
                    self.assertEqual(self.same(code)[0], code if offered(name, size, length) else None, code)

    def test_a_length_of_the_other_table_is_named(self):
        for steps, listed in IN_STEPS.items():
            self.assertTrue(self.same(f'{listed}30-27')[1].endswith(f'; offered: {steps}30-27'))
            self.assertTrue(self.same(f'{steps}30-50-SB')[1].endswith(f'; offered: {listed}30-50-SB'))
        self.assertNotIn('offered:', self.same('RORKS30-27')[1])

    def test_alterations_by_type(self):
        for name in self.cat.TYPES:
            for alt in ('UDC', 'SB'):
                code = f'{name}40-30-{alt}'
                self.assertEqual(self.same(code)[0], code if (name in ANTISTATIC if alt == 'UDC' else name != 'RORUZ') else None, code)

    def test_the_a_sizes_have_their_own_bearing(self):
        for plain, wide in (('RORUS35-30', 'RORUS35A-30'), ('RORUS40-30', 'RORUS40A-30'), ('RORUS50-30', 'RORUS50A-30')):
            verdict = {r[1]: r[0] for r in self.checker.evaluate(self.gen.parse(plain), *replies(model(self.gen, wide))).rows}
            self.assertFalse(verdict['bearing at x = 0: d bore'], wide)
            self.assertTrue(verdict['D outside diameter of the straight roller'], wide)
        self.assertEqual((self.gen.parse('RORSS35A-30').inner, self.gen.parse('ROFRSS35A-30').inner), (15, 18))         # each type has its own table
        for code in ('RORUS40a-30', 'RORUS40 A-30'):
            self.assertEqual(self.same(code), ('RORUS40A-30', None))

    def test_the_crown(self):
        """0.3 lower on the radius at both ends; a straight roller, a deeper crown and one that is 0.3 on the diameter fail."""
        for code, body in (('ROCRS40-30', 'Core'), ('ROCRUS40-30', 'Lining')):
            self.assertEqual(self.failed(code), set())
            ends = {f'crown: the end face at x = {x} is 0.3 lower on the radius than D' for x in (0, 30)}
            for lower in (.15, .6):
                def other(m):
                    a, b, _, top = m['bodies'][body]['crown']
                    m['bodies'][body]['crown'] = (a, b, top - lower, top)
                self.assertTrue(ends <= self.failed(code, other), code)

            def straight(m):
                m['bodies'][body].update(crown=None, steps=[[0, 30, 20]])
            self.assertTrue({'crowned: no straight wall on the outside', *ends} <= self.failed(code, straight), code)

            def smaller(m):
                a, b, end, top = m['bodies'][body]['crown']
                m['bodies'][body]['crown'] = (a, b, end, top - .1)
            self.assertIn(f'{body.lower()}: D across, +Y side', self.failed(code, smaller), code)


if __name__ == '__main__':
    unittest.main()
