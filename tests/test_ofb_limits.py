"""Offline OFB package guards for the insertion limits required by this port."""
import csv
import json
from pathlib import Path
import re
import tomllib
import unittest

from runtime.rhai_depth import _strip, depths

ROOT = Path(__file__).resolve().parents[1] / 'vendors/misumi/ofb/oil-free-bushing'
UNITS = {'m', 'mm', 'cm', 'in', 'ft', 'deg', 'rad', 'kg', 'g', 's'}
# Numeric arguments used by the current cylinder recipes. Text labels, body
# names and enum values are deliberately excluded from expression scanning.
NUMERIC = {'diameter', 'height', 'base', 'radius', 'distance', 'angle', 'length', 'width', 'corner', 'points', 'start', 'through', 'end'}
BUILTINS = UNITS | {'pi', 'sqrt', 'sin', 'cos', 'tan', 'abs', 'min', 'max'}


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def recipe_problems(commands, manifest):
    problems = []
    declared = {c['params']['name'] for c in commands if c['command'] == 'parameters.add'}
    if len(declared) > 64:
        problems.append('more than 64 parameters')
    if declared & UNITS:
        problems.append('parameter name is a unit')
    rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
    for c in commands:
        kind, p = c['command'], c['params']
        expressions = []
        if kind == 'parameters.add' and p.get('unit') != 'text':
            expressions.append(p['expression'])
        if kind.startswith(('solid.', 'sketch.')):
            for key in NUMERIC & p.keys():
                expressions.extend(strings(p[key]))
        if kind == 'config.row':
            for key, value in p['values'].items():
                if key.startswith('param:'):
                    if key[6:] not in declared:
                        problems.append('undeclared configuration parameter ' + key[6:])
                    expressions.extend(strings(value))
        for expression in expressions:
            # Strip numeric literals first so scientific notation is not a name.
            clean = re.sub(r'\b\d+(?:\.\d*)?(?:[eE][+-]?\d+)?', '', str(expression))
            unknown = set(re.findall(r'\b[A-Za-z_]\w*', clean)) - declared - BUILTINS
            problems.extend('undeclared expression parameter ' + name for name in sorted(unknown))
        if kind == 'config.activate' and p.get('row') not in rows:
            problems.append('activation names missing row')
        if kind == 'config.column':
            target = p.get('target', '')
            if target.startswith('param:') and target[6:] not in declared:
                problems.append('column names missing parameter')
    for name in manifest.get('parameters', {}):
        # `joined` is the text of a code that lacks its hyphen; the reader refuses every such code.
        if name not in declared and name != 'joined':
            problems.append('reader names missing parameter ' + name)
    if set(manifest.get('rows', {})) != rows:
        problems.append('manifest and recipe rows differ')
    return problems


