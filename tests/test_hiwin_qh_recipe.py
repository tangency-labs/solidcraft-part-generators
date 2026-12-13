"""Offline rail topology, finite station capacity and catalogue boundary checks."""
import csv
import importlib.util
import json
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/hiwin/qh/guideway'
PACKAGE = '_qh_recipe_test'
pkg = types.ModuleType(PACKAGE)
pkg.__path__ = [str(GEN / 'src')]
sys.modules[PACKAGE] = pkg

def load(name):
    spec = importlib.util.spec_from_file_location(PACKAGE+'.'+name, GEN/'src'/f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod

catalogue = load('catalogue')
rail = load('rail')
tables = load('tables')


class RailRecipeTests(unittest.TestCase):
    def setUp(self):
        self.commands = json.loads((GEN/'parametric/qh-rail/qh-rail.recipe.json').read_text())['commands']

    def test_every_accepted_length_fits_station_capacity(self):
        cuts = [c['params'] for c in self.commands if c['command'] == 'solid.cylinder']
        self.assertEqual(len(cuts), 134)
        rules = next(c['params']['rules'] for c in self.commands if c['command'] == 'config.rule')
        for size, row in catalogue.RAILS.items():
            pitch, end = float(row['P']), float(row['E'])
            for length in range(100, 4001):
                if (length-2*end) % pitch:
                    continue
                part = rail.parse(f'HGR{size}R{length}C')
                n = int((part.length-2*end)/pitch)+1
                self.assertLessEqual(n, len(cuts)//2)
                stations = [end+i*pitch for i in range(n)]
                self.assertEqual(length-stations[-1], end)
                self.assertGreater(end, float(row['D'])/2)
                for i in (n-1, n):
                    rule = next(r for r in rules if r['id'] == f'Bore{i+1}-gt') if i < 67 else None
                    if rule:
                        self.assertEqual(rule['condition']['operator'], 'ge')
                        self.assertEqual(rule['condition']['expression'], f'2*end_distance+{i}*hole_pitch')
                        self.assertFalse(rule['effect']['value'])

    def test_reader_refuses_unimplemented_features(self):
        for code in ('HGR25R101C', 'HGR25T100C', 'QHR25R100C',
                     'HGR25R100CM', 'HGR25R100C+RC', 'QHH25CAZAC'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, r'p\.\d+'):
                rail.parse(code)

    def test_derived_table_is_reproducible(self):
        with (GEN/'parametric/qh-rail/tables/rails.csv').open(newline='') as stream:
            actual = list(csv.reader(stream))
        self.assertEqual(actual, tables.tables('qh-rail')['rails.csv'])

    def test_all_printed_rail_sections_drive_recipe(self):
        configs = {c['params']['name']: c['params']['values'] for c in self.commands if c['command'] == 'config.row'}
        for size, row in catalogue.RAILS.items():
            for param, label in dict(rail_width='WR', rail_height='HR', bore_d='d', counterbore_d='D', counterbore_depth='h', hole_pitch='P', end_distance='E').items():
                self.assertEqual(configs[size]['param:'+param], row[label])
        # No rounded edges are claimed; installation fillet limits are mating
        # surface requirements, not radii to put on the rail blank.
        self.assertFalse(any(c['command'].endswith('fillet') for c in self.commands))


class RegistrationTests(unittest.TestCase):
    def test_manifest_entry_points_and_preview(self):
        from runtime.registry import Generator
        generator = Generator(GEN)
        self.assertEqual(generator.id, 'hiwin.qh.guideway')
        part = generator.parse(generator.manifest['preview_code'])
        self.assertEqual(part.kind, 'rail')
        self.assertTrue(callable(generator.entry('check')))
        self.assertTrue(generator.module(generator.manifest['entry']['shots']).views(part))
        self.assertTrue(generator.matches(part.code))
        self.assertTrue(generator.manifest['guarantee']['not_guaranteed'])

    def test_registered_citation_metadata(self):
        import tomllib
        sources = tomllib.loads((GEN/'sources.toml').read_text())
        ids = {row['id'] for row in sources['source']}
        for dimension in sources['dimension']:
            self.assertEqual(dimension['status'], 'published')
            self.assertTrue(dimension['item'])
            self.assertIsInstance(dimension['source'], list)
            self.assertTrue(set(dimension['source']) <= ids)
        for path in (GEN/'data').glob('*.csv'):
            with path.open(newline='') as stream:
                for row in csv.DictReader(stream):
                    self.assertEqual(row['status'], 'published')
                    self.assertIn(row['source'], ids)
                    self.assertTrue(row['page'])
