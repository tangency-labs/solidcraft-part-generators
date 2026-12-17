"""Synthetic opt-in cell layouts; no catalog content."""
import unittest
from runtime.table_check import compare, table_rows


class CellOptionsTests(unittest.TestCase):
    def spec(self, rules):
        return dict(csv='data/test.csv', page=1, columns={'value': 'Value'},
                    key_template='{model}', row_pattern='A', header_y=[99, 101],
                    rules={'value': rules})

    def check(self, spec, ours, actual):
        return compare([dict(model='A', value=ours)], {'A': {'value': actual}}, spec, 'test')

    def test_list_elements_and_cardinality(self):
        spec = self.spec({'list_index': 1, 'list_count': 2})
        self.assertFalse(self.check(spec, '1000|4000', '4000'))
        for ours, printed in [('1000|4000', '3000'), ('1000', '1000'),
                              ('1000|4000|5000', '4000'), ('4000|4000', '4000'),
                              ('1000|', '1000'), ('', '1000')]:
            self.assertTrue(self.check(spec, ours, printed))
        spec['rules']['value']['list_index'] = 0
        self.assertFalse(self.check(spec, '1000|4000', '1000'))
        self.assertTrue(self.check(spec, '4000|1000', '1000'))

    def test_list_in_separate_printed_columns(self):
        spec = self.spec({})
        spec['columns'] = {'first': 'Short', 'second': 'Long'}
        spec['value_templates'] = {'first': '{lengths}', 'second': '{lengths}'}
        spec['rules'] = {'first': {'list_index': 0, 'list_count': 2},
                         'second': {'list_index': 1, 'list_count': 2}}
        cells = [(10, 100, 'Model No.'), (50, 100, 'Short'), (90, 100, 'Long'),
                 (10, 80, 'A'), (50, 80, '1000'), (90, 80, '4000')]
        printed = table_rows(cells, spec)
        for lengths, fails in [('1000|4000', False), ('1000|3000', True),
                               ('1000|4000|5000', True), ('1000', True)]:
            self.assertEqual(bool(compare([dict(model='A', lengths=lengths)],
                                          printed, spec, 'test')), fails)

    def test_multiline_uses_entire_ruled_cell(self):
        spec = self.spec({'multiline': True})
        cells = [(10, 100, 'Model No.'), (50, 100, 'Value'), (10, 80, 'A'),
                 (50, 85, 'First'), (70, 85, 'line'), (50, 75, 'second'),
                 (50, 65, 'outside')]
        printed = table_rows(cells, spec, [(30, 100, 70), (30, 100, 90)])
        self.assertEqual(printed['A']['value'], 'Firstline second')
        self.assertFalse(compare([dict(model='A', value='Firstline second')], printed, spec, 'test'))
        self.assertTrue(compare([dict(model='A', value='Firstline wrong')], printed, spec, 'test'))
        with self.assertRaises(ValueError):
            table_rows(cells, spec)
        spec['rules'] = {}
        with self.assertRaises(ValueError):
            table_rows(cells, spec)

    def test_exact_numeric_affixes(self):
        for rule, good, bad in [({'literal_suffix': 'mm'}, '15mm', ['15cm', '15', '15mm extra', 'x15mm']),
                                ({'literal_prefix': 'Depth '}, 'Depth 15', ['Width 15', 'Depth15', '15', 'Depth 16'])]:
            spec = self.spec(rule)
            self.assertFalse(self.check(spec, '15', good))
            self.assertTrue(self.check(spec, '16', good))
            for value in bad:
                self.assertTrue(self.check(spec, '15', value))
            self.assertTrue(self.check(self.spec({}), '15', good))

    def overhanging_header(self):
        spec = self.spec({})
        spec['merged_columns'] = ['value']
        spec['shared_distance'] = 30
        cells = [(10, 100, 'Model No.'), (49, 100, 'Value'),
                 (10, 80, 'A'), (55, 75, '0.012')]
        # The value column starts at 50. Neighbor rules slightly overshoot it.
        rules = [(50, 90, 70), (50, 90, 90),
                 (0, 50.25, 78), (0, 50.25, 82)]
        return spec, cells, rules

    def test_overhanging_header_ignores_short_neighbor_rules(self):
        spec, cells, rules = self.overhanging_header()
        for multiline in (False, True):
            with self.subTest(multiline=multiline):
                spec['rules'] = {'value': {'multiline': True}} if multiline else {}
                printed = table_rows(cells, spec, rules)
                self.assertEqual(printed['A']['value'], '0.012')
                self.assertFalse(compare([dict(model='A', value='0.012')],
                                         printed, spec, 'test'))
                self.assertTrue(compare([dict(model='A', value='0.013')],
                                        printed, spec, 'test'))

    def test_overhanging_header_still_refuses_genuinely_empty_cell(self):
        spec, cells, rules = self.overhanging_header()
        # Row B has its own drawn value cell (60..70) with no text in it.
        cells = cells + [(10, 65, 'B')]
        rules = rules + [(50, 90, 60), (0, 50.25, 62)]
        spec['row_pattern'] = '[AB]'
        for multiline in (False, True):
            with self.subTest(multiline=multiline):
                spec['rules'] = {'value': {'multiline': True}} if multiline else {}
                with self.assertRaisesRegex(ValueError, 'empty ruled cell'):
                    table_rows(cells, spec, rules)

    def test_rule_inside_value_column_still_refuses_crossing(self):
        spec, cells, rules = self.overhanging_header()
        for multiline in (False, True):
            with self.subTest(multiline=multiline):
                spec['rules'] = {'value': {'multiline': True}} if multiline else {}
                with self.assertRaisesRegex(ValueError, 'empty ruled cell'):
                    table_rows(cells, spec, rules + [(50, 90, 78)])

    def test_wrapped_neighbor_origins_do_not_move_material_sample(self):
        spec = self.spec({'multiline': True})
        spec['shared_distance'] = 30
        cells = [(10, 100, 'Model No.'), (50, 100, 'Value'),
                 (100, 100, 'Neighbor'), (10, 80, 'A'),
                 (48, 72, 'Material'), (65, 96, 'Wrapped'),
                 (66, 95, 'neighbor'), (67, 94, 'text')]
        spec['anchors'] = ['Neighbor']
        rules = [(40, 90, 60), (40, 90, 90), (60, 90, 78),
                 (60, 90, 82)]
        walls = [(40, 60, 110), (60, 60, 110), (90, 60, 110)]
        self.assertEqual(table_rows(cells, spec, rules, walls)['A']['value'],
                         'Material')

    def test_walls_rule_still_refuses_empty_cell_under_overhanging_header(self):
        spec, cells, rules = self.overhanging_header()
        # Row B owns a drawn value cell (60..70) between the column walls, with no text.
        cells = cells + [(10, 65, 'B')]
        rules = rules + [(50, 90, 60), (0, 50.25, 62)]
        walls = [(0, 55, 110), (50, 55, 110), (90, 55, 110)]
        spec['row_pattern'] = '[AB]'
        for multiline in (False, True):
            with self.subTest(multiline=multiline):
                spec['rules'] = {'value': {'multiline': True}} if multiline else {}
                with self.assertRaisesRegex(ValueError, 'empty ruled cell'):
                    table_rows(cells, spec, rules, walls)

    def test_walls_rule_does_not_fill_empty_cell_from_wrapped_neighbor(self):
        spec = self.spec({'multiline': True})
        spec['shared_distance'] = 30
        # The mapped column (walls 40..60) is empty; only the neighbor holds wrapped text.
        cells = [(10, 100, 'Model No.'), (50, 100, 'Value'),
                 (100, 100, 'Neighbor'), (10, 80, 'A'),
                 (65, 96, 'Wrapped'), (66, 95, 'neighbor'), (67, 94, 'text')]
        spec['anchors'] = ['Neighbor']
        rules = [(40, 90, 60), (40, 90, 90), (60, 90, 78), (60, 90, 82)]
        walls = [(40, 60, 110), (60, 60, 110), (90, 60, 110)]
        with self.assertRaisesRegex(ValueError, 'empty ruled cell for Value'):
            table_rows(cells, spec, rules, walls)

    def test_overhanging_header_with_vertical_rules(self):
        spec, cells, rules = self.overhanging_header()
        walls = [(0, 60, 110), (50, 60, 110), (90, 60, 110)]
        self.assertEqual(table_rows(cells, spec, rules, walls)['A']['value'],
                         '0.012')
