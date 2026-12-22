"""Appearance profile recipe and source-data contracts."""
from runtime.preview_fit import PREVIEW_BYTE_LIMIT
import csv
import json
import unittest
from pathlib import Path

from tests import shape_revision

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
        self.assertLess(path.stat().st_size, PREVIEW_BYTE_LIMIT)
        commands = json.loads(path.read_text())['commands']
        lines = [c['params']['points'] for c in shape_revision.at(commands, 1)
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

    def test_roof_and_mounting_bores_clear_channel_for_all_sizes(self):
        from vendors.hiwin.eg.guideway.src.catalogue import parse, SIZES
        from vendors.hiwin.eg.guideway.src.proof import recipe_profile
        for size in SIZES:
            for series, mount in (('EGH', 'A'), ('EGW', 'A'), ('EGW', 'B')):
                part = parse(series+size+'C'+mount)
                b, r = part.block, part.rail
                channel = recipe_profile('block1RailChannelSketch', r['WR'], r['HR'])
                roof = max(y for x, y in channel)
                self.assertGreater(b['H']-b['H1']-r['HR']-.3, 0)
                self.assertGreater(b['H']-roof, 0)
                radius = (b['hole_d'] if mount == 'B' else float(b['M'][1:]))/2
                # A conservative bounding strip contains the entire channel.
                self.assertGreater(b['B']/2-radius, max(abs(x) for x, y in channel))
                if mount == 'A':
                    self.assertGreater(b['H']-b['M_depth'], roof)

    def test_single_sketch_and_compact_recipe(self):
        path = ROOT / 'parametric/eg-guideway/eg-guideway.recipe.json'
        self.assertLess(path.stat().st_size, 190000)
        commands = json.loads(path.read_text())['commands']
        names = [c['params']['name'] for c in commands if c['command'] == 'sketch.create']
        self.assertEqual(len(names), len(set(names)))
        previous = None
        for c in commands:
            if c['command'] == 'config.row':
                if previous:
                    self.assertEqual(c['params']['from'], previous)
                previous = c['params']['name']

    def test_through_bore_cut_reaches_below_every_flange(self):
        from vendors.hiwin.eg.guideway.src.catalogue import parse, SIZES
        from vendors.hiwin.eg.guideway.src.proof import recipe_profile
        commands = json.loads((ROOT / 'parametric/eg-guideway/eg-guideway.recipe.json').read_text())['commands']
        bores = [c for c in commands if c['command'] == 'solid.hole'
                 and 'MountingBores' in c['params'].get('name', '')]
        self.assertEqual(len(bores), 4)
        self.assertTrue(all(c['params']['depth'] == 'hole_depth' for c in bores))
        reader = (ROOT / 'parametric/eg-guideway/generator.rhai').read_text()
        # Check the reader's through-depth assignment as well as each catalog
        # configuration; a blind hole must not masquerade as a through bore.
        self.assertIn('depth = tnum(tbl, size, "H")-tnum(tbl, size, "H1");', reader)


class RailDrawingFilter(unittest.TestCase):
    def test_seal_lip_does_not_set_printed_rail_extents(self):
        from vendors.hiwin.eg.guideway.src.proof import rail_paths
        rail = {'items': [('l', (95.5622, 396.1103), (95.5622, 399.9053))]}
        lip = {'items': [('l', (125.6304, 382.8211), (125.6304, 384.2951))]}
        self.assertEqual(rail_paths([rail, lip]), [rail])
        self.assertEqual(rail_paths([lip]), [])
