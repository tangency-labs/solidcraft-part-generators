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
        self.assertEqual(alternatives, {('8', '8'), ('8', '10'), ('20', '15'), ('25', '15')})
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


class SplitStandardCatalog(unittest.TestCase):
    def test_size_and_availability_matrix(self):
        from vendors.misumi.scs.collar.src.catalog import _rows, split_samples, split_selection
        rows = _rows('split-standard')
        self.assertEqual(len(rows), 44)
        self.assertEqual(len({(r['D'], r['B']) for r in rows}), 44)
        codes = split_samples()
        self.assertEqual(len(codes), len(set(codes)))
        for code in codes:
            selected = split_selection(code)
            self.assertEqual(selected['source'], 'US334')
            self.assertEqual(selected['page'], '2019 US p.334')
        for row in rows:
            for part_type in ('SCSP', 'PSCSP', 'SSCSP', 'SCNPA', 'SCNPAW'):
                if part_type not in row['types'].split('|'):
                    with self.subTest(part_type=part_type, bore=row['D'], width=row['B']):
                        with self.assertRaisesRegex(ValueError, 'availability columns'):
                            split_selection(part_type + row['D'] + '-' + row['B'])

    def test_printed_exceptions(self):
        from vendors.misumi.scs.collar.src.catalog import split_selection
        self.assertEqual(split_selection('SCNPA5-8')['finish'], 'NONE')
        with self.assertRaisesRegex(ValueError, 'unavailable'):
            split_selection('SCNPAW5-8')
        self.assertEqual(split_selection('SCSP100-36')['M'], 'M16')
        with self.assertRaisesRegex(ValueError, 'unavailable'):
            split_selection('SSCSP100-36')
        self.assertEqual(split_selection('scnpaw20-10')['material'], '2000 series aluminum alloy')

    def test_ordering_rules_and_economy_refusals(self):
        from vendors.misumi.scs.collar.src.catalog import split_selection
        for code, rule in [('SCSP7-8', 'D must'), ('SCSP10-9', 'B must'),
                           ('SCSP10-10-N', 'no added options'), ('SCSP010-10', 'integer'),
                           ('SCSP10-10.0', 'integer'), ('C-SCNPAW6-8', 'not sold on MISUMI US')]:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, rule):
                split_selection(code)

    def test_counterbores_fit_printed_widths(self):
        from vendors.misumi.scs.collar.src.catalog import _rows
        for row in _rows('split-standard'):
            with self.subTest(bore=row['D'], width=row['B']):
                self.assertLess(2 * float(row['R']), float(row['B']))
                self.assertGreater(float(row['D1']), float(row['D']))


class CounterboredCatalog(unittest.TestCase):
    def test_all_availability_cells(self):
        from vendors.misumi.scs.collar.src.catalog import (
            _rows, counterbored_samples, counterbored_selection)
        rows = _rows('counterbored')
        self.assertEqual(len(rows), 27)
        self.assertEqual(len({(r['D'], r['B']) for r in rows}), 27)
        codes = counterbored_samples()
        self.assertEqual(len(codes), len(set(codes)))
        for code in codes:
            self.assertEqual(counterbored_selection(code)['source'], 'US337')
        for row in rows:
            for typ in ('SCSG', 'PSCSG', 'SSCSG', 'SCSGT', 'PSCSGT', 'SSCSGT'):
                if typ in row['types'].split('|'):
                    continue
                rule = 'CONFLICT' if typ in row['uncertain_types'].split('|') else 'unavailable'
                with self.subTest(size=(row['D'], row['B']), typ=typ):
                    with self.assertRaisesRegex(ValueError, rule):
                        counterbored_selection(typ + row['D'] + '-' + row['B'])

    def test_merged_cells_and_distinct_hole_dimensions(self):
        from vendors.misumi.scs.collar.src.catalog import counterbored_selection as select
        self.assertEqual(select('SCSG20-12')['D1'], '42')
        self.assertEqual(select('SCSG13-15')['d1'], '5.5')
        self.assertEqual(select('SCSG13-15')['d'], '6.6')
        self.assertEqual(select('SCSG50-22')['t'], '10.8')
        self.assertEqual(select('PSCSGT8-8')['starred'], 'false')
        with self.assertRaisesRegex(ValueError, 'unavailable'):
            select('SCSGT8-8')
        with self.assertRaisesRegex(ValueError, 'CONFLICT'):
            select('SSCSG12-15')

    def test_source_and_counterbore_envelope(self):
        from vendors.misumi.scs.collar.src.catalog import _rows
        for row in _rows('counterbored'):
            with self.subTest(size=(row['D'], row['B'])):
                self.assertEqual(row['source'], 'US337')
                self.assertEqual(row['page'], '2019 US p.337')
                self.assertLess(float(row['d1']), float(row['d2']))
                self.assertLess(float(row['t']), float(row['B']))
                self.assertGreater(float(row['D1']), float(row['D']))
                self.assertLessEqual(2*float(row['R']), float(row['B']))

    def test_ordering_rules(self):
        from vendors.misumi.scs.collar.src.catalog import counterbored_selection as select
        for code, rule in [('SCSG7-8', 'D must'), ('SCSG6-12', 'B must'),
                           ('SCSG06-8', 'integer'), ('SCSG6-8-Z', 'no added options'),
                           ('C-SCSGAW6-8', 'not sold on MISUMI US')]:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, rule):
                select(code)


