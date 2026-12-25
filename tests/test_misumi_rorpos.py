"""MISUMI plastic rollers with bearings (pp.1152-1153): the printed values, the check, the recipe rows and the two code readers."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import rhai_reader
from tests.roller_recipe import Shared, switch

# 2019 US p.1152, typed from the page. Straight: No. -> D, L range, d, D1, dh, B, bearing.
STRAIGHT = {'20': (20, (15, 100), 6, 15, 10, 5, '696ZZ'), '30': (30, (20, 50), 8, 19, 15, 6, '698ZZ'), '30-10': (30, (20, 50), 10, 22, 15, 6, '6900ZZ'),
            '30-12': (30, (20, 50), 12, 24, 18, 6, '6901ZZ'), '40': (40, (20, 50), 10, 22, 18, 6, '6900ZZ'), '40-12': (40, (20, 50), 12, 24, 18, 6, '6901ZZ'),
            '40-15': (40, (20, 50), 15, 28, 24, 7, '6902ZZ'), '40-20': (40, (20, 50), 20, 32, 24, 7, '6804ZZ'), '50': (50, (30, 100), 12, 28, 24, 8, '6001ZZ'),
            '60': (60, (30, 100), 15, 32, 28, 9, '6002ZZ'), '80': (80, (30, 100), 15, 32, 28, 9, '6002ZZ')}
# Double flanged: No. -> F, ranges of D, L, E and G, d, D1, dh, B, bearing.
FLANGED = {'40': (40, (30, 35), (20, 50), (5, 10), (5, 10), 10, 22, 18, 6, '6900ZZ'), '50': (50, (35, 45), (40, 100), (5, 10), (5, 10), 12, 28, 24, 8, '6001ZZ'),
           '60': (60, (40, 55), (40, 100), (5, 20), (5, 20), 15, 32, 28, 9, '6002ZZ'), '80': (80, (40, 75), (40, 100), (5, 20), (5, 20), 15, 32, 28, 9, '6002ZZ')}
MATERIALS = {'RORPOS': ('polyacetal', 'steel'), 'RORPHS': ('polyacetal', 'stainless steel'), 'RORPES': ('UHMWPE', 'steel'), 'RORPJS': ('UHMWPE', 'stainless steel'),
             'RORPSS': ('polypropylene', 'steel'), 'RORPQS': ('polypropylene', 'stainless steel'), 'RORMCS': ('MC', 'steel'), 'RORPOWF': ('polyacetal', 'steel'),
             'RORPHWF': ('polyacetal', 'stainless steel'), 'RORPEWF': ('UHMWPE', 'steel'), 'RORPJWF': ('UHMWPE', 'stainless steel'), 'RORMCWF': ('MC', 'steel')}
CODE = 'RORPOWF50-D40-L60-E5-G10'                      # F 50, d 12, D1 28, dh 24, B 8; 75 long


class Rorpos(Shared, unittest.TestCase):
    ID = 'misumi.rorpos.plastic-roller'
    KINDS = ['RORPSWF', 'RORP', 'RORASP']

    def test_sizes_and_types(self):
        end = lambda r: (r['d'], r['D1'], r['dh'], r['B'], r['bearing'])
        span = lambda r, letter: (r[letter + '_min'], r[letter + '_max'])
        rows = self.cat.SIZES
        self.assertEqual({k[2:]: (r['outer'], span(r, 'L'), *end(r)) for k, r in rows.items() if k[0] == 'S'}, STRAIGHT)
        self.assertEqual({k[2:]: (r['outer'], *(span(r, x) for x in 'DLEG'), *end(r)) for k, r in rows.items() if k[0] == 'F'}, FLANGED)
        self.assertEqual({k: (t['material'].split()[0], t['bearing']) for k, t in self.cat.TYPES.items()}, MATERIALS)
        for name, kind in self.cat.TYPES.items():
            self.assertEqual((kind['group'], kind['sizes']), ('F', '|'.join(FLANGED)) if name.endswith('WF') else ('S', '|'.join(STRAIGHT)), name)

    def test_recipe_rows_hold_the_printed_sizes(self):
        for design, prefix, first, table in (('rorpos-straight-roller', 'S', 'barrel_d', STRAIGHT), ('rorpos-double-flanged', 'F', 'flange_d', FLANGED)):
            got = {name: [row['param:' + k] for k in (first, 'bore_d', 'seat_d', 'inner_d', 'seat_l')] for name, row in self.rows(design).items()}
            self.assertEqual(got, {f'{prefix}-{no}': [str(v) for v in (r[0], *r[-5:-1])] for no, r in table.items()})

    def test_straight_codes_by_no_and_length(self):
        for name in MATERIALS:
            for no in (*STRAIGHT, '20-6', '30-15', '25'):
                for length in (14, 15, 19, 20, 29, 30, 50, 51, 100, 101):
                    code = f'{name}{no}-L{length}'
                    fits = not name.endswith('WF') and no in STRAIGHT and STRAIGHT[no][1][0] <= length <= STRAIGHT[no][1][1]
                    self.assertEqual(self.same_or_unread(code), code if fits else None, code)

    def test_flanged_codes_at_the_ends_of_every_range(self):
        for no, row in FLANGED.items():
            middle = [(low + high) // 2 for low, high in row[1:5]]
            for at, letter in enumerate('DLEG'):
                low, high = row[1 + at]
                for given in (low - 1, low, high, high + 1):
                    values = [*middle[:at], given, *middle[at + 1:]]
                    code = f'RORPOWF{no}' + ''.join(f'-{x}{v}' for x, v in zip('DLEG', values))
                    accepted, message = self.same(code)
                    self.assertEqual(accepted, code if low <= given <= high else None, code)
                    if not accepted:
                        self.assertIn(f': {letter} {given} mm is outside the printed range {low} to {high} mm', message)

    def test_missing_letters_name_the_code(self):
        self.refused('RORPOS30-10-30', 'RORPOS30-10-30: did you mean RORPOS30-10-L30?')
        self.refused('RORPOWF50-40-60-5-10', f'RORPOWF50-40-60-5-10: did you mean {CODE}?')
        for code in ('RORPOWF50-D40-L60-G10-E5', 'RORPOWF50-L60-D40-E5-G10', 'RORPOWF50-D40-L60-E5', 'RORPOS30--L30', 'RORPOS30L30'):
            self.assertIsNone(self.same_or_unread(code), code)
        for code in (CODE.lower(), 'RORPOWF 50-D40-L60-E5-G10', 'RORPOWF50-D 40-L60-E5-G10'):
            self.assertEqual(self.same(code), (CODE, None), code)

    def test_the_flanges_are_not_interchangeable(self):
        """E is at x = 0. The part turned end for end is the code with E and G swapped, and fails here; so does D in the place of F."""
        self.assertEqual(self.failed(CODE), set())
        near, far = 'E, the flange at x = 0: down to D at x = 5', 'G, the flange at the far end: down to D at x = 65'

        def turned(m):
            for step in m['bodies']['RollerBody']['steps']:
                step[0], step[1] = 75 - step[1], 75 - step[0]
        self.assertTrue({near, far} <= self.failed(CODE, turned))

        def swapped(m):
            switch(m, 'RollerBody', 25, 99)
            switch(m, 'RollerBody', 20, 25)
            switch(m, 'RollerBody', 99, 20)
        self.assertTrue(self.failed(CODE, swapped))

        def wide(m):
            next(s for s in m['bodies']['RollerBody']['steps'] if s[2] == 25 and s[0] == 0)[1] += 1
        found = self.failed(CODE, wide)
        self.assertTrue({near, 'L between the flanges'} <= found and far not in found)

    def test_a_wrong_dimension_fails(self):
        for (body, old, new), row in {('RollerBody', 12, 11): 'roller: dh between the bearings', ('RollerBody', 14, 14.2): 'roller: D1 seats of the bearings',
                                      ('RollerBody', 20, 19.5): 'D between the flanges', ('RollerBody', 25, 25.5): 'F across the flanges', ('BearingStart', 6, 7): 'bearing at x = 0: d bore',
                                      ('BearingEnd', 14, 13): 'bearing at the far end: D1 in the roller'}.items():
            self.assertIn(row, self.failed(CODE, lambda m: switch(m, body, old, new)))
        self.assertIn('D outside diameter', self.failed('RORPOS40-L30', lambda m: switch(m, 'RollerBody', 20, 20.1)))

        def deeper(m):
            next(c for c in m['bodies']['RollerBody']['cuts'] if c[2] == 14 and c[0] > 30)[0] -= 2
        found = self.failed(CODE, deeper)
        self.assertTrue('roller: seat B deep, to x = 67' in found and 'roller: seat B deep, to x = 8' not in found)

    def test_a_design_reads_back_as_its_code(self):
        for line in self.gen.codes():
            if line.valid:
                design, _ = rhai_reader.read(self.gen.dir, line.code)
                reader = rhai_reader.readers(self.gen.dir)[design]
                reply = reader.parse(line.code)[0]
                f = reader.call('fields', reply['configuration'], reply['parameters'])
                code = f"{f['part_type']}{f['size']}"
                if design == 'rorpos-straight-roller':
                    code += (f"-{f['bore']}" if 'bore' in f else '') + f"-L{f['length_mm']}"
                else:
                    code += f"-D{f['barrel']}-L{f['length_mm']}-E{f['near']}-G{f['far']}"
                self.assertEqual(code, line.code)


if __name__ == '__main__':
    unittest.main()
