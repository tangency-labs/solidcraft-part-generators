"""US p.308 wide side-slit table and independent reader contracts."""
import unittest
from test_shf import holder

class WideSideTests(unittest.TestCase):
    def test_all_single_clamp_sizes_and_materials(self):
        self.assertEqual(set(holder.SIDE_WIDE_SIZES), {'8','10','12','13','15','16','20','25'})
        for typ in holder.SIDE_WIDE_TYPES:
            for size, row in holder.SIDE_WIDE_SIZES.items():
                for height in row['heights'].split('|'):
                    p = holder.parse(f'{typ}{size}-{height}')
                    self.assertEqual(p.spec['source'], 'S308_WIDE')
                    self.assertEqual(p.spec, row)
        self.assertEqual(holder.SIDE_WIDE_TYPES['SHWTAN']['material'], '5052 Aluminum Alloy')

    def test_refusals(self):
        for code in ('SHWTMN30-40','SHWTMN35-40','SHWTMN40-40'):
            with self.assertRaisesRegex(ValueError, 'two-clamp wide geometry'):
                holder.parse(code)
        for code in ('SHWTMN8-25.1','SHWTMN8-80','SHWTMNH8-25','SHWTMN6-20'):
            with self.assertRaises(ValueError): holder.parse(code)

    def test_proof_metadata(self):
        from test_shf_proof import load
        proof = load()
        for size in holder.SIDE_WIDE_SIZES:
            p = proof.drawing(f'SHWTMN{size}-30')
            self.assertEqual(p['clip'], [306,420,357,466])
            self.assertEqual((p['plane'],p['at']), ('x',0))

    def test_spec_rows_cite_each_table_and_keep_declared_gaps(self):
        import importlib
        from test_shf_proof import load, PACKAGE
        load()
        checker = importlib.import_module(PACKAGE + '.side_check')
        for code, source in (('SHWTM8-25', 'S308_SIDE'),
                             ('SHWTMN8-25', 'S308_WIDE')):
            with self.subTest(code=code):
                rows = checker.evaluate(holder.parse(code), {'bodies': []}, []).rows
                self.assertTrue(all(source in row[5] for row in rows))
                gaps = [row for row in rows if row[0] == 'GAP']
                self.assertEqual(len(gaps), 6)
                self.assertTrue(all('DECLARED GAP' in row[6] for row in gaps))
                self.assertIs(rows[0][0], False)
