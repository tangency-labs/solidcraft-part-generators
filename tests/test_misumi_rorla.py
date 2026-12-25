"""MISUMI pipe rollers with bearings (pp.1158-1159): the printed values, the check, the recipe rows and the two code readers."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import rhai_reader
from tests.roller_recipe import Shared, model, replies, switch

# 2019 US p.1158, typed from the page: (D, d) -> bore, d1 of aluminum, steel and stainless steel, D1, B, bearing.
SIZES = {(20, '6'): (6, 11, 12, 13, 15, 5, 'B696ZZ'), (20, '8'): (8, 11, 12, 13, 16, 5, 'B688ZZ'), (30, '8'): (8, 15, None, None, 19, 6, 'B698ZZ'),
         (30, '8A'): (8, 15, 15.8, 18, 22, 7, 'B608ZZ'), (30, '10'): (10, 15, 15.8, 18, 22, 6, 'B6900ZZ'), (30, '12'): (12, 15, 15.8, 18, 24, 6, 'B6901ZZ'),
         (35, '10'): (10, 17, 18.1, 18, 22, 6, 'B6900ZZ'), (35, '12'): (12, 17, 18.1, 18, 24, 6, 'B6901ZZ'), (35, '15'): (15, 17, 18.1, 18, 28, 7, 'B6902ZZ'),
         (40, '8'): (8, 17, 18.7, 20, 24, 8, 'B628ZZ'), (40, '10'): (10, 17, 18.7, 20, 26, 8, 'B6000ZZ'), (40, '12'): (12, 22, 18.7, 20, 24, 6, 'B6901ZZ'),
         (40, '15'): (15, 17, 18.7, 20, 28, 7, 'B6902ZZ'), (40, '20'): (20, 22, 22.7, 22, 32, 7, 'B6804ZZ'), (50, '10'): (10, 17, 18, 22, 30, 9, 'B6200ZZ'),
         (50, '12'): (12, 22, 18, 22, 28, 8, 'B6001ZZ'), (50, '15'): (15, 17, 18, 22, 28, 7, 'B6902ZZ'), (50, '20'): (20, 27, 30, 28, 37, 9, 'B6904ZZ'),
         (50, '25'): (25, 27, 30, 28, 42, 9, 'B6905ZZ'), (60, '12'): (12, 22, None, None, 32, 10, 'B6201ZZ'), (60, '15'): (15, 22, None, None, 32, 9, 'B6002ZZ'),
         (60, '20'): (20, 22, None, None, 37, 9, 'B6904ZZ'), (60, '25'): (25, 32, None, None, 42, 9, 'B6905ZZ'), (60, '30'): (30, 32, None, None, 47, 9, 'B6906ZZ'),
         (80, '25'): (25, 41, None, None, 52, 15, 'B6205ZZ'), (80, '30'): (30, 41, None, None, 55, 13, 'B6006ZZ'), (80, '35'): (35, 41, None, None, 55, 10, 'B6907ZZ')}
SHORT, LONG = [100, 150, 200], [100, 150, 200, 250, 300, 350, 400, 450, 500]
# p.1159: the D values of the availability tables, and the column of d1.
ALUMINUM, STEEL, COATED_STEEL = (20, 30, 40, 50, 60, 80), (20, 30, 35, 40, 50), (20, 30, 40, 50)
OFFERED = {'RORLA': (ALUMINUM, 1), 'RORLAK': (ALUMINUM, 1), 'RORLAU': (ALUMINUM, 1), 'RORLAG': (ALUMINUM, 1), 'RORLAH': ((), 1),
           'RORLM': (STEEL, 2), 'RORLS': (STEEL, 3), 'RORLSU': (COATED_STEEL, 3), 'RORLSG': (COATED_STEEL, 3), 'RORLSH': (COATED_STEEL, 3)}
PLAIN = ['RORLA', 'RORLM', 'RORLS']
DESIGN = 'rorla-pipe-roller'


class Rorla(Shared, unittest.TestCase):
    ID = 'misumi.rorla.bearing-pipe-roller'
    KINDS = ['ROLLA', 'RORA', 'RORLX']

    def test_sizes_and_types(self):
        self.assertEqual({(r['D'], str(r['d'])): tuple(r[k] for k in ('bore', 'aluminum', 'steel', 'stainless', 'D1', 'B', 'bearing')) for r in self.cat.SIZES.values()}, SIZES)
        self.assertEqual({r['D']: r['lengths'] for r in self.cat.SIZES.values()},
                         {D: '|'.join(map(str, SHORT if D == 20 else LONG)) for D in (20, 30, 35, 40, 50, 60, 80)})
        self.assertEqual({k: (t['sizes'], [None, 'aluminum', 'steel', 'stainless'].index(t['column']), t['lined']) for k, t in self.cat.TYPES.items()},
                         {k: ('|'.join(map(str, Ds)) or 'none', column, 'no' if k in PLAIN else 'yes') for k, (Ds, column) in OFFERED.items()})
        hard = {'K': 'A95', 'U': 'A90', 'G': 'A70', 'H': 'A50'}
        for name, kind in self.cat.TYPES.items():
            self.assertEqual(kind['hardness'], 'none printed' if name in PLAIN else 'Shore ' + hard[name[-1]], name)

    def test_recipe_rows_hold_the_printed_sizes(self):
        want = {}
        for prefix, name in (('A', 'RORLA'), ('M', 'RORLM'), ('S', 'RORLS'), ('U', 'RORLAU'), ('V', 'RORLSU')):
            offered, column = OFFERED[name]
            for (D, d), size in SIZES.items():
                if D in offered and size[column]:
                    want[f'{prefix}-{D}-{d}'] = ([str(v) for v in (D, size[column], size[4], size[5], size[0])], name in PLAIN)
        for name, row in self.rows(DESIGN).items():
            self.assertEqual(row['suppress:LiningBlank'], row['suppress:LiningBore'], name)
        self.assertEqual({name: ([row['param:' + k] for k in ('pipe_d', 'inner_d', 'seat_d', 'seat_l', 'bore_d')], row['suppress:LiningBlank'])
                          for name, row in self.rows(DESIGN).items()}, want)

    def test_every_type_reads_every_size_the_same_in_both_readers(self):
        for name, (offered, column) in OFFERED.items():
            for D in (20, 25, 30, 35, 40, 50, 60, 80):
                for d in ('6', '8', '8A', '10', '12', '15', '20', '25', '30', '35'):
                    size = SIZES.get((D, d))
                    for length in (100, 120, 250):
                        for t in ('', '-T3', '-T4', '-T10'):
                            code = f'{name}{D}{t}-{d}-L{length}'
                            fits = (D in offered and size and size[column] and length in (SHORT if D == 20 else LONG)
                                    and (not t if name in PLAIN else t in ('-T3', '-T10')))
                            self.assertEqual(self.same(code)[0], code if fits else None, code)

    def test_the_two_bearings_of_bore_8(self):
        """8 and 8A have the same bore and another seat; one built for the other fails."""
        self.assertEqual([(p.bore, p.seat, p.width, p.bearing) for p in map(self.gen.parse, ('RORLA30-8-L100', 'RORLA30-8A-L100'))], [(8, 19, 6, 'B698ZZ'), (8, 22, 7, 'B608ZZ')])
        verdict = {r[1]: r[0] for r in self.checker.evaluate(self.gen.parse('RORLA30-8-L100'), *replies(model(self.gen, 'RORLA30-8A-L100'))).rows}
        self.assertFalse(verdict['pipe: D1 seats of the bearings'])
        self.assertFalse(verdict['bearing at x = 0: ends at'])
        self.assertTrue(verdict['bearing at x = 0: d bore'])
        for code in ('RORLA30-8a-L100', 'RORLA30-8 A-L100'):
            self.assertEqual(self.same(code), ('RORLA30-8A-L100', None), code)

    def test_the_cut_length_stays_below_the_longest_listed_one(self):
        for D, d, longest in ((20, 8, 199), (30, 8, 490)):
            for length in (49, 50, 151, 199, 200, 490, 491, 500):
                code = f'RORLA{D}-{d}-LC{length}'
                self.assertEqual(self.same(code)[0], code if 50 <= length <= longest else None, code)

    def test_an_offered_correction_is_a_real_code(self):
        for code in ('RORLA30-8-L120', 'RORLAU30-8-L100', 'RORLAG50-20-LC333', 'RORLA30-T3-8-L100', 'RORLA30-8-100', 'RORLAU30-T3-8-253', 'RORLM20-8-120'):
            _, message = self.same(code)
            named = message.rstrip('?').replace('did you mean ', 'order ').split('order ')[1].split(' or ')
            for other in named:
                self.assertEqual(self.same(other), (other, None))
        for code in ('RORLA20-8-L250', 'RORLA30-8-L550', 'RORLAU30-8-L120'):         # no single code would be right
            self.assertNotIn('order', self.same(code)[1])

    def test_a_loose_code_is_read_as_one_part(self):
        for code in ('RORLAU30 T3-8-LC253', 'RORLAU30T3-8-LC253', 'rorlau30-t3-8-lc253', 'RORLAU-30-T3-8-LC253', ' RORLAU30-T3-8-LC253 ', 'RORLAU30-T3-8-LC 253'):
            self.assertEqual(self.same(code), ('RORLAU30-T3-8-LC253', None), code)
        for code in ('RORLAU30--T3-8-LC253', 'RORLAU30-T3-8LC253', 'RORLAU30-T3-8-LC253.5', 'RORLAU30-T3-8-LC253-', 'RORLAU30-T3-08-LC253', 'RORLAU30-8-T3-LC253'):
            self.assertIsNone(self.same_or_unread(code), code)

    def test_a_wrong_dimension_fails(self):
        code = 'RORLAU40-T5-15-L200'                     # d1 17, D1 28, B 7, 50 over the lining
        self.assertEqual(self.failed(code), set())
        for (body, old, new), row in {('Pipe', 8.5, 11): 'pipe: d1 inside of the pipe', ('Pipe', 14, 16): 'pipe: D1 seats of the bearings',
                                      ('Pipe', 20, 20.1): 'pipe: D outside of the pipe', ('BearingStart', 7.5, 7): 'bearing at x = 0: d bore',
                                      ('BearingEnd', 7.5, 7): 'bearing at the far end: d bore', ('BearingEnd', 14, 16): 'bearing at the far end: D1 in the pipe',
                                      ('Lining', 20, 19): 'lining: inside on D', ('Lining', 25, 20.5): 'lining: outside D + 2T'}.items():
            self.assertIn(row, self.failed(code, lambda m: switch(m, body, old, new)))

    def test_the_lining_lies_outside_the_pipe_diameter(self):
        """The other rollers of the catalog are D over the lining; this one drawn that way fails."""
        def inward(m):
            switch(m, 'Pipe', 20, 18)
            switch(m, 'Lining', 20, 18)
            switch(m, 'Lining', 25, 20)
        self.assertTrue({'pipe: D outside of the pipe', 'lining: inside on D', 'lining: outside D + 2T'} <= self.failed('RORLAU40-T5-15-L200', inward))
        self.assertEqual(self.gen.parse('RORLAU40-T5-15-L200').outer, 50)

    def test_each_end_has_its_seat_and_its_bearing(self):
        code = 'RORLA40-15-L200'
        self.assertEqual(self.failed(code), set())

        def one_seat(m):
            m['bodies']['Pipe']['cuts'] = [c for c in m['bodies']['Pipe']['cuts'] if not (c[2] == 14 and c[0] > 100)]
        found = self.failed(code, one_seat)
        self.assertTrue({'pipe: D1 opens in the end face at x = 200', 'pipe: seat B deep, to x = 193'} <= found)
        self.assertNotIn('pipe: seat B deep, to x = 7', found)

        def deeper(m):
            next(c for c in m['bodies']['Pipe']['cuts'] if c[2] == 14 and c[0] < 100)[1] += 5
        self.assertIn('pipe: seat B deep, to x = 7', self.failed(code, deeper))

        def pushed_in(m):
            for step in m['bodies']['BearingEnd']['steps'] + m['bodies']['BearingEnd']['cuts']:
                step[0] -= 2
                step[1] -= 2
        self.assertTrue({'bearing at the far end: starts at', 'bearing at the far end: ends at'} <= self.failed(code, pushed_in))
        self.assertTrue(self.failed(code, lambda m: m['bodies'].pop('BearingEnd')))

    def test_a_design_reads_back_as_its_code(self):
        reader = rhai_reader.readers(self.gen.dir)[DESIGN]
        for line in self.gen.codes():
            if line.valid:
                reply = reader.parse(line.code)[0]
                f = reader.call('fields', reply['configuration'], reply['parameters'])
                code = f"{f['part_type']}{f['size']}" + (f"-T{f['lining']}" if 'lining' in f else '') + f"-{f['bore']}{'A' if 'wide' in f else ''}-" + (f"LC{f['cut']}" if 'cut' in f else f"L{f['length_mm']}")
                self.assertEqual(code, line.code)


if __name__ == '__main__':
    unittest.main()
