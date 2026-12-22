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


def expression_names(value):
    """Names in this family's scalar and vector recipe expressions."""
    if isinstance(value, str):
        return set(re.findall(r"[A-Za-z_][A-Za-z_0-9]*", value))
    if isinstance(value, list):
        return set().union(*(expression_names(item) for item in value))
    return set()


def undeclared_parameters(commands):
    declared = {c['params']['name'] for c in commands
                if c['command'] == 'parameters.add'}
    missing = set()
    # These are the expression-bearing fields used by the four recipes.
    fields = {'solid.cylinder': ('diameter', 'height', 'base'),
              'solid.extrude': ('distance',), 'sketch.line': ('points',)}
    for command in commands:
        params = command['params']
        keys = fields.get(command['command'], ())
        if command['command'] == 'parameters.add' and params.get('unit') != 'text':
            keys = ('expression',)
        for key in keys:
            missing |= expression_names(params.get(key)) - declared - {'sqrt'}
        if command['command'] == 'config.configure':
            missing |= set(params.get('params', [])) - declared
    return missing


def chained_mutations(source):
    # Strings/comments cannot introduce a fake method call.
    source = re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"', '', source)
    return re.findall(r'\.(trim|make_upper|pad|truncate)\s*\([^()]*\)\s*\.', source)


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

    def test_recipe_expression_parameters_are_declared(self):
        for recipe in GEN.glob('parametric/*/*.recipe.json'):
            commands = json.loads(recipe.read_text())['commands']
            self.assertEqual(undeclared_parameters(commands), set(), recipe.parent.name)
            # Exercise a missing reference inside a nested coordinate array.
            broken = commands + [dict(command='sketch.line', params=dict(points=[[0, 'missing_d/2']]))]
            self.assertEqual(undeclared_parameters(broken), {'missing_d'})
            broken = commands + [dict(command='config.configure', params=dict(params=['missing_d']))]
            self.assertEqual(undeclared_parameters(broken), {'missing_d'})

    def test_parameter_types_names_and_row_statuses(self):
        units = {'m', 'mm', 'cm', 'in', 'ft', 'deg', 'rad', 'kg', 'g', 's'}
        for design in (GEN / 'parametric').iterdir():
            package = tomllib.loads((design / 'generator.toml').read_text())
            for parameter in package['parameters'].values():
                self.assertIn(parameter['type'], {'choice', 'map', 'int', 'decimal', 'text'})
            for row in package['rows'].values():
                self.assertIn(row['status'], {'verified', 'needs_review', 'not_modelled'})
            commands = json.loads(next(design.glob('*.recipe.json')).read_text())['commands']
            for command in commands:
                if command['command'] == 'parameters.add':
                    self.assertNotIn(command['params']['name'], units)

    def test_readers_do_not_chain_in_place_string_methods(self):
        for reader in GEN.glob('parametric/*/generator.rhai'):
            self.assertEqual(chained_mutations(reader.read_text()), [], reader.parent.name)
        for method in ('trim', 'make_upper', 'pad', 'truncate'):
            self.assertEqual(chained_mutations('value.'+method+'().to_string()'), [method])
        self.assertEqual(chained_mutations('value.trim(); value.to_string();'), [])
        self.assertEqual(chained_mutations('// value.trim().foo()\n"value.pad().foo()"'), [])

    def test_reader_bindings_and_map_keys_are_not_reserved(self):
        reserved = set('thread fn let const import export private static shared go spawn sync async await yield package super module default void null case public protected new use with is var match goto exit print debug eval'.split())
        for reader in GEN.glob('parametric/*/generator.rhai'):
            source = re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"', '', reader.read_text())
            names = re.findall(r'\b(?:let|const|fn)\s+([A-Za-z_]\w*)', source)
            names += re.findall(r'\b([A-Za-z_]\w*)\s*:', source)
            self.assertEqual(set(names) & reserved, set(), reader.parent.name)
