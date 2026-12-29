"""MISUMI press-fit straight rollers (p.1155): the printed values, the check, the recipe rows and the two code readers."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader
from tests.roller_recipe import Coded, Shared

# 2019 US p.1155, typed from the page: D -> d values, L values, M of the MC alteration.
PRINTED = {20: ([8], [15, 20, 25, 30, 40, 50], 'M3'), 25: ([8, 10, 12], [15, 20, 25, 30, 40, 50], 'M3'),
           30: ([8, 10, 12, 15], [15, 20, 25, 30, 40, 50], 'M3'), 35: ([10, 12, 15, 20], [20, 25, 30, 40, 50], 'M4'),
           40: ([10, 12, 15, 20], [20, 25, 30, 40, 50], 'M4'), 50: ([12, 15, 20, 25], [25, 30, 40, 50], 'M5')}
SPONGE = (25, 30, 50)


class Rousp(Shared, Coded, unittest.TestCase):
    ID = 'misumi.rousp.press-fit-roller'
    KINDS = ['ROUS', 'ROMA', 'ROASP']
    HOLES = 6
    LONG, OTHER_BORE, TAPPED, RELIEVED, STRADDLED = 'ROUSP30-8-50', 10, 'ROUSP50-12-30-MC', 'ROUSP30-8-50-MC', 'ROUSP50-12-50-MC'

    def test_sizes_and_types(self):
        self.assertEqual({int(k): ([int(v) for v in str(r['bores']).split('|')], [int(v) for v in r['lengths'].split('|')], r['tap'])
                          for k, r in self.cat.SIZES.items()}, PRINTED)
        self.assertEqual({k: (t['core'].split()[0], t['hardness'], t['sizes']) for k, t in self.cat.TYPES.items()},
                         {'ROUSP': ('304', 'Shore A90', '20|25|30|35|40|50'), 'ROUAP': ('aluminum', 'Shore A90', '20|25|30|35|40|50'),
                          'ROMAP': ('aluminum', 'Shore A65', '20|25|30|35|40|50'), 'ROSAP': ('aluminum', 'Shore A25', '25|30|50')})
        self.assertEqual(self.cat.DRAWING['l_tolerance'], '+-0.3 mm')

    def test_recipe_rows_hold_the_printed_sizes(self):
        rows = self.rows('rousp-press-fit-roller')
        self.assertEqual(set(rows), {f'U-{D}-{d}{mc}' for D, r in PRINTED.items() for d in r[0] for mc in ('', '-MC')})
        for name, row in rows.items():
            _, D, d, *mc = name.split('-')
            size = PRINTED[int(D)][2]
            self.assertEqual([row['param:' + k] for k in ('outer_d', 'core_d', 'bore_d', 'clear_d')], [D, str(int(D) - 6), d, str(int(size[1:]) + 1)])
            live = {k for k, v in row.items() if k.startswith('suppress:') and not v}
            want = {f'suppress:{f}{size}{side}' for f in ('Hole', 'Tap') for side in ('Top', 'Front')} | {'suppress:ClearTop', 'suppress:ClearFront'}
            self.assertEqual(live, want if mc else set(), name)

    def test_every_type_reads_every_size_the_same_in_both_readers(self):
        for name in self.cat.TYPES:
            for D, (bores, lengths, _) in PRINTED.items():
                for d in {*bores, bores[-1] + 1}:
                    for length in {*lengths, lengths[0] - 1, 100}:
                        code = f'{name}{D}-{d}-{length}'
                        fits = d in bores and length in lengths and (name != 'ROSAP' or D in SPONGE)
                        self.assertEqual(self.same(code)[0], code if fits else None, code)

    def test_alterations_by_cover(self):
        offered = {'ROUSP': ('MC', 'UDC'), 'ROUAP': ('MC', 'UDC'), 'ROMAP': ('MC',), 'ROSAP': ()}
        for name, allowed in offered.items():
            for alt in ('MC', 'UDC'):
                code = f'{name}30-10-30-{alt}'
                self.assertEqual(self.same(code)[0], code if alt in allowed else None)

    def test_the_place_of_the_tapped_holes_is_not_a_catalog_value(self):
        """p.1155 draws the holes at mid-length without a dimension: the row is a GAP, and another place still fails."""
        names = {'tapped hole at L/2, +Z, up', 'tapped hole at L/2, -Y, toward the viewer'}
        self.assertEqual({self.results('ROUSP50-12-30-MC')[name] for name in names}, {'GAP'})

        def moved(m):
            for hole in m['bodies']['Core']['holes']:
                hole['x'] += .01
        self.assertLessEqual(names, self.failed('ROUSP50-12-30-MC', moved))

    def test_the_baked_rollers_are_left_to_their_own_generator(self):
        for code in ('ROUS30-8-30', 'ROMA30-8-30'):
            self.assertEqual(rhai_reader.read(self.gen.dir, code), (None, 'no template'))
            self.assertEqual(registry.find(code).id, 'misumi.rols.roller')


if __name__ == '__main__':
    unittest.main()
