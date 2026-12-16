"""US p.446 MPGZ fits and ordering, independent of native design tables."""
import unittest
from runtime import registry


class CopperShoulder(unittest.TestCase):
    def test_printed_inventory_and_measurements(self):
        gen = registry.find('MPGZ6-10')
        rows = gen.module('bronze').COPPER_SIZES
        self.assertEqual({int(k[1]) for k in rows},
                         {6, 8, 10, 12, 13, 15, 16, 18, 20, 25, 30, 35, 40, 50})
        for (_, size), row in rows.items():
            for length in row['lengths_mm'].split('|'):
                code = 'MPGZ' + size + '-' + length
                with self.subTest(code=code):
                    part = gen.parse(code)
                    self.assertEqual(part.spec['source'], 'S446')
                    result = gen.module('bronze_check').evaluate(code, {}, []).rows
                    self.assertTrue(any(r[0] is False for r in result))
                    self.assertEqual({r[1] for r in result if r[0] == 'GAP'},
                                     {'bore inlet radius', 'bore outlet radius', 'shoulder root radius',
                                      'detail A radius', 'inlet guide angle',
                                      'inlet guide axial length', 'detail A angle', 'detail A extent'})
                    self.assertTrue(all(r[5] == 'S446 2019 US p.446' for r in result))

    def test_page_446_outlet_and_detail_a_are_separate_gaps(self):
        details = registry.find('MPGZ6-10').module('end_details').details
        for kind in ('MPGZ', 'MPKZ'):
            rows = {r['dimension']: r for r in details(kind)}
            for label in ('bore outlet radius', 'detail A radius'):
                with self.subTest(kind=kind, label=label):
                    self.assertEqual(float(rows[label]['lower']), 1)
                    self.assertEqual(float(rows[label]['upper']), 2)
                    self.assertEqual(rows[label]['source'], 'S446')
                    self.assertEqual(rows[label]['page'], '446')
            self.assertEqual(rows['bore outlet radius']['view'], 'section view')
            self.assertEqual(rows['detail A radius']['view'], 'detail A')

    def test_invalid_sizes_lengths_and_alterations(self):
        gen = registry.find('MPGZ6-10')
        for code in ('MPGZ7-10', 'MPGZ6-15', 'MPGZ50-25', 'MPGZ16-20-T'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p.446'):
                gen.parse(code)

    def test_midband_geometry_and_wrong_shoulder(self):
        gen = registry.find('MPGZ6-10')
        evaluate = gen.module('bronze_check').evaluate
        for (_, size), row in gen.module('bronze').COPPER_SIZES.items():
            def mid(field, prefix):
                return float(row[field]) + (float(row[prefix+'_lower_mm']) +
                                           float(row[prefix+'_upper_mm']))/2
            radii = [mid('bore_mm', 'bore')/2, mid('outer_mm', 'outer')/2,
                     float(row['flange_d_mm'])/2]
            faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0],
                                   'radius': radius}} for radius in radii]
            for length in row['lengths_mm'].split('|'):
                code = 'MPGZ' + size + '-' + length
                measurement = {'bodies': [{'closed': True, 'bbox': {
                    'min': [0, -radii[-1], -radii[-1]],
                    'max': [float(length)-.2, radii[-1], radii[-1]]}}]}
                thickness = mid('flange_t_mm', 'flange_t')
                with self.subTest(code=code):
                    self.assertFalse(any(r[0] is False for r in
                                         evaluate(code, measurement, faces, thickness).rows))
                    failed = {r[1] for r in evaluate(code, measurement, faces,
                                                    thickness+.1).rows if r[0] is False}
                    self.assertIn('t flange thickness', failed)
