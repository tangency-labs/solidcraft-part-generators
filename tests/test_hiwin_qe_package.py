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
        self.assertEqual(reader_errors('// let thread = 1;\nlet text = "value.trim().x";'), [])
