"""CG reader package contracts; actual Rhai execution requires CI."""
import csv
import importlib.util
import io
import json
import re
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

    def test_reader_preserves_round_trip_code_and_no_empty_sentinel(self):
        for design in ('cg-guideway', 'cg-block', 'cg-assembly'):
            with self.subTest(design=design):
                reader = (GEN / 'parametric' / design / 'generator.rhai').read_text()
                self.assertIn('#{ code: parameters.order_code }', reader)
                self.assertIn('configuration: configuration.to_string()', reader)
                for key in ('order_code', 'part_kind', 'rail_mounting', 'preload_code',
                            'accuracy_code', 'matched_set', 'protection'):
                    self.assertIn(key + ':', reader)
                self.assertIn('"NONE"', reader)
                self.assertNotIn('"catalogue"', reader)

    def test_each_reader_passes_only_declared_parameters(self):
        for design in ('cg-guideway', 'cg-block', 'cg-assembly'):
            with self.subTest(design=design):
                folder = GEN / 'parametric' / design
                commands = json.loads((folder / f'{design}.recipe.json').read_text())['commands']
                declared = {c['params']['name'] for c in commands
                            if c['command'] == 'parameters.add'}
                reader = (folder / 'generator.rhai').read_text()
                passed = set(re.findall(r'params\.(\w+) =', reader))
                entry = reader[reader.index('fn resolve(fields)'):]
                used = passed if design == 'cg-assembly' else passed & set(
                    re.findall(r'params\.(\w+)', entry))
                if design == 'cg-guideway':
                    used = set(re.findall(r'params\.(\w+) =', reader[reader.index('fn station_parameters'):
                                                                      reader.index('fn answer')]))
                self.assertTrue(used)
                self.assertLessEqual(used, declared)
                self.assertFalse({'m', 'mm', 'in', 'deg'} & declared)
                self.assertLessEqual(len(declared), 64)

    def test_shared_tables_and_one_reader_per_kind(self):
        hook = table_hook()
        self.assertEqual(hook.tables('cg-block'), hook.tables('cg-guideway'))
        self.assertEqual(hook.tables('cg-assembly'), hook.tables('cg-guideway'))

class CGRegistration(unittest.TestCase):
    def test_registered_designs_have_matching_recipe_rows_and_parameters(self):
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