class InsertionLimits(unittest.TestCase):
    def test_package_files_under_200_kib(self):
        # The files a package ships: check records, proofs and shots stay in the repository.
        files = [p for p in ROOT.rglob('*') if p.is_file() and (
            p.relative_to(ROOT).parts[0] in ('parametric', 'data')
            or p.name in ('sources.toml', 'PROVENANCE.md', 'preview.png', 'icon.svg', 'generator.toml'))]
        self.assertTrue(files)
        for path in files:
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertLess(path.stat().st_size, 200 * 1024)

    def test_recipes_under_190000_bytes(self):
        for path in sorted((ROOT / 'parametric').glob('*/*.recipe.json')):
            with self.subTest(recipe=path.name):
                self.assertLess(path.stat().st_size, 190_000)

    def test_every_design_parameter_and_configuration_target(self):
        for folder in sorted((ROOT / 'parametric').iterdir()):
            with self.subTest(design=folder.name):
                commands = json.loads((folder / (folder.name + '.recipe.json')).read_text())['commands']
                manifest = tomllib.loads((folder / 'generator.toml').read_text())
                self.assertEqual(recipe_problems(commands, manifest), [])
                # These guards scan the current cylinder geometry. A new command
                # needs its numeric fields covered before this test may pass.
                self.assertEqual({c['command'] for c in commands if c['command'].startswith('solid.')},
                                 ({'solid.revolve', 'solid.cylinder', 'solid.box'} if folder.name.startswith('ofb-compact')
                                  else {'solid.revolve', 'solid.cylinder', 'solid.extrude'} if folder.name == 'ofb-square'
                                  else {'solid.revolve'} if folder.name in ('ofb-bronze-straight', 'ofb-straight', 'ofb-bronze-shoulder')
                                  else {'solid.cylinder', 'solid.revolve'} if folder.name.startswith('ofb-round')
                                  else {'solid.cylinder'}))

    def test_reader_outputs_and_table_cells(self):
        reserved = set('thread fn let const import export private static shared go spawn sync async await yield package super module default void null case public protected new use with is var match goto exit print debug eval'.split())
        for folder in sorted((ROOT / 'parametric').iterdir()):
            source = (folder / 'generator.rhai').read_text()
            manifest = tomllib.loads((folder / 'generator.toml').read_text())
            self.assertTrue(all(value['type'] in {'choice', 'map', 'int', 'decimal', 'text'}
                                for value in manifest['parameters'].values()))
            self.assertNotRegex(_strip(source),
                r'\.(?:trim|make_upper|pad|truncate)\s*\([^)]*\)\s*\.')
            output = re.search(r'let params = #\{(.*?)\};', source, re.S)
            self.assertIsNotNone(output, folder.name)
            keys = set(re.findall(r'\b(\w+)\s*:', output.group(1)))
            self.assertLessEqual(keys, set(manifest['parameters']))
            self.assertNotIn('joined', keys)
            self.assertFalse(keys & reserved)
            self.assertFalse(set(re.findall(r'\blet\s+(\w+)', _strip(source))) & reserved)
            for row in manifest['rows'].values():
                self.assertIn(row['status'], {'verified', 'needs_review', 'not_modelled'})
            for table in (folder / 'tables').glob('*.csv'):
                self.assertRegex(table.stem, r'^[A-Za-z0-9_]+$')
                with table.open(newline='') as stream:
                    for row in csv.reader(stream):
                        self.assertTrue(all(len(cell) <= 512 for cell in row))
            # No rounds occur in these recipes, so no pair of fillet tangent
            # lengths needs checking. Adding rounds must add that calculation.
            commands = json.loads((folder / (folder.name + '.recipe.json')).read_text())['commands']
            self.assertFalse(any('fillet' in c['command'] for c in commands))

    def test_entry_modules_exist(self):
        manifest = tomllib.loads((ROOT / 'generator.toml').read_text())
        for entry in manifest['entry'].values():
            self.assertTrue((ROOT / 'src' / (entry.split(':')[0] + '.py')).is_file(), entry)

    def test_reader_depth_with_stricter_port_limits(self):
        for path in ROOT.glob('parametric/*/generator.rhai'):
            # Existing estimator charges four levels per call/array parenthesis.
            # Also charge every surrounding block/map, which it otherwise omits.
            source = path.read_text()
            braces = 0
            block_depth = {}
            for line, text in enumerate(_strip(source).splitlines(), 1):
                block_depth[line] = braces + text.count('{')
                braces += text.count('{') - text.count('}')
            for line, estimate, inside_function in depths(source):
                with self.subTest(reader=path.parent.name, line=line):
                    self.assertLessEqual(estimate + block_depth[line], 14 if inside_function else 12)

    def test_guard_rejects_broken_references(self):
        commands = [
            {'command': 'parameters.add', 'params': {'name': 'length', 'unit': 'mm', 'expression': 'missing+1'}},
            {'command': 'config.activate', 'params': {'row': 'absent'}},
            {'command': 'config.column', 'params': {'target': 'param:absent'}},
        ]
        self.assertEqual(recipe_problems(commands, {}), [
            'undeclared expression parameter missing', 'activation names missing row',
            'column names missing parameter'])
