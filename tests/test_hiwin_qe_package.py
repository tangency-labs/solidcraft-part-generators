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
