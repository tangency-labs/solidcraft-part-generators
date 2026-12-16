"""Appearance profile recipe and source-data contracts."""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/eg/guideway'


class ProfileTests(unittest.TestCase):
    def test_cited_points_and_recipe_expressions(self):
        with (ROOT / 'data/profile.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual({r['outline'] for r in rows}, {'rail', 'channel'})
        for r in rows:
            self.assertEqual(r['source'], 'S15')
            self.assertEqual(r['page'], '58')
            self.assertGreater(float(r['uncertainty']), 0)
        path = ROOT / 'parametric/eg-guideway/eg-guideway.recipe.json'
        self.assertLess(path.stat().st_size, 200 * 1024)
        commands = json.loads(path.read_text())['commands']
        lines = [c['params']['points'] for c in commands
                 if c['command'] == 'sketch.line']
        for row in rows:
            expression = f"rail_w*{row['u']}/23"
            self.assertTrue(any(any(p[0] == expression for p in line) for line in lines))

    def test_channel_clears_rail_at_every_size(self):
        from vendors.hiwin.eg.guideway.src.catalogue import RAILS, block_dims
        from vendors.hiwin.eg.guideway.src.proof import recipe_profile
        for size, dims in RAILS.items():
            rail = recipe_profile('RailEnvelopeSketch', dims['WR'], dims['HR'])
            channel = recipe_profile('block1RailChannelSketch', dims['WR'], dims['HR'])
            def width(points, y):
                hits = [a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1])
                        for a, b in zip(points, points[1:])
                        if min(a[1], b[1]) <= y < max(a[1], b[1])]
                return max(hits) if hits else None
            for i in range(1000):
                bottom = block_dims('H', size, 'C', 'A')['H1']
                y = bottom + (dims['HR']-bottom)*i/1000
                rw, cw = width(rail, y), width(channel, y)
                if rw is not None and cw is not None:
                    self.assertGreater(cw-rw, 0, (size, y))
