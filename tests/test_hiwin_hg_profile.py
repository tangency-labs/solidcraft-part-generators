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
        sections = [c['params'] for c in commands if c['command'] == 'sketch.line' and 'rail_width' in str(c)]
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

    def test_channel_clearance_roof_and_mounting_screws(self):
        import math
        from vendors.hiwin.hg.guideway.src.catalogue import parse, DATA
        from runtime.table import read_csv

        def distance(p, a, b):
            d = [b[i]-a[i] for i in (0, 1)]
            t = max(0, min(1, sum((p[i]-a[i])*d[i] for i in (0, 1)) /
                           sum(x*x for x in d)))
            return math.dist(p, [a[i]+t*d[i] for i in (0, 1)])

        for row in read_csv(DATA/'block-details.csv'):
            part = parse(row['key'])
            b, r = part.block, part.rail
            rail = profile.rail_points(r['WR'], r['HR'])
            channel = profile.channel_points(r['WR'], r['HR'])
            with self.subTest(code=part.code):
                # Segment-to-segment distance in 2D is attained at an endpoint
                # for these nonintersecting polygons; sample interiors as well.
                for a, c in zip(rail, rail[1:]+rail[:1]):
                    for j in range(5):
                        p = [a[k]+(c[k]-a[k])*j/4 for k in (0, 1)]
                        self.assertGreaterEqual(min(distance(p, d, e) for d, e in
                            zip(channel, channel[1:]+channel[:1])), .3-1e-9)
                self.assertGreater(b['H']-b['H1']-r['HR']-.3, 0)
                self.assertAlmostEqual(max(z for y, z in channel), r['HR']+.3, places=5)
                # Conservative whole-bore lateral separation, covering its depth.
                radius = b.get('thread_size', 0)/2
                self.assertGreater(b['B']/2-radius, max(y for y, z in channel))

    def test_channel_recipe_evaluates_to_independent_offset(self):
        import math
        recipe = json.loads((BASE/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())
        commands = recipe['commands']
        channel = next(c['params']['points'] for c in commands
                       if c['command'] == 'sketch.line' and 'hg_w' in str(c))
        with (BASE/'data/rails.csv').open() as stream:
            for row in csv.DictReader(stream):
                width, height = float(row['WR']), float(row['HR'])
                actual = [tuple(eval(v.replace('^', '**'), {'__builtins__': {}},
                                dict(hg_w=width, hg_h=height, sqrt=math.sqrt)) for v in p)
                          for p in channel]
                for a, e in zip(actual, profile.channel_points(width, height)):
                    for x, y in zip(a, e):
                        self.assertAlmostEqual(x, y, places=7)
