"""Offline insertion contract checks for the EG package."""
import csv
import json
import re
from pathlib import Path
import tomllib
import unittest

from runtime.rhai_depth import depths

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'vendors/hiwin/eg/guideway'


class EgPackage(unittest.TestCase):
    def test_valid_codes_are_never_refused_by_tables(self):
        valid = set()
        for line in (PACKAGE / 'codes.txt').read_text().splitlines():
            text = line.split('#', 1)[0].strip()
            if text and not text.startswith('!'):
                valid.add(text.split()[0])
        self.assertIn('EGW20SA1R500', valid)
        tables = [PACKAGE / 'data/refusals.csv']
        tables.extend((PACKAGE / 'parametric').glob('*/tables/refusals.csv'))
        self.assertGreater(len(tables), 1)
        for path in tables:
            with path.open(newline='') as stream:
                refused = {row['code'] for row in csv.DictReader(stream)}
            with self.subTest(table=str(path.relative_to(PACKAGE))):
                self.assertFalse(valid & refused, sorted(valid & refused))

    def test_parser_contracts(self):
        allowed_types = {'choice', 'map', 'int', 'decimal', 'text'}
        allowed_statuses = {'verified', 'needs_review', 'not_modelled'}
        for design in (PACKAGE / 'parametric').iterdir():
            manifest = tomllib.loads((design / 'generator.toml').read_text())
            for name, parameter in manifest['parameters'].items():
                with self.subTest(parameter=name):
                    self.assertIn(parameter['type'], allowed_types)
            for name, row in manifest['rows'].items():
                with self.subTest(row=name):
                    self.assertIn(row['status'], allowed_statuses)
            for table in (design / 'tables').glob('*.csv'):
                self.assertRegex(table.stem, r'^[A-Za-z0-9_]+$')
                with table.open(newline='') as stream:
                    for row in csv.reader(stream):
                        self.assertTrue(all(len(cell) <= 512 for cell in row), table.name)
            reader = (design / 'generator.rhai').read_text()
            # These mutate strings and cannot be chained as value expressions.
            self.assertIsNone(re.search(
                r'\.(?:trim|make_upper|pad|truncate)\s*\(', reader))

    def test_package_file_sizes(self):
        for path in PACKAGE.rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                with self.subTest(path=str(path.relative_to(PACKAGE))):
                    self.assertLess(path.stat().st_size, 200 * 1024)

    def test_entry_modules_exist(self):
        manifest = tomllib.loads((PACKAGE / 'generator.toml').read_text())
        for entry in manifest['entry'].values():
            module = entry.split(':')[0]
            self.assertTrue((PACKAGE / 'src' / (module + '.py')).is_file(), module)

    def test_reader_expression_budget(self):
        for path in (PACKAGE / 'parametric').rglob('generator.rhai'):
            for line, depth, in_function in depths(path.read_text()):
                with self.subTest(reader=path.name, line=line):
                    self.assertLessEqual(depth, 14 if in_function else 12)

    def test_recipe_configuration_targets(self):
        for path in (PACKAGE / 'parametric').rglob('*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            parameters = {c['params']['name'] for c in commands
                          if c['command'] == 'parameters.add'}
            features = {c['params']['name'] for c in commands
                        if c['command'].startswith('solid.') and 'name' in c['params']}
            rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
            self.assertLessEqual(len(parameters), 64)
            self.assertTrue(parameters)
            self.assertTrue(rows)
            for command in commands:
                kind, params = command['command'], command['params']
                if kind == 'config.configure':
                    self.assertFalse(set(params.get('params', [])) - parameters)
                    self.assertFalse(set(params.get('features', [])) - features)
                elif kind == 'config.row':
                    for key in params['values']:
                        prefix, target = key.split(':', 1)
                        self.assertIn(prefix, ('param', 'suppress'))
                        self.assertIn(target, parameters if prefix == 'param' else features)
                elif kind == 'config.activate':
                    self.assertIn(params['name'], rows)
                elif kind == 'config.column':
                    target = params['target']
                    self.assertIn(target, parameters | features)
