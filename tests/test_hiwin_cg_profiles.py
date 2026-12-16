"""Appearance profile clearance and recipe size, without building geometry."""
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/hiwin/cg/guideway'
spec = importlib.util.spec_from_file_location('cg_profile_recipe', GEN / 'src/recipe.py')
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)


class Profiles(unittest.TestCase):
    def test_clearance(self):
        for model, row in recipe.blocks().items():
            values = dict(rail_width=float(row['WR']), rail_height=float(row['HR']),
                          bottom_height=float(row['H1']), profile_side_clearance=1.1,
                          profile_top_clearance=.2)
            def points(kind):
                return [(eval(x, {'__builtins__': {}}, values),
                         eval(z, {'__builtins__': {}}, values))
                        for x, z in recipe.profile_points(kind)]
            rail, channel = points('rail'), points('channel')
            def width(poly, z):
                hits = [a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1])
                        for a, b in zip(poly, poly[1:])
                        if min(a[1], b[1]) <= z <= max(a[1], b[1]) and a[1] != b[1]]
                return max(hits) if hits else None
            # Piecewise linear separation reaches its minimum at a vertex level.
            levels = {z for _, z in rail+channel if values['bottom_height'] <= z <= values['rail_height']}
            for z in levels:
                a, b = width(rail, z), width(channel, z)
                if a is not None and b is not None:
                    self.assertGreater(b-a, 0, (model, z))
            self.assertGreater(max(z for _, z in channel), values['rail_height'])

    def test_recipe_json_budget(self):
        for design in recipe.DESIGNS:
            text = recipe.recipe_text(design)
            json.loads(text)
            self.assertLess(len(text.encode()), 200*1024)
