"""Offline package contracts that Python-only code parsing cannot exercise."""
import ast
import json
import re
import tomllib
import unittest

from runtime import registry, rhai_depth
from runtime.fieldtemplate import Template


# Expression-bearing fields used by this package's native cylinder recipe.
# Keep the schema explicit: treating every string as an expression would mistake
# feature names and operation labels for undeclared parameters.
EXPRESSION_FIELDS = {'solid.box': {'length', 'width', 'height', 'corner'}, 'solid.cylinder': {'diameter', 'height', 'base'},
                     'sketch.line': {'points'},
                     'sketch.circle.center': {'center', 'diameter'}, 'sketch.fillet': {'radius'}}


def expression_names(value):
    if isinstance(value, str):
        return set(re.findall(r'[A-Za-z_]\w*', value))
    if isinstance(value, list):
        return set().union(*(expression_names(item) for item in value))
    return set()


def undeclared_expressions(commands):
    names = {c['params']['name'] for c in commands
             if c['command'] == 'parameters.add'}
    errors = []
    for command in commands:
        for field in EXPRESSION_FIELDS.get(command['command'], ()):
            unknown = expression_names(command['params'].get(field)) - names - {'sqrt'}
            if unknown:
                errors.append((command['params'].get('name'), field, sorted(unknown)))
    return errors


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
            templates = [Template.parse(t['pattern'], choices={k: v['values'] for k, v in manifest['parameters'].items() if v['type'] == 'choice'}, parameters=manifest['parameters'])
                         for t in manifest['template']]
            for line in [l.split('#')[0].strip() for l in (self.gen.dir / 'codes.txt').read_text().splitlines()]:
                if not line or line.startswith('!'):
                    continue
                if self.gen.module('bushing').parse(line).design_name != path.parent.name:
                    continue
                with self.subTest(code=line):
                    self.assertEqual(sum(t.match(line) is not None for t in templates), 1)

    def test_ci_reported_sizes_have_complete_insertion_routes(self):
        import csv
        design = self.gen.dir / 'parametric' / 'straight'
        manifest = tomllib.loads((design / 'generator.toml').read_text())
        templates = [Template.parse(t['pattern'],
                                    choices={k: v['values'] for k, v in manifest['parameters'].items() if v['type'] == 'choice'}, parameters=manifest['parameters'])
                     for t in manifest['template']]
        commands = json.loads((design / 'straight.recipe.json').read_text())['commands']
        configurations = {c['params']['name'] for c in commands
                          if c['command'] == 'config.row'}
        with (design / 'tables' / 'sizes.csv').open() as stream:
            sizes = {row['key']: row for row in csv.DictReader(stream)}
        module = self.gen.module('bushing')
        samples = {row.code for row in self.gen.codes() if row.valid}
        checked = 0
        # Page 375 lists all four sizes; only LMU/LMUW/LMUM/LMUWM
        # extend beyond shaft size 30. Exercise every grease option too.
        for typ, record in module.TYPES.items():
            for size in (13, 16, 25, 35):
                if size > int(record['max_size']):
                    continue
                for grease in ('', 'L', 'G', 'H'):
                    code = typ + str(size) + grease
                    with self.subTest(code=code):
                        part = self.gen.parse(code)
                        # Unsuffixed LMU and LMUW codes belong to misumi.lmu.linear-bushing.
                        plain = typ in ('LMU', 'LMUW') and not grease
                        fields = next((m for m in (t.match(code) for t in templates) if m), None)
                        if plain:
                            self.assertIsNone(fields)
                            checked += 1
                            continue
                        self.assertIsNotNone(fields)
                        self.assertEqual(fields.get('part_type', fields.get('plain_type')), typ)
                        self.assertEqual(str(fields['size']), str(size))
                        self.assertEqual(part.size, record['shape'] + str(size))
                        self.assertIn(code, samples)
                        self.assertIn(part.size, configurations)
                        self.assertIn(part.size, manifest['rows'])
                        self.assertEqual(sizes[part.size]['shaft_d'], str(size))
                        self.assertEqual(sizes[part.size]['source'], 'S1')
                        self.assertEqual(sizes[part.size]['page'], '375')
                    checked += 1
        self.assertEqual(checked, 220)

    def test_package_size_and_entry_modules(self):
        # The host package limit applies to the inserted SolidCraft package.
        # Cited source inventories and public proofs live outside that package.
        for path in (self.gen.dir / 'parametric').rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                self.assertLess(path.stat().st_size, 200 * 1024, path.name)
        manifest = tomllib.loads((self.gen.dir / 'generator.toml').read_text())
        for entry in manifest['entry'].values():
            module = entry.split(':')[0]
            self.assertTrue((self.gen.dir / 'src' / (module + '.py')).is_file(), module)

    def test_check_entry_imports_native_measurement_at_top_level(self):
        manifest = tomllib.loads((self.gen.dir / 'generator.toml').read_text())
        module = manifest['entry']['check'].split(':')[0]
        tree = ast.parse((self.gen.dir / 'src' / (module + '.py')).read_text())
        imports = [node for node in tree.body if isinstance(node, ast.ImportFrom)
                   and node.module == 'runtime.check']
        self.assertTrue(any(alias.name == 'run_measure'
                            for node in imports for alias in node.names))

    def test_table_names_and_mutating_string_chains(self):
        for path in self.gen.dir.glob('parametric/*/tables/*.csv'):
            self.assertRegex(path.stem, r'^[A-Za-z0-9_]+$')
        for path in self.gen.dir.glob('parametric/*/generator.rhai'):
            clean = rhai_depth._strip(path.read_text())
            self.assertIsNone(re.search(
                r'\.(?:trim|make_upper|pad|truncate)\s*\([^)]*\)\s*\.', clean))

    def test_later_chapter_types_have_cited_refusals(self):
        module = self.gen.module('bushing')
        sources = {row['id']: row for row in tomllib.loads(
            (self.gen.dir / 'sources.toml').read_text())['source']}
        samples = [l.split('#')[0].strip() for l in (self.gen.dir / 'codes.txt').read_text().splitlines()]
        inventory = module.read('out_of_scope_types')
        self.assertEqual(len(inventory), len({row['key'] for row in inventory}))
        for row in inventory:
            with self.subTest(part_type=row['key']):
                source = sources[row['source']]
                self.assertIn('2019_US_', source['url'])
                first, last = map(int, source['pages'].split('–'))
                self.assertLessEqual(first, int(row['page']))
                self.assertLessEqual(int(row['page']), last)
                self.assertEqual(row['status'], 'not_modelled')
                self.assertIn('!' + row['key'] + '12', samples)
                with self.assertRaisesRegex(ValueError, '^valid type, not modeled$'):
                    module.parse(row['key'] + '12')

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
            self.assertEqual(undeclared_expressions(commands), [])
            configured = next(c['params'] for c in commands
                              if c['command'] == 'config.configure')
            self.assertLessEqual(set(configured['params']), set(names))
            features = {c['params']['name'] for c in commands
                        if c['command'].startswith('solid.')}
            self.assertLessEqual(set(configured['features']), features)

    def test_coordinate_expression_audit_detects_unknown_parameters(self):
        commands = [
            {'command': 'parameters.add', 'params': {'name': 'length'}},
            {'command': 'solid.cylinder', 'params': {
                'name': 'LastEndLand', 'height': 'length/2',
                'diameter': 12, 'base': ['length-missing_land', 0, 0]}},
        ]
        self.assertEqual(undeclared_expressions(commands),
                         [('LastEndLand', 'base', ['missing_land'])])
        commands[1]['params']['base'][0] = 'length/2'
        self.assertEqual(undeclared_expressions(commands), [])

    def test_reader_identifiers_and_table_cell_limits(self):
        import csv
        reserved = set('thread fn let const import export private static shared go spawn '
                       'sync async await yield package super module default void null case '
                       'public protected new use with is var match goto exit print debug eval'.split())
        for path in self.gen.dir.glob('parametric/*/generator.rhai'):
            clean = rhai_depth._strip(path.read_text())
            variables = set(re.findall(r'\b(?:let|const|fn|for)\s+(\w+)', clean))
            keys = set(re.findall(r'\b(\w+)\s*:(?!=)', clean))
            self.assertFalse((variables | keys) & reserved)
        for path in self.gen.dir.glob('parametric/*/tables/*.csv'):
            with path.open(newline='') as stream:
                for row in csv.reader(stream):
                    self.assertTrue(all(len(cell) <= 512 for cell in row), path.name)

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
