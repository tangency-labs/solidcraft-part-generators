"""Offline positional parser tests. Synthetic layouts are not catalog recordings."""
import unittest
from runtime.table_check import table_rows, compare, normalize


class TableCheckTests(unittest.TestCase):
    def spec(self):
        return dict(csv='data/blocks.csv', page=58, columns={'H2':'H2'},
                    row_pattern=r'EGW15[SC]A', header_y=[99,101],
                    key_template='{model}', shared_distance=6)

    def cells(self):
        # Synthetic shared cell between SA and CA, using the reported catalog value.
        return [(10,100,'Model No.'),(50,100,'H2'),(10,90,'EGW15SA'),
                (10,80,'EGW15CA'),(50,85,'5.5')]

    def test_shared_cell(self):
        printed = table_rows(self.cells(), self.spec())
        self.assertEqual(printed['EGW15CA']['H2'], '5.5')
        self.assertEqual(printed['EGW15SA']['H2'], '5.5')

    def test_known_wrong_value_fails(self):
        spec = self.spec()
        errors = compare([{'model':'EGW15SA','H2':'7.5'}],
                         table_rows(self.cells(),spec),spec,'hiwin.eg.guideway')
        self.assertEqual(errors, ['hiwin.eg.guideway, data/blocks.csv, EGW15SA, H2, 7.5, 5.5, page 58'])

    def test_missing_header_fails(self):
        with self.assertRaises(ValueError):
            table_rows(self.cells()[1:],self.spec())

    def test_exact_values(self):
        self.assertEqual(normalize('5.50'),normalize('5.5'))
        self.assertNotEqual(normalize('M5'),normalize('5'))
        self.assertEqual(normalize('-'), '-')

    def test_only_matching_cited_conflict_exempts(self):
        spec = self.spec()
        row = {'model':'EGW15SA','H2':'7.5'}
        printed = table_rows(self.cells(),spec)
        conflict = dict(model='EGW15SA',item='H2',printed='5.5',other='7.5',source='S58',page='58')
        self.assertFalse(compare([row],printed,spec,'eg',[conflict]))
        conflict.pop('source')
        self.assertTrue(compare([row],printed,spec,'eg',[conflict]))

    def test_recorded_egw15_cells(self):
        import json
        from pathlib import Path
        cells = json.loads((Path(__file__).parent/'fixtures/egw15_table_cells.json').read_text())
        spec = self.spec()
        spec['header_y'] = [272,274]
        spec['shared_distance'] = 9
        printed = table_rows(cells, spec)
        self.assertEqual(printed['EGW15SA']['H2'], '5.5')
        self.assertEqual(printed['EGW15CA']['H2'], '5.5')
        self.assertTrue(compare([{'model':'EGW15SA','H2':'7.5'}], printed, spec, 'hiwin.eg.guideway'))
