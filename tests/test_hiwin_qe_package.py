"""QE packaging constraints and mutation checks."""
import unittest
from vendors.hiwin.qe.guideway.src.package_audit import audit, recipe_errors


class PackageAudit(unittest.TestCase):
    def test_current_packages(self):
        self.assertEqual(audit(), [])

    def test_unknown_expression_parameter(self):
        commands = [{'command': 'parameters.add', 'params': {
            'name': 'width', 'expression': 'missing+1', 'unit': 'mm'}}]
        self.assertIn('parameters.add: undeclared parameter missing', recipe_errors(commands))

    def test_units_only_after_a_number(self):
        def errors(expression):
            return recipe_errors([{'command': 'parameters.add', 'params': {
                'name': 'width', 'expression': expression, 'unit': 'mm'}}])
        self.assertEqual(errors('2*(1 mm)'), [])
        for expression in ('2*mm', '(mm)', '2 mmx', '2 cm2'):
            self.assertTrue(errors(expression), expression)

    def test_parameter_limit(self):
        commands = [{'command': 'parameters.add', 'params': {
            'name': f'p{i}', 'expression': '1', 'unit': 'mm'}} for i in range(65)]
        self.assertIn('more than 64 parameters', recipe_errors(commands))

    def test_missing_configuration_targets(self):
        commands = [
            {'command': 'config.activate', 'params': {'name': 'absent'}},
            {'command': 'config.column', 'params': {'parameter': 'absent'}},
            {'command': 'config.row', 'params': {'name': 'row', 'values': {'param:absent': '1'}}},
        ]
        self.assertEqual(len(recipe_errors(commands)), 3)

class ParserLimits(unittest.TestCase):
    def test_parameter_names_and_types(self):
        from vendors.hiwin.qe.guideway.src.package_audit import manifest_errors
        for name in ('mm', 'thread', 'deg'):
            errors = recipe_errors([{'command': 'parameters.add',
                                     'params': {'name': name, 'expression': '1'}}])
            self.assertIn(f'forbidden parameter name {name}', errors)
        self.assertTrue(manifest_errors({'parameters': {'x': {'type': 'float'}}}))
        for kind in ('choice', 'map', 'int', 'decimal', 'text'):
            self.assertEqual(manifest_errors({'parameters': {'x': {'type': kind}}}), [])

    def test_reader_identifiers_and_mutating_chains(self):
        from vendors.hiwin.qe.guideway.src.package_audit import reader_errors
        for source in ('let thread = 1;', '#{ thread: 1 }'):
            self.assertIn('reserved identifier thread', reader_errors(source))
        for method in ('trim', 'make_upper', 'pad', 'truncate'):
            self.assertTrue(reader_errors(f'value.{method}().to_string();'))
            self.assertEqual(reader_errors(f'value.{method}();'), [])
            self.assertTrue(reader_errors(f'value.{method}(length(1 + f(2))).to_string();'))
            self.assertEqual(reader_errors(f'value.{method}(length(f(2)));'), [])
        self.assertEqual(reader_errors('// let thread = 1;\nlet text = "value.trim().x";'), [])


class CheckEntryContract(unittest.TestCase):
    def test_direct_import(self):
        from vendors.hiwin.qe.guideway.src.package_audit import check_entry_errors
        for source in ('from runtime.check import run_measure',
                       'from runtime.check import Rows, run_measure as run_measure'):
            self.assertEqual(check_entry_errors(source), [])

    def test_unavailable_or_conditional_import(self):
        from vendors.hiwin.qe.guideway.src.package_audit import check_entry_errors
        for source in ('from another.check import run_measure',
                       'from .runtime.check import run_measure',
                       'from runtime.check import run_measure as measure',
                       'from runtime.check import *',
                       'def check():\n    from runtime.check import run_measure',
                       'if True:\n    from runtime.check import run_measure',
                       '# from runtime.check import run_measure',
                       '"from runtime.check import run_measure"',
                       'def invalid('):
            with self.subTest(source=source):
                self.assertTrue(check_entry_errors(source))
