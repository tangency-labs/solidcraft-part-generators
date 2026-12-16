"""Rail appearance measurements preserve every printed rail envelope."""
import csv
import importlib
import json
from pathlib import Path
import unittest

BASE = Path(__file__).resolve().parents[1] / 'vendors/hiwin/hg/guideway'
profile = importlib.import_module('vendors.hiwin.hg.guideway.src.profile')


class RailProfileTests(unittest.TestCase):
    def test_every_size_preserves_printed_envelope(self):
        with (BASE / 'data/rails.csv').open() as stream:
            for row in csv.DictReader(stream):
                width, height = float(row['WR']), float(row['HR'])
                points = profile.rail_points(width, height)
                self.assertAlmostEqual(min(p[0] for p in points), -width/2)
                self.assertAlmostEqual(max(p[0] for p in points), width/2)
                self.assertAlmostEqual(min(p[1] for p in points), 0)
                self.assertAlmostEqual(max(p[1] for p in points), height)
                self.assertGreater(len(points), 30)

    def test_recipe_points_follow_measurements_for_every_size(self):
        recipe = BASE / 'parametric/hg-guideway/hg-guideway.recipe.json'
        self.assertLess(recipe.stat().st_size, 200 * 1024)
        commands = json.loads(recipe.read_text())['commands']
        sections = [c['params'] for c in commands if c['command'] == 'sketch.line']
        self.assertEqual(len(sections), 6)
        with (BASE / 'data/rails.csv').open() as stream:
            for row in csv.DictReader(stream):
                width, height = float(row['WR']), float(row['HR'])
                expected = profile.rail_points(width, height)
                for section in sections:
                    self.assertTrue(section['closed'])
                    actual = [tuple(eval(v, {'__builtins__': {}},
                                         dict(rail_width=width, rail_height=height))
                                    for v in p) for p in section['points']]
                    self.assertEqual(len(actual), len(expected))
                    for a, e in zip(actual, expected):
                        for x, y in zip(a, e):
                            self.assertAlmostEqual(x, y, places=6)
