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
        expected = {r['model'] for r in blocks} | {
            f'CGR{size}{mounting}' for size in (15, 20, 25, 30, 35, 45)
            for mounting in ('R', 'T')}
        self.assertEqual(set(manifest['rows']), expected)
        for row in manifest['rows'].values():
            self.assertEqual(row['status'], 'needs_review')
            self.assertEqual(row['source'], 'CG' + row['page'])
        for block in blocks:
            self.assertEqual(manifest['rows'][block['model']]['page'], block['page'])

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
        self.assertIn('if kind != "block"', reader)
        self.assertIn('DD end geometry is not implemented', reader)
        self.assertEqual(table_hook().tables('cg-block'), table_hook().tables('cg-guideway'))
