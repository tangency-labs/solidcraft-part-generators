"""US p.308 wide side-slit table and independent reader contracts."""
import unittest
from test_shf import holder

class WideSideTests(unittest.TestCase):
    def test_all_single_clamp_sizes_and_materials(self):
        self.assertEqual(set(holder.SIDE_WIDE_SIZES), {'8','10','12','13','15','16','20','25','30','35','40'})
        for typ in holder.SIDE_WIDE_TYPES:
            for size, row in holder.SIDE_WIDE_SIZES.items():
                for height in row['heights'].split('|'):
                    p = holder.parse(f'{typ}{size}-{height}')
                    self.assertEqual(p.spec['source'], 'S308_WIDE')
                    self.assertEqual(p.spec, row)
        self.assertEqual(holder.SIDE_WIDE_TYPES['SHWTAN']['material'], '5052 Aluminum Alloy')

    def test_refusals(self):
        for code in ('SHWTMN30-20','SHWTMN35-20','SHWTMN40-30'):
            with self.assertRaisesRegex(ValueError, 'printed selectable height'):
                holder.parse(code)
        for code in ('SHWTMN8-25.1','SHWTMN8-80','SHWTMNH8-25','SHWTMN6-20'):
            with self.assertRaises(ValueError): holder.parse(code)

    def test_proof_metadata(self):
        from test_shf_proof import load
        proof = load()
        for size in holder.SIDE_WIDE_SIZES:
            p = proof.drawing(f'SHWTMN{size}-40')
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

    def test_double_station_checks_detect_missing_or_shifted_holes(self):
        import importlib
        from unittest.mock import patch
        from test_shf_proof import load, PACKAGE
        load()
        checker = importlib.import_module(PACKAGE + '.side_check')
        for size in ('30', '35', '40'):
            part = holder.parse(f'SHWTMN{size}-40')
            s = {k: float(v) for k,v in part.spec.items()
                 if k in ('D','T','L','L1','S','W','E','mount_d','top_extra',
                          'd1','d2','screw_d','slit','counter_depth','tap_depth')}
            def cylinder(x,y,z,r,axis):
                return dict(origin=[x,y,z], radius=r, axis=axis)
            holes = [cylinder(0,0,40,s['D']/2,[1,0,0])]
            for x in (s['T']/4,3*s['T']/4):
                for y in (-s['L1']/2,s['L1']/2):
                    holes.append(cylinder(x,y,0,s['mount_d']/2,[0,0,1]))
                for k in ('d1','d2','screw_d'):
                    holes.append(cylinder(x,s['E'],40,s[k]/2,[0,0,1]))
            measure = {'bodies':[{'closed':True,'bbox':{
                'min':[0,-s['L']/2,0], 'max':[s['T'],s['L']/2,40+s['top_extra']]}}]}
            planar = {k:s[v] for k,v in [('S','S'),('W','W'),('slit','slit'),
                ('counter_depth','counter_depth'),('tap_depth','tap_depth'),
                ('counter_depth second','counter_depth'),('tap_depth second','tap_depth')]}
            def failures():
                with patch.object(checker,'hole_cylinders',return_value=holes):
                    return [r[1] for r in checker.evaluate(part,measure,[],planar).rows if r[0] is False]
            with self.subTest(size=size):
                self.assertEqual(failures(),[])
                holes[-1]['origin'][0] += 1
                self.assertTrue(any('screw_d 1' in label for label in failures()))
                holes[-1]['origin'][0] -= 1
                planar['tap_depth second'] += 1
                self.assertIn('tap_depth second station',failures())
