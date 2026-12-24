"""MISUMI press-fit rollers with bearings (p.1156): the printed values, the check, the recipe rows and the two code readers."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests.roller_recipe import Shared, WithBearings

# 2019 US p.1156, typed from the page: D -> L values, d, D1, dh, B, bearing.
PRINTED = {25: ([20, 25, 30, 40, 50], 6, 15, 10, 5, 'B696ZZ'), 30: ([20, 25, 30, 40, 50], 8, 19, 15, 6, 'B698ZZ'), 35: ([25, 30, 40, 50], 10, 22, 18, 6, 'B6900ZZ'),
           40: ([25, 30, 40, 50], 12, 28, 24, 8, 'B6001ZZ'), 50: ([25, 30, 40, 50], 15, 32, 28, 9, 'B6002ZZ')}
OFFERED = {'RORUSP': ('UDC', 'SB'), 'RORUAP': ('UDC', 'SB'), 'RORMSP': ('SB',), 'RORMAP': ('SB',), 'RORSSP': (), 'RORSAP': ()}


class Rorusp(Shared, WithBearings, unittest.TestCase):
    ID = 'misumi.rorusp.bearing-roller'
    KINDS = ['ROUSP', 'RORUS', 'RORASP']
    LINED = 'RORUSP40-30'

    def test_sizes_and_types(self):
        self.assertEqual({r['D']: ([int(v) for v in r['lengths'].split('|')], r['d'], r['D1'], r['dh'], r['B'], r['bearing']) for r in self.cat.SIZES.values()}, PRINTED)
        self.assertEqual({k: (t['core'].split()[0], t['hardness'], t['bearing']) for k, t in self.cat.TYPES.items()},
                         {'RORUSP': ('304', 'Shore A90', 'steel'), 'RORUAP': ('aluminum', 'Shore A90', 'steel'), 'RORMSP': ('304', 'Shore A65', 'steel'),
                          'RORMAP': ('aluminum', 'Shore A65', 'steel'), 'RORSSP': ('304', 'Shore A25', 'steel'), 'RORSAP': ('aluminum', 'Shore A25', 'steel')})
        self.assertEqual((self.cat.DRAWING['lining'], self.cat.DRAWING['l_tolerance']), (3, '+-0.3 mm'))

    def test_recipe_rows_hold_the_printed_sizes(self):
        keys = ('outer_d', 'core_d', 'inner_d', 'seat_d', 'seat_l', 'bore_d')
        self.assertEqual({name: [row['param:' + k] for k in keys] for name, row in self.rows('rorusp-press-fit-roller').items()},
                         {f'U-{D}': [str(v) for v in (D, D - 6, dh, D1, B, d)] for D, (_, d, D1, dh, B, _) in PRINTED.items()})

    def test_every_type_reads_every_size_the_same_in_both_readers(self):
        for name in OFFERED:
            for D in (20, 25, 30, 35, 40, 50, 60):
                for length in (15, 20, 25, 27, 30, 40, 50, 100):
                    code = f'{name}{D}-{length}'
                    self.assertEqual(self.same(code)[0], code if D in PRINTED and length in PRINTED[D][0] else None, code)

    def test_alterations_by_cover(self):
        for name, allowed in OFFERED.items():
            for alt in ('UDC', 'SB', 'UDC-SB', 'MC'):
                code = f'{name}30-30-{alt}'
                self.assertEqual(self.same(code)[0], code if alt in allowed else None, code)
        self.assertEqual((self.gen.parse('RORUSP30-30-SB').bearing_material, self.gen.parse('RORUSP30-30-UDC').bearing_material), ('stainless steel', 'steel'))
        self.assertIn('antistatic', self.gen.parse('RORUSP30-30-UDC').surface)

    def test_a_missing_hyphen_names_the_code(self):
        self.refused('RORUSP2530', 'RORUSP2530: did you mean RORUSP25-30?')
        self.refused('RORUSP25-30SB', 'RORUSP25-30SB: did you mean RORUSP25-30-SB?')


if __name__ == '__main__':
    unittest.main()
