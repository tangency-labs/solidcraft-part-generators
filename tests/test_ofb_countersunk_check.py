"""Independent MPSZ dimension coverage before enabling native insertion."""
import unittest
from runtime import registry


class CountersunkChecks(unittest.TestCase):
    def setUp(self):
        self.inventory = registry.find('MPKZ6-10').module('countersunk')

    def measured(self, code):
        row = self.inventory.catalogue(code)
        result = {}
        for field, nominal, prefix in [('bore_mm', 'size', 'bore'),
                                        ('outer_mm', 'outer_mm', 'outer'),
                                        ('length_mm', 'length_mm', 'length'),
                                        ('flange_t_mm', 'flange_t_mm', 'flange_t')]:
            result[field] = float(row[nominal]) + (float(row[prefix+'_lower_mm']) +
                                                   float(row[prefix+'_upper_mm']))/2
        result['flange_d_mm'] = float(row['flange_d_mm'])
        radius = float(row['pcd_mm'])/2
        positions = [(0, radius), (0, -radius)]
        if row['hole_count'] == '4':
            positions += [(radius, 0), (-radius, 0)]
        result['holes'] = [dict(y_mm=y, z_mm=z, conical=True,
                               **{f: float(row[f]) for f in ('d1_mm', 'd2_mm', 'h_mm')})
                           for y, z in positions]
        return result

    def test_every_size_and_length(self):
        for code in self.inventory.samples():
            with self.subTest(code=code):
                measured = self.measured(code)
                measured['holes'].reverse()
                rows = self.inventory.evaluate(code, measured).rows
                self.assertTrue(rows)
                self.assertTrue(all(r[0] is True for r in rows), rows)

    def test_each_missing_dimension_fails(self):
        code = 'MPSZ50-30'
        measured = self.measured(code)
        for field in measured:
            with self.subTest(field=field):
                broken = dict(measured)
                del broken[field]
                rows = self.inventory.evaluate(code, broken).rows
                self.assertTrue(any(r[0] is False for r in rows))
                self.assertFalse(any(r[0] == 'GAP' for r in rows))
        for field in measured['holes'][0]:
            with self.subTest(hole_field=field):
                broken = self.measured(code)
                del broken['holes'][0][field]
                self.assertTrue(any(r[0] is False for r in self.inventory.evaluate(code, broken).rows))

    def test_counterbore_wrong_depth_and_duplicate_locations_fail(self):
        for field, value in [('conical', False), ('h_mm', 1), ('d1_mm', 3.5), ('d2_mm', 8.5),
                             ('y_mm', 1), ('z_mm', 1)]:
            with self.subTest(field=field):
                measured = self.measured('MPSZ6-10')
                measured['holes'][0][field] = value
                self.assertTrue(any(r[0] is False for r in self.inventory.evaluate('MPSZ6-10', measured).rows))
        measured = self.measured('MPSZ6-10')
        measured['holes'][1] = dict(measured['holes'][0])
        self.assertTrue(any(r[0] is False for r in self.inventory.evaluate('MPSZ6-10', measured).rows))

    def test_fit_intervals_and_citations(self):
        for code in self.inventory.samples():
            for field in ('bore_mm', 'outer_mm', 'length_mm', 'flange_t_mm', 'flange_d_mm'):
                with self.subTest(code=code, field=field):
                    measured = self.measured(code)
                    measured[field] += 1
                    rows = self.inventory.evaluate(code, measured).rows
                    self.assertTrue(any(r[0] is False for r in rows))
                    self.assertTrue(all(r[5] == 'S446 2019 US p.446' for r in rows))
