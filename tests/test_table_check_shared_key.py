"""Shared numeric keys require separate positioned runs in one ruled cell."""
import unittest

from runtime.table_check import compare, table_rows


class SharedKeyTests(unittest.TestCase):
    def layout(self, runs):
        spec = dict(csv='data/test.csv', page=1, key_template='{model}',
                    row_pattern='A', columns={'D': 'D'}, header_y=[99, 101],
                    merged_columns=['D'], rules={'D': {'shared_key': 'space'}})
        cells = [(10, 100, 'Model No.'), (60, 100, 'D'), (10, 80, 'A')]
        cells += [(x, 80, text) for x, text in runs]
        # The adjacent ruled cell is deliberately not part of the key list.
        cells += [(60, 60, '22')]
        return spec, cells, [(40, 100, y) for y in (55, 70, 90)]

    def findings(self, runs, value):
        spec, cells, rules = self.layout(runs)
        printed = table_rows(cells, spec, rules)
        return compare([dict(model='A', D=value)], printed, spec, 'test')

    def test_each_printed_key_matches(self):
        for value in ('18', '20'):
            self.assertFalse(self.findings([(50, '18'), (65, '20')], value))

    def test_single_joined_run_does_not_match(self):
        for text in ('1820', '18 20'):
            for value in ('18', '20'):
                self.assertTrue(self.findings([(50, text)], value))

    def test_unprinted_and_neighboring_keys_fail(self):
        for value in ('19', '22', '1820'):
            self.assertTrue(self.findings([(50, '18'), (65, '20')], value))

    def test_duplicate_or_nonnumeric_keys_fail(self):
        for runs in ([(50, '18'), (65, '18')], [(50, '18'), (65, 'x')]):
            self.assertTrue(self.findings(runs, '18'))

    def test_overprinted_origins_fail(self):
        spec, cells, rules = self.layout([(50, '18'), (50, '20')])
        with self.assertRaisesRegex(ValueError, 'ambiguous shared key origins'):
            table_rows(cells, spec, rules)

    def test_opt_in_and_enclosing_rules_required(self):
        spec, cells, rules = self.layout([(50, '18'), (65, '20')])
        with self.assertRaises(ValueError):
            table_rows(cells, spec)
        spec['rules'] = {}
        self.assertEqual(table_rows(cells, spec, rules)['A']['D'], '1820')
        spec['rules'] = {'D': {'shared_key': 'comma'}}
        with self.assertRaises(ValueError):
            table_rows(cells, spec, rules)
