"""Offline checks for the shaft support package's insertion limits."""
import importlib.util
import json
import re
import tomllib
import unittest
from pathlib import Path


GEN = Path(__file__).resolve().parents[1] / 'vendors/misumi/shf/shaft-holder'


class PackageLimits(unittest.TestCase):
    def test_package_files(self):
        files = [p for p in GEN.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
        self.assertTrue(files)
        for path in files:
            with self.subTest(path=str(path.relative_to(GEN))):
                self.assertLess(path.stat().st_size, 200 * 1024)

    def test_table_and_parameter_contracts(self):
        for path in GEN.glob('parametric/*/generator.toml'):
            meta = tomllib.loads(path.read_text())
            for name, spec in meta.get('parameters', {}).items():
                self.assertIn(spec['type'], {'choice', 'map', 'int', 'decimal', 'text'})
            for table in (path.parent/'tables').glob('*.csv'):
                self.assertRegex(table.stem, r'^[A-Za-z0-9_]+$')
                import csv
                with table.open(newline='') as stream:
                    self.assertTrue(all(len(cell) <= 512 for row in csv.reader(stream) for cell in row))

    def test_entry_modules_exist(self):
        entry = tomllib.loads((GEN / 'generator.toml').read_text())['entry']
        for value in entry.values():
            self.assertTrue((GEN / 'src' / (value.split(':')[0] + '.py')).is_file())

    def test_reader_depth(self):
        spec = importlib.util.spec_from_file_location('shf_reader_depth', GEN/'src/reader_depth.py')
        guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(guard)
        for path in GEN.glob('parametric/*/generator.rhai'):
            for name, depth, limit in guard.budgets(path.read_text()):
                with self.subTest(design=path.parent.name, scope=name):
                    self.assertLessEqual(depth, limit)

    def test_depth_guard_counts_blocks_maps_and_operator_chains(self):
        spec = importlib.util.spec_from_file_location('shf_reader_depth_cases', GEN/'src/reader_depth.py')
        guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(guard)
        cases = (
            'fn f() { ' + 'if true { '*7 + '1;' + '} '*7 + '}',
            'fn f() { let x = ' + '#{a: '*7 + '1' + '} '*7 + '; }',
            'fn f() { let x = ' + 'g('*7 + '1' + ')'*7 + '; }',
            'fn f() { let x = ' + '['*7 + '1' + ']'*7 + '; }',
            'fn f() { let x = ' + '+'.join(['a']*16) + '; }',
        )
        for source in cases:
            with self.subTest(source=source):
                self.assertTrue(any(depth > limit for _, depth, limit in guard.budgets(source)))
        self.assertTrue(all(depth <= limit for _, depth, limit in
                            guard.budgets('fn f() { let x = "(((((("; // {{{{{{\n x }')))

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

class ParserContracts(unittest.TestCase):
    def test_reader_identifiers_and_string_chains(self):
        reserved = set(('thread fn let const import export private static shared go spawn '
                        'sync async await yield package super module default void null '
                        'case public protected new use with is var match goto exit print debug eval').split())
        for path in GEN.glob('parametric/*/generator.rhai'):
            source = path.read_text()
            variables = set(re.findall(r'\b(?:let|const)\s+(\w+)', source))
            keys = set(re.findall(r'(?:#\{|,)\s*(\w+)\s*:', source))
            with self.subTest(design=path.parent.name):
                self.assertFalse((variables | keys) & reserved)
                self.assertNotRegex(source, r'\.(?:trim|make_upper|pad|truncate)\([^\n;]*\)\s*\.')
                self.assertNotRegex(source, r'\{[^{}]*:\s*if\b')

    def test_check_imports_adapter_at_top_level(self):
        import ast
        tree = ast.parse((GEN/'src/check.py').read_text())
        self.assertTrue(any(isinstance(node, ast.ImportFrom) and
                            node.module == 'runtime.check' and
                            any(alias.name == 'run_measure' for alias in node.names)
                            for node in tree.body))
