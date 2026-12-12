"""US shaft-support availability and truthful missing-measurement checks."""
import importlib
import unittest

BASE = 'vendors.misumi.sth.flanged-shaft-support.src.'
s = importlib.import_module(BASE+'support')
c = importlib.import_module(BASE+'check')

class STH(unittest.TestCase):
    def test_economy_refusals_name_standard_equivalent(self):
        for code, standard in s.REFUSED.items():
            with self.assertRaisesRegex(ValueError, 'US standard code: '+standard):
                s.parse(code)
        with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
            s.parse('C-STHRB12')

    def test_long_sleeves_only_starred_sizes(self):
        for typ in s.TYPES:
            for size, row in s.SIZES.items():
                if typ in ('ATHR', 'BTHR') and size in ('8M', '10M'):
                    with self.assertRaisesRegex(ValueError, 'aluminium not available'):
                        s.parse(typ+size)
                elif typ.endswith('L') and float(row['long_length']) == 0:
                    with self.assertRaisesRegex(ValueError, 'starred sizes'):
                        s.parse(typ+size)
                else:
                    self.assertEqual(s.parse(typ+size).spec, row)

    def test_missing_geometry_fails_and_gaps_remain_gaps(self):
        rows = c.evaluate(s.parse('STHRB12'), {}, []).rows
        self.assertTrue(any(row[0] is False for row in rows))
        self.assertEqual(sum(row[0] == 'GAP' for row in rows), 4)

    def test_round_flange_holes_fit_all_sizes(self):
        # No fillets are used. Hole edges must fit inside the round flange.
        for row in s.SIZES.values():
            self.assertLess(float(row['pitch'])+float(row['hole_d']),float(row['flange_d']))
            self.assertEqual((float(row['sleeve_d'])-float(row['key'].rstrip('M')))/2,float(row['wall']))

    def test_outer_cylinders_are_not_extra_bores(self):
        faces = [dict(cylinder=dict(radius=r, axis=[1,0,0], origin=[0,0,0]))
                 for r in (6, 8, 18)]
        faces += [dict(cylinder=dict(radius=2.25, axis=[1,0,0], origin=[0,y,z]))
                  for y,z in ((13,0),(-13,0),(0,13),(0,-13))]
        measurement = dict(bodies=[dict(closed=True, bbox=dict(min=[0,-18,-18], max=[24,18,18]))])
        rows = c.evaluate(s.parse('STHRB12'), measurement, faces).rows
        self.assertFalse([row for row in rows if row[0] is False])
        # A missing sleeve must not be accepted as a measured wall thickness.
        rows = c.evaluate(s.parse('STHRB12'), measurement, faces[1:]).rows
        self.assertTrue(any(row[0] is False for row in rows))
