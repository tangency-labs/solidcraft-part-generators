"""MISUMI tapped rollers (p.1144): the printed values, the check, the recipe rows and the two code readers."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader
from tests.roller_recipe import Coded, Shared

# 2019 US p.1144, typed from the page: D -> d values, L values, M.
PRINTED = {20: ([8], [15, 20, 25, 30, 40, 50], 'M3'), 25: ([8, 10, 12], [15, 20, 25, 30, 40, 50], 'M3'),
           30: ([8, 10, 12, 15], [15, 20, 25, 30, 40, 50], 'M3'), 35: ([10, 12, 15, 20], [20, 25, 30, 40, 50], 'M4'),
           40: ([10, 12, 15, 20], [20, 25, 30, 40, 50], 'M4'), 50: ([12, 15, 20, 25], [25, 30, 40, 50, 100], 'M5'),
           60: ([12, 15, 20, 25, 30], [30, 40, 50, 100], 'M5'), 80: ([15, 20, 25, 30], [40, 50, 100], 'M5')}
# type -> shape, lining, core, hardness
TYPES = {'ROLSN': ('straight', 'no', '304', 'none'), 'ROLAN': ('straight', 'no', 'aluminum', 'none'),
         'ROUSN': ('straight', 'yes', '304', 'A90'), 'ROUAN': ('straight', 'yes', 'aluminum', 'A90'),
         'ROGSN': ('straight', 'yes', '304', 'A70'), 'ROGAN': ('straight', 'yes', 'aluminum', 'A70'),
         'ROHSN': ('straight', 'yes', '304', 'A50'), 'ROHAN': ('straight', 'yes', 'aluminum', 'A50'),
         'ROCSN': ('crowned', 'no', '304', 'none'), 'ROCAN': ('crowned', 'no', 'aluminum', 'none'),
         'ROCUSN': ('crowned', 'yes', '304', 'A90'), 'ROCUAN': ('crowned', 'yes', 'aluminum', 'A90')}


class Rolsn(Shared, Coded, unittest.TestCase):
    ID = 'misumi.rolsn.tapped-roller'
    KINDS = ['ROUS', 'ROLS', 'ROXXN']
    HOLES = 18
    LONG, OTHER_BORE, TAPPED, RELIEVED, STRADDLED = 'ROUSN50-12-100', 15, 'ROUSN50-12-30', 'ROLSN50-12-100', 'ROLSN50-12-50'

    def test_sizes_and_types(self):
        self.assertEqual({int(k): ([int(v) for v in str(r['bores']).split('|')], [int(v) for v in r['lengths'].split('|')], r['tap'])
                          for k, r in self.cat.SIZES.items()}, PRINTED)
        self.assertEqual({k: (t['shape'], t['lined'], t['core'].split()[0], t['hardness'].replace('Shore ', '').split()[0]) for k, t in self.cat.TYPES.items()}, TYPES)

    def test_recipe_rows_hold_the_printed_sizes(self):
        for design in self.designs:
            rows = self.rows(design)
            kinds = {'rolsn-straight-roller': 'CU', 'rolsn-crowned-core': 'C', 'rolsn-crowned-lined': 'U'}[design]
            self.assertEqual(set(rows), {f'{k}-{D}-{d}' for k in kinds for D, r in PRINTED.items() for d in r[0]})
            for name, row in rows.items():
                kind, D, d = name.split('-')
                size = PRINTED[int(D)][2]
                self.assertEqual((row['param:outer_d'], row['param:bore_d']), (D, d))
                if design != 'rolsn-crowned-core':
                    self.assertEqual((row['param:core_d'], row['param:clear_d']), (str(int(D) - 6 if kind == 'U' else int(D)), str(int(size[1:]) + 1)))
                live = {k for k, v in row.items() if k.startswith('suppress:') and not v}
                want = {f'suppress:{f}{size}{side}' for f in ('Hole', 'Tap') for side in ('Top', 'Front')}
                if kind == 'U':
                    want |= {'suppress:ClearTop', 'suppress:ClearFront'}
                    want |= {'suppress:LiningBlank', 'suppress:LiningBore'} if design == 'rolsn-straight-roller' else set()
                self.assertEqual(live, want, name)

    def test_every_type_reads_every_size_the_same_in_both_readers(self):
        for name in TYPES:
            for D, (bores, lengths, _) in PRINTED.items():
                for d in (bores[0], bores[-1], bores[-1] + 1):
                    for length in {lengths[0], lengths[-1], lengths[0] - 1, lengths[-1] + 1}:
                        code = f'{name}{D}-{d}-{length}'
                        self.assertEqual(self.same(code)[0], code if d in bores and length in lengths else None, code)

    def test_the_antistatic_lining_replaces_shore_a90_only(self):
        for name, (_, _, _, hardness) in TYPES.items():
            code = f'{name}30-10-30-UDC'
            self.assertEqual(self.same(code)[0], code if hardness == 'A90' else None)

    def test_the_printed_place_of_the_tapped_holes_is_a_catalog_row(self):
        """p.1144 prints L/2; only the reach of the thread is our drawing."""
        self.assertIs(self.results('ROUSN50-12-30')['tapped hole at L/2, +Z, up'], True)

    def test_a_crowned_roller_needs_its_crown(self):
        for code, body in (('ROCSN50-12-100', 'Core'), ('ROCUSN50-12-100', 'Lining')):
            def flat(m):
                a, b, _, top = m['bodies'][body]['crown']
                m['bodies'][body].update(crown=None, steps=[[a, b, top]])
            self.assertIn('crowned: no straight wall on the outside', self.failed(code, flat))

    def test_a_thread_that_stops_short_of_a_wall_fails(self):
        """The tapped holes run through the wall of the core. The length is not printed: right, the row is a GAP and never a PASS."""
        rows = ['thread through the wall of the core, +Z, up', 'thread through the wall of the core, -Y, toward the viewer']
        self.assert_reach(self.TAPPED, rows)
        self.assert_reach(self.RELIEVED, rows)
        self.assert_reach(self.STRADDLED, rows, .5)     # a relief shorter than the hole is wide: the inner end may lie on d or on d + 1

    def test_a_roller_without_its_holes_fails(self):
        def plain(m):
            m['threads'].clear()
        self.assertIn('threads', self.failed('ROLSN50-12-50', plain))

    def test_the_other_rollers_are_left_to_their_own_generator(self):
        for code in ('ROLS30-8-30', 'ROUS30-8-30-MC'):
            self.assertEqual(rhai_reader.read(self.gen.dir, code), (None, 'no template'))
            self.assertEqual(registry.find(code).id, 'misumi.rols.roller')


if __name__ == '__main__':
    unittest.main()
