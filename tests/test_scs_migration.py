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


class SlitStandardTranscription(unittest.TestCase):
    def test_printed_rows_and_alternatives_remain_distinct(self):
        import csv
        from vendors.misumi.scs.collar.src.migration import DATA
        with (DATA / 'slit-standard.csv').open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 45)
        self.assertEqual(len({(r['D'], r['B']) for r in rows}), 45)
        alternatives = {(r['D'], r['B']) for r in rows
                        if any('/' in r[k] for k in ('D1', 'M', 'd', 'R', 'X', 'Y'))}
        self.assertEqual(alternatives, {('8', '10'), ('20', '15'), ('25', '15')})
        for r in rows:
            with self.subTest(size=(r['D'], r['B'])):
                self.assertEqual(r['source'], 'US332')
                self.assertEqual(r['page'], '2019 US p.332')
                self.assertGreater(float(r['D1'].split('/')[0]), float(r['D']))
                self.assertLessEqual(2 * float(r['R'].split('/')[0]), float(r['B']))
                if r['Z'] != 'NONE':
                    values = list(map(float, r['Z'].split(':')))
                    self.assertEqual(values, sorted(values))
                types = r['types'].split('|') if r['types'] else []
                self.assertEqual(len(types), len(set(types)))
                if int(r['D']) >= 60:
                    self.assertEqual(types, [])
                if r['D'] == '3':
                    self.assertNotIn('SCSAB', types)
                if (r['D'], r['B']) == ('20', '20'):
                    self.assertEqual(types, ['SCS'])
