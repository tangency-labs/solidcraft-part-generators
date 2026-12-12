"""Exact-code evidence must never silently become a dimensional source."""
import unittest
from vendors.misumi.scs.collar.src.migration import MIGRATION, refusal


class CollarMigration(unittest.TestCase):
    def test_all_supplied_codes_are_refused(self):
        self.assertEqual(len(MIGRATION), 30)
        for code, row in MIGRATION.items():
            with self.subTest(code=code):
                message = refusal(code)
                self.assertIn('not sold on MISUMI US (2019 US catalogue)', message)
                if row['standard_code']:
                    self.assertIn('US standard code: ' + row['standard_code'], message)
                    self.assertTrue(row['product_url'].endswith('HissuCode=' + row['standard_code']))
                else:
                    self.assertNotIn('US standard code:', message)

    def test_unknown_economy_codes_do_not_acquire_equivalents(self):
        self.assertEqual(refusal('E-SCD999'), 'not sold on MISUMI US (2019 US catalogue)')
        self.assertEqual(refusal(' c-scsaw6-8 '), refusal('C-SCSAW6-8'))
        self.assertIsNone(refusal('SCSAW6-8'))
        self.assertIsNone(refusal('SCSPD6'))