class ThroughHoleCatalog(unittest.TestCase):
    def test_availability_and_conflicting_d18(self):
        from vendors.misumi.scs.collar.src.catalog import _rows, through_selection, through_samples
        rows = _rows('through-holes')
        self.assertEqual(len(rows), 52)
        self.assertEqual(len({(r['D'], r['B']) for r in rows}), 52)
        codes = through_samples()
        self.assertEqual(len(codes), len(set(codes)))
        for row in rows:
            for typ in ('SCSM', 'PSCSM', 'SSCSM', 'SCSW', 'PSCSW', 'SSCSW'):
                code = typ + row['D'] + '-' + row['B']
                with self.subTest(code=code):
                    if row['D'] == '18':
                        with self.assertRaisesRegex(ValueError, 'CONFLICT'):
                            through_selection(code)
                    elif typ in row['types'].split('|'):
                        self.assertIn(code, codes)
                        self.assertEqual(through_selection(code)['source'], 'US338')
                    else:
                        with self.assertRaisesRegex(ValueError, 'unavailable'):
                            through_selection(code)

    def test_printed_exceptions_and_grammar(self):
        from vendors.misumi.scs.collar.src.catalog import through_selection as select
        self.assertEqual(select('SCSM16-10')['M'], 'M5')
        self.assertEqual(select('SCSW16-10')['M1'], 'M4')
        self.assertEqual(select('SCSM8-12')['P'], '18')
        self.assertEqual(select('SCSM30-15')['D1'], '55')
        for code, message in [('SSCSM30-25', 'unavailable'), ('SCSW35-15', 'starred'),
                              ('SCSM7-8', 'D must'), ('SCSM6-12', 'B must'),
                              ('SCSM06-8', 'integer'), ('SCSM6-8-Z', 'no added options'),
                              ('C-SCSMAW6-8', 'not sold on MISUMI US')]:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, message):
                select(code)


