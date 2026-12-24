"""MISUMI pipe rollers (p.1157): the printed values, the check, the recipe rows and the two code readers."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import rhai_reader
from tests.roller_recipe import Shared, switch

# 2019 US p.1157, typed from the page: D -> {d: d1 of aluminum}, d1 of steel, d1 of stainless steel, D1, B.
SIZES = {20: ({6: 11, 8: 11}, 12, 13, 15, 10), 30: ({8: 15, 10: 15, 12: 15}, 15.8, 18, 22, 10), 40: ({12: 17, 15: 17, 20: 22}, 22.7, 22, 33, 10),
         50: ({15: 17, 20: 27, 25: 27}, 30, 28, 40, 10), 60: ({20: 22, 25: 32, 30: 32}, None, None, 45, 10), 80: ({25: 41, 30: 41, 35: 41}, None, None, 55, 15)}
SHORT, LONG = [100, 150, 200], [100, 150, 200, 250, 300, 350, 400, 450, 500]
LINED = ['ROLAU', 'ROLAG']
DESIGN = 'rolla-pipe-roller'


class Rolla(Shared, unittest.TestCase):
    ID = 'misumi.rolla.pipe-roller'
    KINDS = ['RORLA', 'ROLA', 'ROAUS']

    def test_sizes_and_types(self):
        want = {f'{D}-{d}': (inner, steel, stainless, seat, b, '|'.join(map(str, SHORT if D == 20 else LONG)))
                for D, (bores, steel, stainless, seat, b) in SIZES.items() for d, inner in bores.items()}
        self.assertEqual({k: (r['aluminum'], r['steel'], r['stainless'], r['D1'], r['B'], r['lengths']) for k, r in self.cat.SIZES.items()}, want)
        self.assertEqual({k: (t['column'], t['lined'], t['hardness']) for k, t in self.cat.TYPES.items()},
                         {'ROLLA': ('aluminum', 'no', 'none printed'), 'ROLAU': ('aluminum', 'yes', 'Shore A90'), 'ROLAG': ('aluminum', 'yes', 'Shore A70'),
                          'ROLLM': ('steel', 'no', 'none printed'), 'ROLLS': ('stainless', 'no', 'none printed')})

    def test_recipe_rows_hold_the_printed_sizes(self):
        want = {}
        for D, (bores, steel, stainless, seat, b) in SIZES.items():
            for d, aluminum in bores.items():
                for prefix, inner in (('A', aluminum), ('M', steel), ('S', stainless)):
                    if inner:
                        want[f'{prefix}-{D}-{d}'] = ([str(v) for v in (D, inner, seat, b, d, D)], True)
                for t in (3, 5, 10):
                    want[f'U-{D}-{d}-{t}'] = ([str(v) for v in (D, aluminum, seat, b, d, D + 2 * t)], False)
        for name, row in self.rows(DESIGN).items():
            self.assertEqual(row['suppress:LiningBlank'], row['suppress:LiningBore'], name)
        self.assertEqual({name: ([row['param:' + k] for k in ('pipe_d', 'inner_d', 'seat_d', 'seat_l', 'bore_d', 'lining_d')], row['suppress:LiningBlank'])
                          for name, row in self.rows(DESIGN).items()}, want)

    def test_every_type_reads_every_size_the_same_in_both_readers(self):
        for name in self.cat.TYPES:
            for D in (20, 25, 30, 40, 50, 60, 80):
                bores, steel, stainless, _, _ = SIZES.get(D, ({}, None, None, 0, 0))
                made = {'ROLLM': steel, 'ROLLS': stainless}.get(name, True)
                for d in (6, 8, 12, 15, 20, 25, 30, 35):
                    for length in (50, 100, 200, 250, 500):
                        for t in ('', '-T3', '-T4', '-T10'):
                            code = f'{name}{D}{t}-{d}-L{length}'
                            fits = made and d in bores and length in (SHORT if D == 20 else LONG) and (t in ('-T3', '-T10') if name in LINED else not t)
                            self.assertEqual(self.same(code)[0], code if fits else None, code)

    def test_the_cut_length_stays_below_the_longest_listed_one(self):
        for D, d, longest in ((20, 8, 199), (30, 8, 499)):
            for length in (49, 50, 151, 199, 200, 499, 500):
                code = f'ROLLA{D}-{d}-LC{length}'
                self.assertEqual(self.same(code)[0], code if 50 <= length <= longest else None, code)

    def test_an_offered_correction_is_a_real_code(self):
        for code in ('ROLLA30-8-L120', 'ROLAU30-8-L100', 'ROLAG50-20-LC333', 'ROLLA30-T3-8-L100', 'ROLLA30-8-100', 'ROLAU30-T3-8-253', 'ROLLM20-8-120'):
            _, message = self.same(code)
            named = message.rstrip('?').replace('did you mean ', 'order ').split('order ')[1].split(' or ')
            for other in named:
                self.assertEqual(self.same(other), (other, None))
        for code in ('ROLLA20-8-L250', 'ROLLA30-8-L550', 'ROLAU30-8-L120'):         # no single code would be right
            self.assertNotIn('order', self.same(code)[1])

    def test_a_loose_code_is_read_as_one_part(self):
        for code in ('ROLAU30 T3-8-LC253', 'ROLAU30T3-8-LC253', 'rolau30-t3-8-lc253', 'ROLAU-30-T3-8-LC253', ' ROLAU30-T3-8-LC253 ', 'ROLAU30-T3-8-LC 253'):
            self.assertEqual(self.same(code), ('ROLAU30-T3-8-LC253', None), code)
        for code in ('ROLAU30--T3-8-LC253', 'ROLAU30-T3-8LC253', 'ROLAU30-T3-8-LC253.5', 'ROLAU30-T3-8-LC253-', 'ROLAU30-T3-08-LC253', 'ROLAU30-8-T3-LC253'):
            self.assertIsNone(self.same_or_unread(code), code)

    def test_a_wrong_dimension_fails(self):
        code = 'ROLAU40-T5-15-L200'                     # d1 17, D1 33, B 10, 50 over the lining
        self.assertEqual(self.failed(code), set())
        for (body, old, new), row in {('Pipe', 8.5, 11): 'pipe: d1 inside of the pipe', ('Pipe', 16.5, 16): 'pipe: D1 seats of the bushings',
                                      ('Pipe', 20, 20.1): 'pipe: D outside of the pipe', ('BushingStart', 7.5, 6): 'bushing at x = 0: d bore, printed H9',
                                      ('BushingEnd', 7.5, 6): 'bushing at the far end: d bore, printed H9', ('BushingEnd', 16.5, 16): 'bushing at the far end: D1 in the pipe',
                                      ('Lining', 20, 19): 'lining: inside on D', ('Lining', 25, 20.5): 'lining: outside D + 2T'}.items():
            self.assertIn(row, self.failed(code, lambda m: switch(m, body, old, new)))

    def test_the_lining_lies_outside_the_pipe_diameter(self):
        """The other rollers of the catalog are D over the lining; this one drawn that way fails."""
        def inward(m):
            switch(m, 'Pipe', 20, 18)
            switch(m, 'Lining', 20, 18)
            switch(m, 'Lining', 25, 20)
        self.assertTrue({'pipe: D outside of the pipe', 'lining: inside on D', 'lining: outside D + 2T'} <= self.failed('ROLAU40-T5-15-L200', inward))
        self.assertEqual(self.gen.parse('ROLAU40-T5-15-L200').outer, 50)

    def test_each_end_has_its_seat_and_its_bushing(self):
        code = 'ROLLA40-15-L200'
        self.assertEqual(self.failed(code), set())

        def one_seat(m):
            m['bodies']['Pipe']['cuts'] = [c for c in m['bodies']['Pipe']['cuts'] if not (c[2] == 16.5 and c[0] > 100)]
        found = self.failed(code, one_seat)
        self.assertTrue({'pipe: D1 opens in the end face at x = 200', 'pipe: seat B deep, to x = 190'} <= found)
        self.assertNotIn('pipe: seat B deep, to x = 10', found)

        def deeper(m):
            next(c for c in m['bodies']['Pipe']['cuts'] if c[2] == 16.5 and c[0] < 100)[1] += 5
        self.assertIn('pipe: seat B deep, to x = 10', self.failed(code, deeper))

        def pushed_in(m):
            for step in m['bodies']['BushingEnd']['steps'] + m['bodies']['BushingEnd']['cuts']:
                step[0] -= 2
                step[1] -= 2
        self.assertTrue({'bushing at the far end: starts at', 'bushing at the far end: ends at'} <= self.failed(code, pushed_in))
        self.assertTrue(self.failed(code, lambda m: m['bodies'].pop('BushingEnd')))

    def test_a_design_reads_back_as_its_code(self):
        reader = rhai_reader.readers(self.gen.dir)[DESIGN]
        for line in self.gen.codes():
            if line.valid:
                reply = reader.parse(line.code)[0]
                f = reader.call('fields', reply['configuration'], reply['parameters'])
                code = f"{f['part_type']}{f['size']}" + (f"-T{f['lining']}" if 'lining' in f else '') + f"-{f['bore']}-" + (f"LC{f['cut']}" if 'cut' in f else f"L{f['length_mm']}")
                self.assertEqual(code, line.code)


if __name__ == '__main__':
    unittest.main()
