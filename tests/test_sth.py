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
                if typ.endswith('L') and float(row['long_length']) == 0:
                    with self.assertRaisesRegex(ValueError, 'starred sizes'):
                        s.parse(typ+size)
                else:
                    self.assertEqual(s.parse(typ+size).spec, row)

    def test_missing_geometry_fails_and_gaps_remain_gaps(self):
        rows = c.evaluate(s.parse('STHRB12'), {}, []).rows
        self.assertTrue(any(row[0] is False for row in rows))
        self.assertEqual(sum(row[0] == 'GAP' for row in rows), 6)

    def test_round_flange_holes_fit_all_sizes(self):
        # No fillets are used. Hole edges must fit inside the round flange.
        for row in s.SIZES.values():
            self.assertLess(float(row['pitch'])+float(row['hole_d']),float(row['flange_d']))
            self.assertEqual((float(row['sleeve_d'])-float(row['key'].rstrip('M')))/2,float(row['wall']))
