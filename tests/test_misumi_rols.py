"""MISUMI straight and crowned rollers (p.1142): the printed values, the check, the recipe rows and the two code readers."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import rhai_reader
from tests.roller_recipe import Coded, Shared

# 2019 US p.1142, typed from the page: D -> d values, selectable L, configurable L range; p.1143: M of the MC alteration.
PRINTED = {20: ([8], [15, 20, 25, 30, 40, 50], (16, 49), 'M3'), 25: ([8, 10, 12], [15, 20, 25, 30, 40, 50], (16, 49), 'M3'),
           30: ([8, 10, 12, 15], [15, 20, 25, 30, 40, 50], (16, 49), 'M3'), 35: ([10, 12, 15, 20], [20, 25, 30, 40, 50], (21, 49), 'M4'),
           40: ([10, 12, 15, 20], [20, 25, 30, 40, 50], (21, 49), 'M4'), 50: ([12, 15, 20, 25], [25, 30, 40, 50, 100], (26, 99), 'M5'),
           60: ([12, 15, 20, 25, 30], [30, 40, 50, 100], (31, 99), 'M5'), 80: ([15, 20, 25, 30], [40, 50, 100], (41, 99), 'M5')}
PLAIN = ['ROLB', 'ROLM', 'ROLS', 'ROLA', 'ROCS', 'ROCA']
CROWNED = ['ROCS', 'ROCA', 'ROCUS', 'ROCUA', 'ROCGS', 'ROCGA', 'ROCHS', 'ROCHA', 'ROCSS', 'ROFCUA']
CONFIGURABLE = {'ROFUS': 'ROUS', 'ROFUA': 'ROUA', 'ROFGA': 'ROGA', 'ROFHS': 'ROHS', 'ROFHA': 'ROHA', 'ROFSS': 'ROSS', 'ROFCUA': 'ROCUA'}
UP_TO_50 = ['ROSS', 'ROSA', 'ROJA', 'ROCSS', 'RONA', 'ROFSS']


class Rols(Shared, Coded, unittest.TestCase):
    ID = 'misumi.rols.roller'
    KINDS = ['ROUSN', 'ROLAU', 'ROUSP', 'ROXX']
    HOLES = 18
    LONG, OTHER_BORE, TAPPED, RELIEVED, STRADDLED = 'ROUS50-12-100', 15, 'ROUS50-12-30-MC', 'ROLS50-12-100-MC', 'ROLS50-12-50-MC'

    def test_sizes(self):
        self.assertEqual({int(k): ([int(v) for v in str(r['bores']).split('|')], [int(v) for v in r['lengths'].split('|')], (r['l_min'], r['l_max']), r['tap'])
                          for k, r in self.cat.SIZES.items()}, PRINTED)

    def test_types(self):
        self.assertEqual(len(self.cat.TYPES), 36)
        for name, kind in self.cat.TYPES.items():
            self.assertEqual(kind['shape'], 'crowned' if name in CROWNED else 'straight', name)
            self.assertEqual(kind['lined'], 'no' if name in PLAIN else 'yes', name)
            self.assertEqual(kind['lengths'], 'configurable' if name in CONFIGURABLE else 'selectable', name)
            self.assertEqual(kind['sizes'], '20|25|30|35|40|50' + ('' if name in UP_TO_50 else '|60|80'), name)
            self.assertEqual(kind['core'].split()[0], {'B': '1045', 'M': '1045', 'S': '304', 'A': 'aluminum'}[name[-1]], name)
        for name, partner in CONFIGURABLE.items():
            self.assertEqual((self.cat.TYPES[name]['pair'], self.cat.TYPES[partner]['pair']), (partner, name))

    def test_recipe_rows_hold_the_printed_sizes(self):
        for design in self.designs:
            rows = self.rows(design)
            kinds = {'rols-straight-roller': 'CU', 'rols-crowned-core': 'C', 'rols-crowned-lined': 'U'}[design]
            self.assertEqual(set(rows), {f'{k}-{D}-{d}{mc}' for k in kinds for D, r in PRINTED.items() for d in r[0] for mc in ('', '-MC')})
            for name, row in rows.items():
                kind, D, d, *mc = name.split('-')
                self.assertEqual((row['param:outer_d'], row['param:bore_d']), (D, d))
                size = PRINTED[int(D)][3]
                if design != 'rols-crowned-core':
                    self.assertEqual((row['param:core_d'], row['param:clear_d']), (str(int(D) - 6 if kind == 'U' else int(D)), str(int(size[1:]) + 1)))
                live = {k for k, v in row.items() if k.startswith('suppress:') and not v}
                want = {f'suppress:{f}{size}{side}' for f in ('Hole', 'Tap') for side in ('Top', 'Front')} if mc else set()
                if kind == 'U':
                    want |= {'suppress:ClearTop', 'suppress:ClearFront'} if mc else set()
                    want |= {'suppress:LiningBlank', 'suppress:LiningBore'} if design == 'rols-straight-roller' else set()
                self.assertEqual(live, want, name)

    def test_every_type_reads_every_size_the_same_in_both_readers(self):
        for name in self.cat.TYPES:
            for D, (bores, lengths, (low, high), _) in PRINTED.items():
                offered = D <= 50 or name not in UP_TO_50
                for d in (bores[0], bores[-1], bores[-1] + 1):
                    for length in {lengths[0], lengths[-1], lengths[0] - 1, lengths[-1] + 1, low, high, low - 1, high + 1}:
                        code = f'{name}{D}-{d}-{length}'
                        fits = low <= length <= high if name in CONFIGURABLE else length in lengths
                        self.assertEqual(self.same(code)[0], code if offered and d in bores and fits else None, code)

    def test_alterations_by_lining(self):
        for name, kind in self.cat.TYPES.items():
            soft = 'silicone' in kind['surface'] or 'NBR' in kind['surface']
            length = 40 if name in CONFIGURABLE else 30
            code = f'{name}30-10-{length}'
            self.assertEqual(self.same(code + '-MC')[0], None if soft else code + '-MC')
            natural = name in ('ROUS', 'ROUA', 'ROFUS', 'ROFUA', 'ROCUS', 'ROCUA', 'ROFCUA')
            self.assertEqual(self.same(code + '-UDC')[0], code + '-UDC' if natural else None)

    def test_the_relief_starts_beyond_four_bore_diameters(self):
        for code, relief in (('ROFUS20-8-32', False), ('ROFUS20-8-33', True), ('ROLS50-25-100', False), ('ROLS50-20-100', True)):
            self.assertEqual(self.gen.parse(code).relief, relief)
            design, _ = rhai_reader.read(self.gen.dir, code)
            sent = rhai_reader.readers(self.gen.dir)[design].parse(code)[0]['parameters']
            self.assertEqual(sent['relief'], int(relief))
            self.assertGreater(sent['relief_len'], 0)

    def test_a_crowned_roller_needs_its_crown(self):
        for code, body in (('ROCS50-12-100', 'Core'), ('ROCUS50-12-100', 'Lining')):
            def flat(m):
                a, b, _, top = m['bodies'][body]['crown']
                m['bodies'][body].update(crown=None, steps=[[a, b, top]])

            def deeper(m):
                a, b, end, top = m['bodies'][body]['crown']
                m['bodies'][body]['crown'] = (a, b, end - .3, top)
            self.assertIn('crowned: no straight wall on the outside', self.failed(code, flat))
            self.assertIn('crown: the end face at x = 0 is 0.3 lower on the radius than D', self.failed(code, deeper))

        def crowned(m):
            step = m['bodies']['Lining']['steps'][0]
            m['bodies']['Lining'].update(crown=(step[0], step[1], step[2] - .3, step[2]), steps=[])
        self.assertIn('D outside diameter of the straight roller', self.failed('ROUS50-12-100', crowned))

    def test_a_thread_that_stops_short_of_a_wall_fails(self):
        """The tapped holes run through the wall of the core. The length is not printed: right, the row is a GAP and never a PASS."""
        rows = ['thread through the wall of the core, +Z, up', 'thread through the wall of the core, -Y, toward the viewer']
        self.assert_reach(self.TAPPED, rows)
        self.assert_reach(self.RELIEVED, rows)
        self.assert_reach(self.STRADDLED, rows, .5)     # a relief shorter than the hole is wide: the inner end may lie on d or on d + 1

    def test_the_tapped_types_are_left_to_their_own_generator(self):
        for code in ('ROLSN30-8-30', 'ROCUSN30-8-30'):
            self.assertEqual(rhai_reader.read(self.gen.dir, code), (None, 'no template'))


if __name__ == '__main__':
    unittest.main()
