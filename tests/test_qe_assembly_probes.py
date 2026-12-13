"""Assembly inspection must visit actual bodies and retain either block's error."""
import unittest
from unittest.mock import patch
from runtime.check import Rows
from vendors.hiwin.qe.guideway.src import check
from vendors.hiwin.qe.guideway.src.guideway import parse


class AssemblyProbes(unittest.TestCase):
    def fixture(self):
        part = parse('QEH15CA2R1000ZAP')
        def body(name, lo, hi):
            return dict(name=name, closed=True, bbox=dict(min=lo, max=hi))
        measurement = {'bodies': [
            body('second', [-17, 220.2, 4], [17, 279.8, 24]),
            body('rail', [-7.5, -500, 0], [7.5, 500, 12.5]),
            body('first', [-17, -279.8, 4], [17, -220.2, 24]),
        ]}
        return part, measurement

    def test_all_components_and_worst_error(self):
        part, measurement = self.fixture()
        called = []
        def probe(component, design, out, measurement=None, measured=None):
            called.append((component.kind, component.code))
            self.assertEqual(len(measurement['bodies']), 1)
            rows = Rows()
            for spec in check.spec_rows(component):
                value = float(spec['value'])
                if spec['dimension'] == 'B' and component.code == 'second':
                    value += .00504
                measured[spec['dimension']] = value
                rows.num(spec['dimension'], float(spec['value']), value, .005, 'test')
            return rows
        with patch.object(check, 'run_measure', return_value=[measurement]), patch.object(check, 'check', side_effect=probe):
            rows = check.assembly_check(part, 'design', 'out').rows
        self.assertCountEqual(called, [('rail', 'Rail'), ('block', 'first'), ('block', 'second')])
        self.assertFalse(next(r[0] for r in rows if r[1] == 'B'))
        self.assertTrue(next(r[0] for r in rows if r[1] == 'd'))

    def test_missing_probe_on_second_block_fails(self):
        part, measurement = self.fixture()
        def probe(component, *args, **kwargs):
            rows = Rows()
            if component.code != 'second':
                kwargs['measured']['B'] = 26
                rows.num('B', 26, 26, .005, 'test')
            return rows
        with patch.object(check, 'run_measure', return_value=[measurement]), patch.object(check, 'check', side_effect=probe):
            rows = check.assembly_check(part, 'design', 'out').rows
        self.assertFalse(next(r[0] for r in rows if r[1] == 'B'))

    def test_clearance_faces_follow_observed_block_center(self):
        part, measurement = self.fixture()
        body = measurement['bodies'][0]
        commands = check.block_clearance_commands(part, {'bodies': [body]})
        for command in commands:
            for item in command['params']['items']:
                self.assertEqual(item['point'][1], 250)

    def test_rail_selector_uses_recipe_name_even_with_ordering_code_display(self):
        codes = [f'QEW{size}CA2R1000ZAP' for size in ('15', '20', '25', '30', '35')]
        codes.append('QEW15CA2U1000ZBUPMIV+KK+RC')
        for code in codes:
            with self.subTest(code=code):
                _, measurement = self.fixture()
                part = parse(code)
                measurement['bodies'][1]['name'] = part.code
                selectors = []
                def probe(component, *args, **kwargs):
                    if component.kind == 'rail':
                        selectors.append(component.code)
                        for row in check.spec_rows(component):
                            kwargs['measured'][row['dimension']] = float(row['value'])
                    return Rows()
                with patch.object(check, 'run_measure', return_value=[measurement]), patch.object(check, 'check', side_effect=probe):
                    rows = check.assembly_check(part, 'design', 'out').rows
                self.assertEqual(selectors, ['Rail'])
                for label in ('d', 'D', 'h', 'E', 'P'):
                    self.assertTrue(next(row[0] for row in rows if row[1] == label))