class UrethaneCatalog(unittest.TestCase):
    def test_every_ordering_cell_and_conflict(self):
        from vendors.misumi.scs.collar.src.catalog import _rows, urethane_selection, urethane_samples
        codes = urethane_samples()
        self.assertEqual(len(codes), len(set(codes)))
        self.assertEqual(len(codes), 119)
        for family, count in [('standard', 16), ('compact', 9)]:
            rows = _rows('urethane-' + family)
            self.assertEqual(len(rows), count)
            for row in rows:
                for material in _rows('urethane-types'):
                    if material['family'] != family:
                        continue
                    typ = material['type']
                    code = typ + row['D'] + ('-' + row['B'] if family == 'compact' else '')
                    with self.subTest(code=code):
                        if family == 'standard' and row['D'] == '12':
                            self.assertNotIn(code, codes)
                            with self.assertRaisesRegex(ValueError, 'CONFLICT'):
                                urethane_selection(code)
                        elif typ in row['types'].split('|'):
                            self.assertIn(code, codes)
                            self.assertEqual(urethane_selection(code)['source'], 'US343')
                        else:
                            self.assertNotIn(code, codes)
                            with self.assertRaisesRegex(ValueError, 'unavailable'):
                                urethane_selection(code)

    def test_width_grammar_and_printed_exceptions(self):
        from vendors.misumi.scs.collar.src.catalog import urethane_selection as select
        self.assertEqual(select('SCSPD8')['B'], '18')
        self.assertEqual(select('scspdj10-10')['B1'], '8')
        self.assertEqual(select('SCD35')['Z'], '17.5:21')
        self.assertEqual(select('SSCDJ50-21')['M'], 'M8')
        for code, rule in [('SCD8-18', 'omit'), ('SCDJ8', 'required'),
                           ('SCDJ8-18', 'B must be 10'), ('SCD7', 'D must'),
                           ('SCD08', 'integer'), ('SCD8-N', 'no added options'),
                           ('SSCD50', 'unavailable'), ('SCSPD3', 'starred'),
                           ('SCSPDJ40-15', 'starred'), ('E-SCD8', 'not sold on MISUMI US')]:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, rule):
                select(code)

    def test_dimensions_and_relationships(self):
        from vendors.misumi.scs.collar.src.catalog import _rows
        for family in ('standard', 'compact'):
            for row in _rows('urethane-' + family):
                with self.subTest(family=family, bore=row['D']):
                    self.assertEqual(float(row['B1']) + float(row['t']), float(row['B']))
                    self.assertLess(2 * float(row['R']), float(row['B1']))
                    self.assertGreater(float(row['D1']), float(row['D']))
                    z = list(map(float, row['Z'].split(':')))
                    self.assertEqual(z, sorted(z))
                    self.assertEqual(row['page'], '2019 US p.343')


class ShoulderCatalog(unittest.TestCase):
    def test_availability_and_widths(self):
        from vendors.misumi.scs.collar.src.catalog import _rows, shoulder_samples, shoulder_selection
        rows = _rows('shoulder')
        self.assertEqual(len(rows), 50)
        self.assertEqual(len({(r['D'], r['Ds']) for r in rows}), 50)
        samples = shoulder_samples()
        self.assertEqual(len(samples), len(set(samples)))
        for r in rows:
            self.assertEqual(r['source'], 'US347')
            self.assertEqual(r['page'], '2019 US p.347')
            self.assertLess(float(r['D']), float(r['Ds']))
            self.assertLess(float(r['Ds']), float(r['D1']))
            self.assertLess(float(r['b']), float(r['B']))
            self.assertLess(float(r['B']), float(r['B1']))
            for typ in ('SCSBN', 'PSCSBN', 'SSCSBN', 'SCSLS', 'PSCSLS', 'SSCSLS'):
                code = typ + r['D'] + '-' + r['Ds']
                with self.subTest(code=code):
                    if typ in r['types'].split('|'):
                        selected = shoulder_selection(code)
                        self.assertIn(code, samples)
                        self.assertEqual(selected['width'], r['B1'] if typ.endswith('LS') else r['B'])
                    else:
                        with self.assertRaisesRegex(ValueError, 'availability columns'):
                            shoulder_selection(code)

    def test_aluminum_conflict_preserved(self):
        from vendors.misumi.scs.collar.src.catalog import _rows, shoulder_selection
        for r in _rows('shoulder'):
            for typ in ('SCSNAW', 'SCSNAB', 'SCSLAW', 'SCSLAB'):
                with self.assertRaisesRegex(ValueError, 'CONFLICT'):
                    shoulder_selection(typ + r['D'] + '-' + r['Ds'])
        starred = {(r['D'], r['Ds']) for r in _rows('shoulder') if r['starred'] == 'true'}
        self.assertEqual(len(starred), 19)
        self.assertIn(('6', '9'), starred)

    def test_ordering_refusals(self):
        from vendors.misumi.scs.collar.src.catalog import shoulder_selection
        for code, message in [('SCSBN10-15', 'Ds must'), ('SCSBN11-14', 'D must'),
                              ('SCSBN10', 'shoulder rule'), ('SCSBN10-14-X', 'shoulder rule'),
                              ('SCSBN10-14.0', 'shoulder rule'),
                              ('C-SCSBNAW10-14', 'not sold on MISUMI US')]:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, message):
                shoulder_selection(code)
        self.assertEqual(shoulder_selection('SCSBN10-14')['M'], 'M4')
        self.assertEqual(shoulder_selection('SCSLS50-57')['width'], '26')
