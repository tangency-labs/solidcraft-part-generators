"""Offline package contracts that Python-only code parsing cannot exercise."""
import json
import re
import tomllib
import unittest

from runtime import registry, rhai_depth
from runtime.fieldtemplate import Template


class LinearBushingPackage(unittest.TestCase):
    def setUp(self):
        self.gen = next(g for g in registry.generators()
                        if g.id == 'misumi.lb.linear-bushing')

    def test_native_parameter_types_and_real_templates(self):
        allowed = {'choice', 'map', 'int', 'decimal', 'text'}
        for path in self.gen.dir.rglob('generator.toml'):
            manifest = tomllib.loads(path.read_text())
            for name, field in manifest.get('parameters', {}).items():
                with self.subTest(package=path.name, parameter=name):
                    self.assertIn(field['type'], allowed)
            if 'template' not in manifest:
                continue
            templates = [Template.parse(t['pattern'], parameters=manifest['parameters'])
                         for t in manifest['template']]
            for line in (self.gen.dir / 'codes.txt').read_text().splitlines():
                if not line or line.startswith('!'):
                    continue
                with self.subTest(code=line):
                    self.assertEqual(sum(t.match(line) is not None for t in templates), 1)

    def test_package_size_and_entry_modules(self):
        for path in self.gen.dir.rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                self.assertLess(path.stat().st_size, 200 * 1024, path.name)
        manifest = tomllib.loads((self.gen.dir / 'generator.toml').read_text())
        for entry in manifest['entry'].values():
            module = entry.split(':')[0]
            self.assertTrue((self.gen.dir / 'src' / (module + '.py')).is_file(), module)

    def test_recipe_parameter_and_configuration_targets(self):
        for path in self.gen.dir.glob('parametric/*/*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            names = [c['params']['name'] for c in commands
                     if c['command'] == 'parameters.add']
            self.assertEqual(len(names), len(set(names)))
            self.assertLessEqual(len(names), 64)
            self.assertFalse(set(names) & {'m', 'mm', 'in', 'deg', 'rad', 'cm', 'ft'})
            rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
            for command in commands:
                params = command['params']
                if command['command'] == 'config.activate':
                    self.assertIn(params['name'], rows)
                if command['command'] == 'config.column':
                    self.assertIn(params['target'].removeprefix('param:'), names)
                if command['command'] == 'config.row':
                    for target in params['values']:
                        self.assertIn(target.removeprefix('param:'), names)
            reader = (path.parent / 'generator.rhai').read_text()
            returned = re.search(r'parameters:\s*#\{([^}]+)\}', reader)
            self.assertIsNotNone(returned)
            for name in re.findall(r'(\w+)\s*:', returned[1]):
                self.assertIn(name, names)
            # Bare identifiers in numeric feature expressions must be declared.
            for command in commands:
                if not command['command'].startswith('solid.'):
                    continue
                for key in ('diameter', 'height'):
                    expression = command['params'].get(key)
                    if isinstance(expression, str):
                        self.assertLessEqual(set(re.findall(r'[A-Za-z_]\w*', expression)), set(names))

    def test_reader_stays_below_conservative_depth_budget(self):
        for path in self.gen.dir.glob('parametric/*/generator.rhai'):
            source = path.read_text()
            # The shared estimator budgets four levels per call/array. Also
            # count block/map braces, which its general check omits.
            clean = rhai_depth._strip(source)
            brace = 0
            braces = {}
            for number, line in enumerate(clean.splitlines(), 1):
                peak = brace
                for char in line:
                    brace += (char == '{') - (char == '}')
                    peak = max(peak, brace)
                braces[number] = peak
            for line, depth, inside_function in rhai_depth.depths(source):
                with self.subTest(line=line):
                    self.assertLessEqual(depth + braces[line], 14 if inside_function else 12)
