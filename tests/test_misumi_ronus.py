"""MISUMI straight rollers with set screw holes (p.1154): the printed values, the check, the recipe rows and the two code readers."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import rhai_reader
from tests.roller_recipe import Shared, model, replies, switch

# 2019 US p.1154, typed from the page: D -> d values, L values, T values, B, M.
SIX, TENS = [15, 20, 25, 30, 40, 50], [30, 40, 50, 60, 70, 80, 90, 100]
FIXED = {20: ([8], SIX, [3], 8, 'M3'), 25: ([8, 10, 12], SIX, [3], 8, 'M3'), 30: ([8, 10, 12, 15], SIX, [3], 8, 'M3'),
         35: ([10, 12, 15], SIX[1:], [3], 8, 'M4'), 40: ([10, 12, 15], SIX[1:], [3], 8, 'M4'), 50: ([12, 15], [25, 30, 40, 50, 100], [3], 10, 'M5')}
THICK = {40: ([10, 12, 15], [30, 40, 50], [5], 10, 'M5'), 50: ([10, 12, 15], TENS, [5, 10], 10, 'M5'), 60: ([12, 15, 20], TENS, [5, 10], 10, 'M5'),
         80: ([15, 20, 25], TENS, [5, 10], 12, 'M6'), 100: ([20, 25, 30], TENS, [5, 10], 12, 'M6')}
ONE_END = ['ROEKUS', 'ROEKUA', 'ROEKGS', 'ROEKGA', 'ROEKHA']
BOTH = ['ROENUS', 'ROENUA', 'ROENGA', 'ROENHA']
SELECTABLE_L = ['RONUS', 'RONUA', 'RONGS', 'RONGA', 'RONHA', 'RONSS', 'RONSA', 'RONTS']
A90 = ['RONUS', 'RONUA', 'ROEKUS', 'ROEKUA', 'ROENUS', 'ROENUA']


class Ronus(Shared, unittest.TestCase):
    ID = 'misumi.ronus.set-screw-roller'
    KINDS = ['ROUS', 'ROEUS', 'RONAS']
    HOLES = 16

    def test_sizes_and_types(self):
        numbers = lambda cell: [int(v) for v in str(cell).split('|')]
        for group, printed in (('fixed', FIXED), ('thick', THICK)):
            self.assertEqual({r['D']: (numbers(r['bores']), numbers(r['lengths']), numbers(r['linings']), r['collar'], r['tap'])
                              for r in self.cat.SIZES.values() if r['group'] == group}, printed)
        self.assertEqual({k: (t['group'], t['ends']) for k, t in self.cat.TYPES.items()},
                         {**{t: ('fixed', 2) for t in SELECTABLE_L}, **{t: ('thick', 1) for t in ONE_END}, **{t: ('thick', 2) for t in BOTH}})
        for name, kind in self.cat.TYPES.items():
            self.assertEqual(kind['core'].split()[0], '304' if name.endswith('S') else 'aluminum', name)
            hard = 'A70' if 'G' in name or name in ('RONSS', 'RONSA') else 'A50' if 'H' in name else 'A90'
            self.assertEqual(kind['hardness'], 'Shore ' + hard, name)

    def test_recipe_rows_hold_the_printed_sizes(self):
        rows, want = self.rows('ronus-set-screw-roller'), {}
        for kind, printed, far in (('N', FIXED, True), ('K', THICK, False), ('E', THICK, True)):
            for D, (bores, _, linings, b, m) in printed.items():
                for d in bores:
                    for t in linings:
                        want[f'{kind}-{D}-{d}-{t}'] = ([str(v) for v in (D, D - 2 * t, d, b, b if far else 0)],
                                                       {f'suppress:{f}{m}{end}{side}' for f in ('Hole', 'Tap') for end in (['Near', 'Far'] if far else ['Near'])
                                                        for side in ('Top', 'Front')})
        got = {name: ([row['param:' + k] for k in ('outer_d', 'core_d', 'bore_d', 'collar_b', 'far_b')],
                      {k for k, v in row.items() if k.startswith('suppress:') and not v}) for name, row in rows.items()}
        self.assertEqual(got, want)

    def test_every_type_reads_every_size_the_same_in_both_readers(self):
        for name in (*SELECTABLE_L, *ONE_END, *BOTH):
            fixed = name in SELECTABLE_L
            for D in (20, 25, 30, 35, 40, 50, 60, 80, 100):
                bores, lengths, linings, _, _ = (FIXED if fixed else THICK).get(D, ([], [], [], 0, ''))
                for d in (8, 15, 20, 30):
                    for length in (15, 30, 50, 60, 100):
                        for t in ('', '-T3', '-T5', '-T10'):
                            code = f'{name}{D}-{d}-{length}{t}'
                            fits = d in bores and length in lengths and (not t if fixed else t and int(t[2:]) in linings)
                            self.assertEqual(self.same(code)[0], code if fits else None, code)

    def test_the_antistatic_lining_replaces_shore_a90_urethane_only(self):
        for name in self.cat.TYPES:
            code = f'{name}40-10-30' + ('' if name in SELECTABLE_L else '-T5') + '-UDC'
            self.assertEqual(self.same(code)[0], code if name in A90 else None)

    def test_an_offered_correction_is_a_real_code(self):
        for code in ('ROEKUA50-15-80', 'ROEKUA50-15-80-UDC', 'RONUS20-8-30-T3', 'RONUS20-8-30-T3-UDC', 'ROEKUA50-15-80T10', 'ROEKUA5015-80-T10'):
            _, message = self.same(code)
            named = message.rstrip('?').replace('did you mean ', 'order ').split('order ')[1].split(' or ')
            self.assertTrue(named)
            for other in named:
                self.assertEqual(self.same(other), (other, None))
        self.assertNotIn('order', self.same('ROEKGA50-15-80-UDC')[1])       # the type has no antistatic lining at all

    def test_a_wrong_dimension_fails(self):
        code = 'ROENUS50-15-80-T5'                      # core 40, total 100, relief from 30 to 70
        self.assertEqual(self.failed(code), set())
        for (body, old, new), row in {('Core', 7.5, 7.6): 'd bore', ('Core', 8, 8.2): 'relief diameter d + 1', ('Core', 20, 19.5): 'core diameter D - 2T',
                                      ('Lining', 25, 25.1): 'D over the lining', ('Lining', 20, 19.5): 'T thickness of the lining'}.items():
            self.assertIn(row, self.failed(code, lambda m: switch(m, body, old, new)))

        def shifted(m):
            m['bodies']['Lining']['steps'][0][0] += 1
            m['bodies']['Lining']['steps'][0][1] += 1
        self.assertTrue({'lining starts at B', 'far end of the lining'} <= self.failed(code, shifted))

        def shorter(m):
            m['bodies']['Core']['steps'][0][1] -= 1
        self.assertIn('core: total length L + 2B', self.failed(code, shorter))

    def test_the_set_screw_holes_have_their_ends_and_sides(self):
        code = 'ROENUS50-15-80-T5'
        near, far = 'set screw hole at x = 5, B/2 from its end, ', 'set screw hole at x = 95, B/2 from its end, '
        up, viewer = '+Z, up', '-Y, toward the viewer'

        def mirrored(m):
            for hole in m['bodies']['Core']['holes']:
                hole['side'] = -hole['side']
        self.assertTrue({near + up, near + viewer, far + up, far + viewer} <= self.failed(code, mirrored))

        def moved(m):
            for hole in m['bodies']['Core']['holes']:
                hole['x'] += 1 if hole['x'] > 50 else 0
        found = self.failed(code, moved)
        self.assertTrue({far + up, far + viewer} <= found and near + up not in found)

        def one_gone(m):
            m['threads'].pop()
        self.assertIn('threads', self.failed(code, one_gone))

    def test_a_thread_that_stops_short_of_a_wall_fails(self):
        """The set screw holes run through the wall of the core. The length is not printed: right, the row is a GAP and never a PASS."""
        names = [f'thread at x = {x} through the wall of the core, {side}' for x in (5, 95) for side in ('+Z, up', '-Y, toward the viewer')]
        self.assert_reach('ROENUS50-15-80-T5', names)
        self.assertIs(self.results('ROENUS50-15-80-T5')['set screw hole at x = 5, B/2 from its end, +Z, up'], True)     # B/2 is printed

    def test_one_end_is_not_both_ends(self):
        """The holes and the bare end are at x = 0; the part turned end for end, or with two bare ends, fails."""
        code = 'ROEKUS50-15-80-T5'
        self.assertEqual(self.gen.parse(code).total, 90)
        self.assertEqual(self.failed(code), set())
        both = {r[1] for r in self.checker.evaluate(self.gen.parse(code), *replies(model(self.gen, 'ROENUS50-15-80-T5'))).rows if not r[0]}
        self.assertTrue({'threads', 'core: total length L + B'} <= both)

        def turned(m):
            step = m['bodies']['Lining']['steps'][0]
            step[0], step[1] = 0, 80
            for hole in m['bodies']['Core']['holes']:
                hole['x'] = 90 - hole['x']
        self.assertTrue({'lining starts at B', 'set screw hole at x = 5, B/2 from its end, +Z, up'} <= self.failed(code, turned))

    def test_the_relief_follows_the_length_of_the_core(self):
        for code, relief in (('RONUS30-15-40', False), ('RONUS30-15-50', True), ('ROEKUS40-12-30-T5', False), ('ROENUS40-12-30-T5', True)):
            sent = rhai_reader.readers(self.gen.dir)['ronus-set-screw-roller'].parse(code)[0]['parameters']
            self.assertEqual((self.gen.parse(code).relief, sent['relief']), (relief, int(relief)), code)

    def test_a_design_reads_back_as_its_code(self):
        reader = rhai_reader.readers(self.gen.dir)['ronus-set-screw-roller']
        for line in self.gen.codes():
            if line.valid:
                reply = reader.parse(line.code)[0]
                f = reader.call('fields', reply['configuration'], reply['parameters'])
                code = f"{f['part_type']}{f['size']}-{f['bore']}-{f['length_mm']}" + (f"-T{f['lining']}" if 'lining' in f else '') + (f"-{f['alt']}" if 'alt' in f else '')
                self.assertEqual(code, line.code)


if __name__ == '__main__':
    unittest.main()
