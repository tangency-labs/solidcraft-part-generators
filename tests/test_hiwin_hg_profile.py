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
        self.assertLess(recipe.stat().st_size, 190_000)
        commands = json.loads(recipe.read_text())['commands']
        sections = [c['params'] for c in commands if c['command'] == 'sketch.line' and 'rail_width' in str(c)]
        self.assertEqual(len(sections), 1)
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
                radius = (b['hole_d'] if b['hole'] == 'through' else float(b['M'][1:]))/2
                # A blind bore can overlap laterally while ending above the roof.
                bore_bottom = b['H']-b['M_depth']
                self.assertTrue(bore_bottom > max(z for y, z in channel) or
                                b['B']/2-radius > max(y for y, z in channel),
                                f'{part.code}: mounting bore intersects channel')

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

    def test_all_rail_bores_follow_the_target_profile(self):
        commands = json.loads((BASE/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())['commands']
        bodies = {}
        count = 0
        for i, command in enumerate(commands):
            p = command['params']
            if command['command'] == 'solid.extrude' and p.get('body_name', '').endswith('_Rail'):
                bodies[p['body_name']] = i
                self.assertEqual(p['operation'], 'new')
                self.assertEqual(p['sketch'], 'c3_RailProfile')
            if command['command'] in ('solid.hole', 'solid.cylinder') and '_RailHole' in p['name']:
                count += 1
                self.assertLess(bodies[p['targets'][0]], i)
                self.assertEqual(commands[i+1]['params']['features'], [p['name']])
        self.assertEqual(count, 6)

    def test_real_relief_exit_requires_complete_bore_boundary(self):
        from vendors.hiwin.hg.guideway.src.check import relieved_exit, circular_levels
        edges = json.loads((Path(__file__).parent/'fixtures/hg_relief_real_edges.json').read_text())
        self.assertEqual(len(circular_levels(edges, [20, 0, 0], 6)), 1)
        self.assertAlmostEqual(relieved_exit(edges, [20, 0, 0], 6), 0, places=3)
        truncated = [e for e in edges if e['mid'][1] < 0]
        self.assertIsNone(relieved_exit(truncated, [20, 0, 0], 6))

    def test_flange_slope_endpoints_follow_catalog_vectors(self):
        commands = json.loads((BASE/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())['commands']
        slopes = [c['params']['points'] for c in commands if c['command'] == 'sketch.line' and '0.360967' in str(c)]
        self.assertEqual(len(slopes), 6)
        # S7 p.40 visible vector endpoints, normalized by the front-view spans.
        for points in slopes:
            actual = [[eval(v, {'__builtins__': {}}, dict(block0_width=63,
                       block0_bottom=4.6, block0_top=30, block0_flange_depth=10))
                       for v in point] for point in points[:2]]
            self.assertAlmostEqual(abs(actual[0][0]), (166.8063-132.1059)/96.1332*63, delta=.001)
            self.assertAlmostEqual(actual[0][1], 4.6+(325.8056-323.1528)/41.8862*25.4, delta=.001)
            self.assertAlmostEqual(abs(actual[1][0]), (170.8033-132.1059)/96.1332*63, delta=.001)
            self.assertAlmostEqual(actual[1][1], 4.6+(325.8056-308.2358)/41.8862*25.4, delta=.001)
            # The lower chamfer must reach the drawn foot, not 0.77 W/2.
            foot = [eval(v, {'__builtins__': {}}, dict(block0_width=63,
                    block0_bottom=4.6)) for v in points[-1]]
            self.assertAlmostEqual(abs(foot[0]), (163.4733-132.1059)/96.1332*63, delta=.001)
            self.assertEqual(foot[1], 4.6)
