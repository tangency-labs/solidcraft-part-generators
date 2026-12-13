"""Offline checks for the shaft support package's insertion limits."""
import json
import re
import tomllib
import unittest
from pathlib import Path

from runtime.rhai_depth import depths

GEN = Path(__file__).resolve().parents[1] / 'vendors/misumi/shf/shaft-holder'


class PackageLimits(unittest.TestCase):
    def test_package_files(self):
        files = [p for p in GEN.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
        self.assertTrue(files)
        for path in files:
            with self.subTest(path=str(path.relative_to(GEN))):
                self.assertLess(path.stat().st_size, 200 * 1024)

    def test_entry_modules_exist(self):
        entry = tomllib.loads((GEN / 'generator.toml').read_text())['entry']
        for value in entry.values():
            self.assertTrue((GEN / 'src' / (value.split(':')[0] + '.py')).is_file())

    def test_reader_depth(self):
        # Use the existing conservative call/operator estimator with the
        # stricter insertion limits required for this package.
        for path in GEN.glob('parametric/*/generator.rhai'):
            for line, depth, inside_function in depths(path.read_text()):
                with self.subTest(design=path.parent.name, line=line):
                    self.assertLessEqual(depth, 14 if inside_function else 12)

    def test_parameters_and_configuration_targets(self):
        for path in GEN.glob('parametric/*/*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            parameters = {c['params']['name']: c['params'] for c in commands
                          if c['command'] == 'parameters.add'}
            rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
            with self.subTest(design=path.parent.name):
                self.assertLessEqual(len(parameters), 64)
                self.assertFalse(set(parameters) & {'m', 'mm', 'in', 'deg'})
                for c in commands:
                    name, p = c['command'], c['params']
                    if name == 'config.activate':
                        self.assertIn(p['name'], rows)
                    if name == 'config.configure':
                        self.assertTrue(set(p['params']) <= parameters.keys())
                    if name == 'config.column':
                        target = p['target']
                        if target.startswith('param:'):
                            self.assertIn(target[6:], parameters)
                    if name == 'config.row':
                        for target in p['values']:
                            if target.startswith('param:'):
                                self.assertIn(target[6:], parameters)
                # All current expressions use arithmetic and declared names;
                # text parameters are literal ordering codes.
                for p in parameters.values():
                    if p.get('unit') != 'text':
                        names = set(re.findall(r'[A-Za-z_][A-Za-z_0-9]*', p['expression']))
                        self.assertTrue(names <= parameters.keys(), names - parameters.keys())
                def expressions(value):
                    if isinstance(value, str):
                        yield value
                    elif isinstance(value, list):
                        for item in value:
                            yield from expressions(item)
                numeric = {'points', 'distance', 'diameter', 'height', 'base',
                           'length', 'width', 'corner', 'radius'}
                for c in commands:
                    if not c['command'].startswith(('solid.', 'sketch.')):
                        continue
                    for key, value in c['params'].items():
                        if key not in numeric:
                            continue
                        for expression in expressions(value):
                            names = set(re.findall(r'[A-Za-z_][A-Za-z_0-9]*', expression))
                            self.assertTrue(names <= parameters.keys(), names - parameters.keys())
                reader = (path.parent / 'generator.rhai').read_text()
                assigned = set(re.findall(r'params\.([A-Za-z_][A-Za-z_0-9]*)\s*=', reader))
                self.assertTrue(assigned <= parameters.keys(), assigned - parameters.keys())


if __name__ == '__main__':
    unittest.main()
