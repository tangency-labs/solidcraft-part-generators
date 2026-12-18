"""MISUMI table layout options; recorded SHF cells from 2019 US page 307."""
import json
from pathlib import Path
import unittest

from runtime.table_check import compare, table_rows


class MisumiLayoutTests(unittest.TestCase):
    def spec(self, **options):
        return dict(csv='data/sizes.csv', page=307, key_template='{model}',
                    columns={'L': 'L'}, **options)

    def test_exact_key_prefix(self):
        spec = self.spec(key_strip_prefix='D', key_header='Size',
                         header_y=[99, 101], row_pattern='[DX]13')
        cells = [(10, 100, 'Size'), (50, 100, 'L'),
                 (10, 90, 'D13'), (50, 90, '42')]
        printed = table_rows(cells, spec)
        self.assertFalse(compare([dict(model='13', L='42')], printed, spec, 'shf'))
        self.assertTrue(compare([dict(model='13', L='54')], printed, spec, 'shf'))
        cells[2] = (10, 90, 'X13')
        with self.assertRaisesRegex(ValueError, 'no model'):
            table_rows(cells, spec)

    def test_sign_and_empty_dash(self):
        for rule, ours, good, bad in [
                ({'negate': True}, '0.009', '-0.009', '0.009'),
                ({'empty_dash': True}, '', '-', '4'),
                ({'empty_dash': 'Š'}, '', 'Š', '4')]:
            spec = self.spec(rules={'L': rule})
            rows = [dict(model='13', L=ours)]
            self.assertFalse(compare(rows, {'13': {'L': good}}, spec, 'shf'))
            self.assertTrue(compare(rows, {'13': {'L': bad}}, spec, 'shf'))
            self.assertTrue(compare(rows, {}, spec, 'shf'))
        self.assertTrue(compare([dict(model='13', L='0.010')],
                                {'13': {'L': '-0.009'}},
                                self.spec(rules={'L': {'negate': True}}), 'shf'))

    def test_exact_csv_sentinel(self):
        spec = self.spec(rules={'L': {'empty_dash': 'Š', 'csv_empty': 'NONE'}})
        for ours, printed in [('NONE', 'Š'), ('NONE', '4'), ('NONE', ''),
                              ('NONE', '-'), ('NONE', '–'), ('NONE', ' Š'),
                              (' NONE', 'Š'), ('none', 'Š'), ('', 'Š'),
                              ('4', '4'), ('NONE', '<missing>')]:
            with self.subTest(ours=ours, printed=printed):
                failures = compare([dict(model='13', L=ours)],
                                   {'13': {'L': printed}}, spec, 'scs')
                self.assertEqual(bool(failures), (ours, printed) != ('NONE', 'Š'))

    def test_parenthesized_alternatives(self):
        spec = self.spec(rules={'L': {'printed_alternative': '()', 'list_separator': '/'}})
        good = [('8/7', '8 (7)'), ('M4/M4', 'M4 (M4)'),
                ('4.5/3.4', '4.5 (3.4)'), ('8.0/7', '8 (7)')]
        bad = [('8/7', text) for text in
               ['8', '8 (7) (6)', '7 (8)', '8 (6)', '', '8/7', '8(7)', '8 (7 )']]
        bad += [('M4/M4', 'M4 (m4)'), ('8', '8 (7)'), ('8/7/6', '8 (7)'),
                ('', ''), ('8/', '8 (7)'), ('M 4/M4', 'M4 (M4)')]
        for expected_good, pairs in [(True, good), (False, bad)]:
            for ours, printed in pairs:
                with self.subTest(ours=ours, printed=printed):
                    self.assertEqual(not compare([dict(model='13', L=ours)],
                                                 {'13': {'L': printed}}, spec, 'scs'),
                                     expected_good)
        # Undeclared notation retains literal comparison.
        self.assertTrue(compare([dict(model='13', L='8/7')],
                                {'13': {'L': '8 (7)'}}, self.spec(), 'scs'))

    def recorded(self):
        fixtures = Path(__file__).parent/'fixtures'
        return (json.loads((fixtures/'shf_table_cells.json').read_text()),
                json.loads((fixtures/'shf_table_rules.json').read_text()))

    def test_real_shf_merged_cell_and_positional_depth_headers(self):
        cells, rules = self.recorded()
        spec = self.spec(key_header='D', row_pattern=r'\d+',
                         region=[650, 260, 923, 520], header_y=[498, 500],
                         body_y=[270, 475], shared_distance=100,
                         anchors=['H', 'Height Selectable Type', 'H1', 'T', 'S', 'W',
                                  'L1', 'd', 'E', 'd2', 'd1', 'C', 'Q'],
                         header_bands={'H': [510, 511],
                                       'Height Selectable Type': [487, 489]},
                         header_x={'counter_depth': [888.8, 889.6],
                                   'dowel_depth': [916.1, 917.0]},
                         merged_columns=['L', 'counter_depth', 'dowel_depth'])
        spec['columns'].update(counter_depth='˜', dowel_depth='˜')
        printed = table_rows(cells, spec, rules)
        self.assertEqual(printed['13']['L'], '42')
        rows = [dict(model='13', L='42', counter_depth='4.5', dowel_depth='5')]
        self.assertFalse(compare(rows, printed, spec, 'shf'))
        for column, wrong in [('L', '54'), ('counter_depth', '5'), ('dowel_depth', '4.5')]:
            self.assertTrue(compare([{**rows[0], column: wrong}], printed, spec, 'shf'))
        with self.assertRaisesRegex(ValueError, 'enclosing'):
            table_rows(cells, spec)

    def test_key_band_excludes_neighboring_height(self):
        spec = self.spec(key_header='D', key_x=[9, 12],
                         header_y=[99, 101], row_pattern=r'\d+')
        cells = [(10, 100, 'D'), (50, 100, 'L'), (10, 90, '13'),
                 (20, 90, '13'), (50, 90, '42')]
        printed = table_rows(cells, spec)
        self.assertFalse(compare([dict(model='13', L='42')], printed, spec, 'shf'))
        self.assertTrue(compare([dict(model='13', L='54')], printed, spec, 'shf'))
