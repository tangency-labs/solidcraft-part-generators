"""Pattern counts must remain dimensionless before any configuration builds."""
import json
from pathlib import Path
import re
import tomllib
import unittest

DESIGN = (Path(__file__).resolve().parents[1] /
          'vendors/hiwin/hg/guideway/parametric/hg-guideway')


class CountUnitTests(unittest.TestCase):
    def setUp(self):
        self.commands = json.loads(
            (DESIGN/'hg-guideway.recipe.json').read_text())['commands']
        self.parameters = {c['params']['name']: c['params']
                           for c in self.commands
                           if c['command'] == 'parameters.add'}

    def test_every_pattern_count_expression_is_dimensionless(self):
        checked = set()

        def check(expression):
            for name in re.findall(r'[A-Za-z_][A-Za-z_0-9]*', str(expression)):
                self.assertIn(name, self.parameters)
                if name in checked:
                    continue
                checked.add(name)
                parameter = self.parameters[name]
                self.assertEqual(parameter.get('unit'), 'none', name)
                check(parameter['expression'])

        for command in self.commands:
            if command['command'].startswith('solid.pattern.'):
                for key, value in command['params'].items():
                    if key.startswith('count'):
                        check(value)
        self.assertIn('gsetRA_block_count', checked)
        self.assertIn('c3_hole_count', checked)

    def test_all_declared_integer_inputs_and_count_parameters_have_unit_none(self):
        inputs = tomllib.loads((DESIGN/'generator.toml').read_text())['parameters']
        names = {name for name, spec in inputs.items() if spec['type'] == 'int'}
        names.update(name for name in self.parameters if name.endswith('_count'))
        self.assertTrue(names)
        for name in sorted(names):
            with self.subTest(parameter=name):
                self.assertEqual(self.parameters[name].get('unit'), 'none')
