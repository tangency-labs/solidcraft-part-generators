"""CG reader package contracts; actual Rhai execution requires CI."""
import csv
import importlib.util
import io
from pathlib import Path
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/hiwin/cg/guideway'
PACKAGE = GEN / 'parametric/cg-guideway'


def table_hook():
    spec = importlib.util.spec_from_file_location('cg_design_tables', GEN / 'src/tables.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CGDesignTables(unittest.TestCase):
    def test_tables_are_exactly_generated_from_cited_rows(self):
        tables = table_hook().tables('cg-guideway')
        self.assertEqual(set(tables), {p.name for p in (PACKAGE / 'tables').glob('*.csv')})
        for filename, rows in tables.items():
            with self.subTest(table=filename):
                text = io.StringIO()
                csv.writer(text, lineterminator='\n').writerows(rows)
                self.assertEqual((PACKAGE / 'tables' / filename).read_text(), text.getvalue())
                self.assertIn('source', rows[0])
                self.assertIn('page', rows[0])
                self.assertTrue(all(len(cell) <= 512 for row in rows for cell in row))

    def test_wrong_design_is_rejected(self):
        with self.assertRaises(ValueError):
            table_hook().tables('unknown')

    def test_configuration_inventory_and_source_identity(self):
        with (PACKAGE / 'generator.toml').open('rb') as stream:
            manifest = tomllib.load(stream)
        with (GEN / 'data/blocks.csv').open() as stream:
            blocks = list(csv.DictReader(stream))
        with (GEN / 'data/lengths.csv').open() as stream:
            lengths = list(csv.DictReader(stream))
        expected = set()
        for row in lengths:
            count = int((float(row['max_length'])-2*float(row['E']))//float(row['P']))+1
            expected.update(f"CGR{row['size']}{mount}" for mount in ('R', 'T'))
        self.assertEqual(set(manifest['rows']), expected)
        for row in manifest['rows'].values():
            self.assertEqual(row['status'], 'needs_review')
            self.assertEqual(row['source'], 'S' + row['page'])

    def test_reader_preserves_round_trip_code_and_no_empty_sentinel(self):
        reader = (PACKAGE / 'generator.rhai').read_text()
        self.assertIn('#{ code: parameters.order_code }', reader)
        self.assertIn('configuration: configuration.to_string()', reader)
        for parameter in ('rail_length', 'block_count', 'rail_mounting', 'preload_code',
                          'accuracy_code', 'matched_set', 'protection'):
            self.assertIn(parameter + ':', reader)
        self.assertIn('"NONE"', reader)
        self.assertNotIn('"catalogue"', reader)


class CGBlockRecipe(unittest.TestCase):
    def test_every_block_row_uses_its_own_printed_dimensions(self):
        import json
        package = GEN / 'parametric/cg-block'
        commands = json.loads((package / 'cg-block.recipe.json').read_text())['commands']
        configs = {c['params']['name']: c['params']['values'] for c in commands
                   if c['command'] == 'config.row'}
        with (GEN / 'data/blocks.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(set(configs), {r['model'] for r in rows})
        for row in rows:
            with self.subTest(model=row['model']):
                actual = configs[row['model']]
                for name, label in [('block_width', 'W'), ('block_length', 'L'),
                                    ('assembly_height', 'H'), ('bottom_height', 'H1'),
                                    ('hole_span_x', 'B'), ('hole_span_y', 'C'),
                                    ('hole_d', 'M'), ('rail_width', 'WR'), ('rail_height', 'HR')]:
                    self.assertEqual(actual['param:'+name], row[label])
                self.assertEqual(actual['suppress:MountingHole5'], not bool(row['C1']))
                self.assertEqual(actual['suppress:MountingHole6'], not bool(row['C1']))
                depth = float(actual['param:hole_depth'])
                self.assertGreater(depth, 0)
                self.assertLessEqual(depth, float(row['H'])-float(row['H1']))
                if row['l']:
                    self.assertEqual(depth, float(row['l']))
        # No rounds are specified: a fit test must not invent a fillet radius.
        self.assertFalse(any('fillet' in c['command'] for c in commands))

    def test_block_recipe_has_no_undeclared_reader_parameters(self):
        import json
        commands = json.loads((GEN / 'parametric/cg-block/cg-block.recipe.json').read_text())['commands']
        declared = {c['params']['name'] for c in commands if c['command'] == 'parameters.add'}
        self.assertTrue({'order_code', 'part_kind', 'rail_length', 'block_count',
                         'rail_mounting', 'preload_code', 'accuracy_code', 'matched_set',
                         'protection'} <= declared)
        self.assertFalse({'m', 'mm', 'in', 'deg'} & declared)
        reader = (GEN / 'parametric/cg-block/generator.rhai').read_text()
        self.assertIn('= kind != "block";', reader)
        self.assertIn('DD end geometry is not implemented', reader)
        self.assertEqual(table_hook().tables('cg-block'), table_hook().tables('cg-guideway'))


class CGRailRecipe(unittest.TestCase):
    def test_every_standard_length_has_exact_station_suppression(self):
        import json
        commands = json.loads((PACKAGE / 'cg-guideway.recipe.json').read_text())['commands']
        configurations = [c['params'] for c in commands if c['command'] == 'config.row']
        with (GEN / 'data/bottom-rails.csv').open() as stream:
            bottom = {r['size']: r for r in csv.DictReader(stream)}
        with (GEN / 'data/blocks.csv').open() as stream:
            top = {r['model'][3:5]: r for r in csv.DictReader(stream) if r['model'].startswith('CGH') and r['model'].endswith('CA')}
        rules = [r for c in commands if c['command'] == 'config.rule' for r in c['params']['rules']]
        def applies(condition, env):
            kind = condition['type']
            if kind == 'all':
                return all(applies(c, env) for c in condition['conditions'])
            if kind == 'not':
                return not applies(condition['condition'], env)
            value = env[condition['parameter']]
            target = float(condition['expression'])
            return value >= target if condition['operator'] == 'ge' else value == target
        for config in configurations:
            name, values = config['name'], config['values']
            size, mount = name[3:5], name[5]
            count = 1
            row = bottom[size] if mount == 'T' else top[size]
            with self.subTest(configuration=name):
                for param, label in [('rail_width', 'WR'), ('rail_height', 'HR'), ('rail_pitch', 'P'), ('rail_end', 'E')]:
                    self.assertEqual(values['param:'+param], row[label])
                self.assertEqual(float(values['param:rail_length']), (count-1)*float(row['P'])+2*float(row['E']))
                self.assertEqual(values['param:hole_d'], row['thread_d' if mount == 'T' else 'd'])
                self.assertEqual(values['param:hole_depth'], row['depth' if mount == 'T' else 'HR'])
                with (GEN / 'data/lengths.csv').open() as stream:
                    length_row = next(r for r in csv.DictReader(stream) if r['size'] == size)
                maximum = int((float(length_row['max_length'])-2*float(row['E']))//float(row['P']))+1
                for stations in range(1, maximum+1):
                    length = (stations-1)*float(row['P'])+2*float(row['E'])
                    expression = next(c['params']['expression'] for c in commands
                                      if c['command'] == 'parameters.add' and c['params']['name'] == 'station_count')
                    env = {'rail_length': length, 'rail_end': float(row['E']),
                           'rail_pitch': float(row['P'])}
                    station_count = eval(expression, {'__builtins__': {}}, env)
                    env = {'station_count': station_count, 'counter_enabled': int(values['param:counter_enabled'])}
                    active = {}
                    for rule in rules:
                        if applies(rule['condition'], env):
                            feature = rule['effect']['feature']
                            self.assertNotIn(feature, active, 'conflicting suppression rules')
                            active[feature] = rule['effect']['value']
                    for i in range(67):
                        self.assertEqual(active[f'MountingHole{i+1}'], i >= stations)
                        self.assertEqual(active[f'Counterbore{i+1}'], mount == 'T' or i >= stations)
                if mount == 'R':
                    self.assertEqual(values['param:counter_d'], row['D'])
                    self.assertEqual(values['param:counter_depth'], row['h'])
        self.assertFalse(any('fillet' in c['command'] for c in commands))


class CGRegistration(unittest.TestCase):
    def test_registered_designs_have_matching_recipe_rows_and_parameters(self):
        import json
        from runtime import registry
        generator = next(g for g in registry.generators() if g.id == 'hiwin.cg.guideway')
        self.assertEqual(tomllib.loads((GEN / 'generator.toml').read_text())['version'], '0.1.0')
        for directory in (GEN / 'parametric').iterdir():
            manifest = tomllib.loads((directory / 'generator.toml').read_text())
            commands = json.loads((directory / (directory.name+'.recipe.json')).read_text())['commands']
            configs = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
            self.assertEqual(configs, set(manifest['rows']))
            parameters = [c['params']['name'] for c in commands if c['command'] == 'parameters.add']
            self.assertEqual(len(parameters), len(set(parameters)))
            self.assertFalse({'m', 'mm', 'in', 'deg'} & set(parameters))


class CGPackageLimits(unittest.TestCase):
    def test_measurement_import_must_be_available_at_module_scope(self):
        spec = importlib.util.spec_from_file_location('cg_import_audit', GEN / 'src/package_audit.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for source in ('from runtime.check import Rows, run_measure',
                       'from runtime.check import (Rows, run_measure as run_measure)'):
            self.assertEqual(module.check_import_errors(source), [])
        for source in ('# from runtime.check import run_measure',
                       '"from runtime.check import run_measure"',
                       'def check():\n    from runtime.check import run_measure',
                       'if False:\n    from runtime.check import run_measure',
                       'from runtime.check import run_measure as hidden',
                       'from runtime.check import *',
                       'from other.check import run_measure',
                       'from .runtime.check import run_measure',
                       'def broken('):
            with self.subTest(source=source):
                self.assertTrue(module.check_import_errors(source))

    def test_nested_rule_expressions_require_declared_parameters(self):
        spec = importlib.util.spec_from_file_location('cg_rule_audit', GEN / 'src/package_audit.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        command = {'command': 'config.rule', 'params': {'rules': [{
            'condition': {'type': 'not', 'condition': {'type': 'all', 'conditions': [
                {'type': 'parameter', 'parameter': 'station_count',
                 'expression': 'missing_pitch + rail_pitch'}]}},
            'effect': {'type': 'drive_suppression', 'feature': 'Hole', 'value': True}}]}}
        expressions = list(module.configuration_expressions(command))
        self.assertEqual(expressions, ['missing_pitch + rail_pitch'])
        self.assertTrue(module.expression_errors(expressions[0], {'rail_pitch'}))
        self.assertEqual(module.expression_errors('rail_pitch * 2', {'rail_pitch'}), [])
        self.assertEqual(module.expression_errors('rail_pitch + 1e-6', {'rail_pitch'}), [])

    def test_package_limits(self):
        spec = importlib.util.spec_from_file_location('cg_package_audit', GEN / 'src/package_audit.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.audit(), [])


class CGReaderParserTraps(unittest.TestCase):
    def test_mutators_require_standalone_statements(self):
        spec = importlib.util.spec_from_file_location('cg_parser_audit', GEN / 'src/package_audit.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for source in ('let code = input.to_upper().trim();',
                       'let code = input.trim();', 'code.trim().to_upper();'):
            with self.subTest(source=source):
                self.assertTrue(module.reader_errors(source))
        self.assertEqual(module.reader_errors('let code = input.to_upper();\ncode.trim();'), [])
        self.assertEqual(module.reader_errors('// input.trim().x();\nlet s = "input.trim()";'), [])

    def test_reserved_declarations_and_map_keys(self):
        spec = importlib.util.spec_from_file_location('cg_keyword_audit', GEN / 'src/package_audit.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for source in ('let thread = 1;', '#{ default: 1 }', 'fn eval() {}'):
            self.assertTrue(module.reader_errors(source))
        self.assertEqual(module.reader_errors('#{ thread_d: 1 }'), [])


class CGFlangeSpans(unittest.TestCase):
    def test_outer_holes_use_printed_t1_without_shortening_center_holes(self):
        """S148 T1 is a flange span, not the full block envelope height."""
        import json
        commands = json.loads((GEN / 'parametric/cg-block/cg-block.recipe.json').read_text())['commands']
        configs = {c['params']['name']: c['params']['values'] for c in commands
                   if c['command'] == 'config.row'}
        holes = {c['params']['name']: c['params'] for c in commands
                 if c['command'] == 'solid.cylinder'}
        with (GEN / 'data/blocks.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            values = configs[row['model']]
            with self.subTest(model=row['model']):
                outer = float(values['param:outer_hole_depth'])
                if row['T1']:
                    self.assertEqual(outer, float(row['T1']))
                    self.assertLess(outer, float(values['param:hole_depth']))
                    # Center holes reach the clearance; they are not flange holes.
                    self.assertEqual(float(values['param:hole_depth']),
                                     float(row['H'])-float(row['H1']))
                else:
                    self.assertEqual(outer, float(values['param:hole_depth']))
                self.assertGreater(outer, 0)
                self.assertLessEqual(outer, float(row['H'])-float(row['H1']))
        for i in range(1, 7):
            depth = 'outer_hole_depth' if i <= 4 else 'hole_depth'
            self.assertEqual(holes[f'MountingHole{i}']['height'], depth)
            self.assertEqual(holes[f'MountingHole{i}']['base'][2], 'assembly_height-'+depth)


class CGReaderDepth(unittest.TestCase):
    def guard(self):
        spec = importlib.util.spec_from_file_location('cg_depth', GEN / 'src/reader_depth.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_all_reader_functions_fit_ci_budget(self):
        for path in (GEN / 'parametric').glob('*/generator.rhai'):
            for name, depth, _ in self.guard().budgets(path.read_text()):
                with self.subTest(design=path.parent.name, function=name):
                    self.assertLessEqual(depth, 10)

    def test_guard_counts_loop_calls_indexes_and_else_chains(self):
        guard = self.guard()
        simple = 'fn f() { while ready { advance(); } }'
        nested = 'fn f() { while pos < tail.len() && digits.contains(tail.sub_string(pos, 1)) { advance(); } }'
        self.assertGreater(guard.measure(nested), guard.measure(simple))
        self.assertGreater(guard.measure('fn f() { use_value(a[b[c[d]]]); }'), 10)
        self.assertGreater(guard.measure('if a {} else if b {} else if c {} else {}'),
                           guard.measure('if a {}'))
        self.assertEqual(guard.budgets('fn f() { let text = "{[()] }"; // }\n }')[0][1], 0)
