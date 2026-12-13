"""Offline recipe coverage; host execution remains a CI check."""
import csv
import json
from pathlib import Path
import unittest
import tomllib

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/qe/guideway'


class RecipeDispatch(unittest.TestCase):
    def test_block_manifest_covers_recipe_rows(self):
        folder = ROOT/'parametric/qe-guideway'
        manifest = tomllib.loads((folder/'generator.toml').read_text())
        commands = json.loads((folder/'qe-guideway.recipe.json').read_text())['commands']
        rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
        self.assertEqual(set(manifest['rows']), rows)
        self.assertEqual(len(rows), 120)
        self.assertTrue(all(r['status'] == 'needs_review' for r in manifest['rows'].values()))

    def test_rail_capacity_and_counterbore_fit(self):
        folder = ROOT/'parametric/qe-rail'
        commands = json.loads((folder/'qe-rail.recipe.json').read_text())['commands']
        cylinders = [c['params'] for c in commands if c['command'] == 'solid.cylinder']
        self.assertEqual(len(cylinders), 134)
        with (ROOT/'data/blocks.csv').open() as stream:
            data = list(csv.DictReader(stream))
        for row in data:
            pitch, end = float(row['P']), float(row['E'])
            width, depth = float(row['WR']), float(row['HR'])
            self.assertLess(float(row['D']), width)
            self.assertLess(float(row['d']), float(row['D']))
            self.assertLess(float(row['h']), depth)
            for length in (100, 1000, 4000):
                intervals = int((length-2*end)/pitch)
                self.assertLessEqual(intervals+1, 67)
                margin = (length-intervals*pitch)/2
                self.assertGreaterEqual(margin, end)
                self.assertLess(margin, end+pitch/2+1e-8)
                self.assertGreater(margin, float(row['D'])/2)

    def test_no_fillets_to_overrun_edges(self):
        for recipe in (ROOT/'parametric').glob('*/*.recipe.json'):
            commands = json.loads(recipe.read_text())['commands']
            self.assertFalse(any('fillet' in c['command'] for c in commands))
