"""MISUMI aluminum rollers AROE (p.1156): the printed ranges, the check, the recipe and the two code readers."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import rhai_reader
from tests.roller_recipe import Shared, model, replies, switch

EXAMPLE = 'AROE30-100-24-B6-P22'


class Aroe(Shared, unittest.TestCase):
    ID = 'misumi.aroe.aluminum-roller'
    KINDS = ['AROS', 'ROE', 'AROEE']
    HOLES = 0

    def garble(self, rng):
        code = super().garble(rng)
        return rng.choice((code, code, code.replace('-B', 'B'), code.replace('B', '').replace('P', ''), code.replace('B', 'B-')))

    def test_printed_ranges(self):
        """2019 US p.1156, typed from the page."""
        self.assertEqual(sorted(self.cat.SIZES), ['30', '40', '50', '60'])
        self.assertEqual({k: (r['low'], r['high'], r['less'], r['of']) for k, r in self.cat.RANGES.items()},
                         {'L': (50, 300, None, None), 'd': (19, 55, 5, 'D'), 'B': (4, 15, None, None), 'P': (15, 53, 2, 'd')})

    def test_recipe_rows_hold_the_printed_sizes(self):
        self.assertEqual(self.rows('aroe-aluminum-roller'), {str(D): {'param:outer_d': str(D)} for D in (30, 40, 50, 60)})

    def test_both_readers_agree_at_every_limit(self):
        for D in (30, 40, 50, 60):
            for length in (49, 50, 300, 301):
                for d in (18, 19, D - 5, D - 4):
                    for b in (3, 4, 15, 16):
                        for p in (14, 15, d - 2, d - 1):
                            code = f'AROE{D}-{length}-{d}-B{b}-P{p}'
                            fits = 50 <= length <= 300 and 19 <= d <= min(55, D - 5) and 4 <= b <= 15 and 15 <= p <= min(53, d - 2)
                            self.assertEqual(self.same(code)[0], code if fits else None, code)

    def test_a_wrong_dimension_fails(self):
        self.assertEqual(self.failed(EXAMPLE), set())
        self.assertEqual(self.failed(EXAMPLE, lambda m: switch(m, 'Roller', 12, 12.1)) & {'d seat', 'P bore between the seats'}, {'d seat'})
        self.assertIn('P bore between the seats', self.failed(EXAMPLE, lambda m: switch(m, 'Roller', 11, 10.5)))
        self.assertIn('D outside diameter', self.failed(EXAMPLE, lambda m: switch(m, 'Roller', 15, 14.9)))

        def shorter(m):
            m['bodies']['Roller']['steps'][0][1] = 99
        self.assertIn('L to the other end face', self.failed(EXAMPLE, shorter))

        def deeper(at):
            def edit(m):
                seat = next(c for c in m['bodies']['Roller']['cuts'] if c[2] == 12 and (c[0] < 0) == (at == 0))
                seat[1 if at == 0 else 0] += 1 if at == 0 else -1
            return edit
        self.assertEqual(self.failed(EXAMPLE, deeper(0)), {'B: the seat at x = 0 ends at x = 6, on P'})
        self.assertEqual(self.failed(EXAMPLE, deeper(1)), {'B: the seat at x = 100 ends at x = 94, on P'})

        def one_seat(m):
            cuts = m['bodies']['Roller']['cuts']
            cuts.remove(next(c for c in cuts if c[2] == 12 and c[0] > 0))
        self.assertIn('B: the seat at x = 100 ends at x = 94, on P', self.failed(EXAMPLE, one_seat))

    def test_swapped_letters_fail(self):
        """A part built for one code never passes as another whose letters are exchanged."""
        built = replies(model(self.gen, 'AROE40-60-30-B15-P19'))
        for other in ('AROE40-60-30-B15-P20', 'AROE40-60-30-B14-P19', 'AROE50-60-30-B15-P19', 'AROE40-61-30-B15-P19', 'AROE40-60-21-B15-P19'):
            rows = self.checker.evaluate(self.gen.parse(other), *built).rows
            self.assertTrue([r for r in rows if not r[0]], other)

    def test_missing_letters_and_hyphens_name_the_code(self):
        for code, run in (('AROE30-100-24-6-22', 'AROE30-100-24-6-22'), ('AROE30-100-24B6P22', 'AROE30-100-24B6P22'), ('AROE30-100-24B6-P22', 'AROE30-100-24B6P22')):
            self.refused(code, f'{run}: did you mean {EXAMPLE}?')
        self.assertIsNone(self.same('AROE30-100-26-6-22')[0])

    def test_a_loose_code_is_read_as_one_part(self):
        for code in (EXAMPLE.lower(), 'AROE-30-100-24-B6-P22', 'AROE 30-100-24-B6-P22'):
            self.assertEqual(self.same(code), (EXAMPLE, None))

    def test_a_design_reads_back_as_its_code(self):
        reader = rhai_reader.readers(self.gen.dir)['aroe-aluminum-roller']
        for line in self.gen.codes():
            if line.valid:
                reply = reader.parse(line.code)[0]
                f = reader.call('fields', reply['configuration'], reply['parameters'])
                self.assertEqual(f"{f['part_type']}{f['size']}-{f['length_mm']}-{f['bore']}-B{f['seat']}-P{f['through']}", line.code)


if __name__ == '__main__':
    unittest.main()
