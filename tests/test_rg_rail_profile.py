"""The measured rail sketch retains printed envelopes for every catalog row."""
import csv
import json
from pathlib import Path
import unittest
from vendors.hiwin.rg.guideway.src.catalogue import RAILS

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/rg/guideway'


class RailProfile(unittest.TestCase):
    def test_all_rail_recipes_share_cited_profile(self):
        with (ROOT/'data/profile.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        right = [(float(r['u']), float(r['w'])) for r in rows]
        expected = right + [(-u, w) for u, w in reversed(right[1:])]
        for path in (ROOT/'parametric').glob('*/*.recipe.json'):
            self.assertLess(path.stat().st_size, 200*1024)
            commands = json.loads(path.read_text())['commands']
            sections = [i for i, c in enumerate(commands) if c['command'] == 'sketch.create'
                        and c['params']['name'] == 'Rail measured section']
            for i in sections:
                self.assertEqual(commands[i+3]['command'], 'solid.extrude')
                expr = commands[i+1]['params']['points']
                for size, spec in RAILS.items():
                    env = dict(rail_width=spec['WR'], rail_height=spec['HR'])
                    points = [[eval(q, {'__builtins__': {}}, env) for q in p] for p in expr]
                    self.assertEqual(len(points), len(expected))
                    for p, ref in zip(points, expected):
                        self.assertAlmostEqual(p[0], ref[0]*spec['WR']/23)
                        self.assertAlmostEqual(p[1], ref[1]*spec['HR']/23.6)
                    self.assertAlmostEqual(max(p[0] for p in points)-min(p[0] for p in points), spec['WR'])
                    self.assertAlmostEqual(max(p[1] for p in points), spec['HR'])
                    self.assertAlmostEqual(min(p[1] for p in points), 0)
        self.assertTrue(all(r['source'] == 'S17' and float(r['uncertainty']) > 0 for r in rows))
