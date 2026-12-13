"""Offline package contracts for the shaft-support readers and recipes."""
import csv
import json
import importlib
from pathlib import Path
import re
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/sth/flanged-shaft-support'


def missing_columns(source, design):
    missing = []
    for table, column in re.findall(r'table\("([\w-]+)",\s*[^,]+,\s*"([\w-]+)"\)', source):
        path = design / 'tables' / (table + '.csv')
        with path.open(newline='') as stream:
            header = next(csv.reader(stream))
        if column not in header:
            missing.append((table, column))
    return missing


class SupportPackage(unittest.TestCase):
    def test_package_table_names_are_plain(self):
        for path in GEN.glob('parametric/*/tables/*.csv'):
            with self.subTest(table=str(path.relative_to(GEN))):
                self.assertRegex(path.stem, r'^[A-Za-z0-9_]+$')
                with path.open(newline='') as stream:
                    for row in csv.reader(stream):
                        self.assertTrue(all(len(cell) <= 512 for cell in row))
        for reader in GEN.glob('parametric/*/generator.rhai'):
            for name in re.findall(r'table\("([^"\n]+)"', reader.read_text()):
                self.assertRegex(name, r'^[A-Za-z0-9_]+$')

    def test_lookup_columns_exist_in_packaged_tables(self):
        for design in (GEN / 'parametric').iterdir():
            with self.subTest(design=design.name):
                self.assertEqual(missing_columns((design / 'generator.rhai').read_text(), design), [])

    def test_detects_previous_square_reader_defect(self):
        design = GEN / 'parametric/sth-square'
        source = 'table("square_availability", typ, "square-sizes")'
        self.assertEqual(missing_columns(source, design), [('square_availability', 'square-sizes')])

    def test_package_size_parameter_and_entry_limits(self):
        for path in GEN.rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                with self.subTest(file=str(path.relative_to(GEN))):
                    self.assertLess(path.stat().st_size, 200 * 1024)
        entry = tomllib.loads((GEN / 'generator.toml').read_text())['entry']
        for value in entry.values():
            self.assertTrue((GEN / 'src' / (value.split(':')[0] + '.py')).is_file())
        for recipe in GEN.glob('parametric/*/*.recipe.json'):
            commands = json.loads(recipe.read_text())['commands']
            parameters = {c['params']['name'] for c in commands if c['command'] == 'parameters.add'}
            rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
            self.assertLessEqual(len(parameters), 64)
            for command in commands:
                p = command['params']
                if command['command'] == 'config.row':
                    for key in p['values']:
                        if key.startswith('param:'):
                            self.assertIn(key[6:], parameters)
                if command['command'] == 'config.activate':
                    self.assertIn(p['name'], rows)
                if command['command'] == 'config.column' and p.get('target', '').startswith('param:'):
                    self.assertIn(p['target'][6:], parameters)

    def test_reader_depth(self):
        audit = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.reader_depth')
        for reader in GEN.glob('parametric/*/generator.rhai'):
            self.assertEqual(audit.violations(reader.read_text()), [], reader.parent.name)
        self.assertTrue(audit.violations('fn f() { let x = ' + 'f(' * 15 + '0' + ')' * 15 + '; }'))
        self.assertTrue(audit.violations('let x = ' + '1+' * 15 + '0;'))
