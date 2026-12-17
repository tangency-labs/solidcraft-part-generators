"""Check HG package constraints without running the CAD host."""
import csv
import json
import tomllib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/hg/guideway'


class HostLimitTests(unittest.TestCase):
    def test_package_files_are_under_200_kib(self):
        # The files tools/workshop package_files ships, plus the preview; check records stay in the repo.
        shipped = [p for p in (ROOT / 'parametric').rglob('*')
                   if p.is_file() and '__pycache__' not in p.parts]
        shipped += [ROOT / 'sources.toml', ROOT / 'PROVENANCE.md', ROOT / 'preview.png']
        shipped += sorted((ROOT / 'data').glob('*.csv'))
        self.assertTrue(any(p.suffix == '.rhai' for p in shipped))
        for path in shipped:
            self.assertLess(path.stat().st_size, 200 * 1024, str(path.relative_to(ROOT)))

    def test_inserted_designs_have_at_most_64_parameters(self):
        recipes = list((ROOT / 'parametric').rglob('*.recipe.json'))
        self.assertTrue(recipes)
        for path in recipes:
            commands = json.loads(path.read_text())['commands']
            parameters = [c['params']['name'] for c in commands
                          if c['command'] == 'parameters.add']
            self.assertLessEqual(len(parameters), 64, path.name)
            self.assertEqual(len(parameters), len(set(parameters)))
            rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
            names = {c['params'].get('name') for c in commands
                     if not c['command'].startswith('config.')}
            for command in commands:
                op, args = command['command'], command['params']
                if op == 'config.activate':
                    self.assertIn(args['name'], rows)
                if op == 'config.column':
                    self.assertIn(args['target'], names)

    def test_reader_tables_and_parameter_contract(self):
        for manifest in (ROOT / 'parametric').glob('*/generator.toml'):
            spec = tomllib.loads(manifest.read_text())
            for name, parameter in spec['parameters'].items():
                self.assertIn(parameter['type'], {'choice', 'map', 'int', 'decimal', 'text'}, name)
                self.assertNotIn(name, {'m', 'mm', 'cm', 'in', 'ft', 'deg', 'rad', 's', 'kg'})
            for row in spec['rows'].values():
                self.assertIn(row['status'], {'verified', 'needs_review', 'not_modelled'})
            for table in (manifest.parent / 'tables').glob('*.csv'):
                self.assertRegex(table.stem, r'^[A-Za-z0-9_]+$')
                with table.open(newline='') as stream:
                    for row in csv.reader(stream):
                        self.assertTrue(all(len(cell) <= 512 for cell in row), table.name)

    def test_rhai_reserved_names_and_mutating_chains(self):
        reserved = set('thread fn let const import export private static shared go spawn sync async '
                       'await yield package super module default void null case public protected '
                       'new use with is var match goto exit print debug eval'.split())
        from importlib import import_module
        lexer = import_module('vendors.hiwin.hg.guideway.src.reader_depth').TOKENS
        for path in (ROOT / 'parametric').glob('*/generator.rhai'):
            tokens = [m.group() for m in lexer.finditer(path.read_text())
                      if not m.group().startswith(('//', '/*'))]
            for i, token in enumerate(tokens):
                if token in ('let', 'const', 'fn'):
                    self.assertNotIn(tokens[i+1], reserved)
                if token == ':' and i:
                    self.assertNotIn(tokens[i-1], reserved)
                if token in ('trim', 'make_upper', 'pad', 'truncate') and i and tokens[i-1] == '.':
                    # Mutators return unit. HG has no need to use them at all.
                    self.fail(f'{path.name}: mutating string method {token}')

    def test_all_entry_modules_exist(self):
        manifest = tomllib.loads((ROOT / 'generator.toml').read_text())
        for entry in manifest['entry'].values():
            module = entry.split(':')[0]
            self.assertTrue((ROOT / 'src' / (module + '.py')).is_file(), module)
