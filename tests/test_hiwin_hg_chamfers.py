"""Drawn steel corners preserve envelopes and mounting-screw clearance."""
import csv
import json
import unittest
from pathlib import Path
from vendors.hiwin.hg.guideway.src.catalogue import parse

BASE = Path(__file__).resolve().parents[1]/'vendors/hiwin/hg/guideway'


class ChamferTests(unittest.TestCase):
    def test_all_rows_preserve_envelope_and_holes(self):
        recipe = BASE/'parametric/hg-guideway/hg-guideway.recipe.json'
        self.assertLess(recipe.stat().st_size, 190000)
        commands = json.loads(recipe.read_text())['commands']
        points = next(c['params']['points'] for c in commands
                      if c['command'] == 'sketch.line' and
                      'block0_width*0.031' in str(c))
        bodies = [c for c in commands if c['command'] == 'solid.extrude'
                  and c['params'].get('sketch') == 'HGSteelProfile']
        self.assertEqual(len(bodies), 3)
        self.assertEqual(sum(c['params'].get('sketch') == 'HGFlangeSteelProfile' for c in commands), 3)
        with (BASE/'data/block-details.csv').open() as stream:
            for row in csv.DictReader(stream):
                b = parse(row['key']).block
                env = dict(block0_width=b['W'], block0_bottom=b['H1'], block0_top=b['H'], block0_spacing_b=b['B'])
                p = [[eval(v, {'__builtins__': {}}, env) for v in q] for q in points]
                with self.subTest(code=row['key']):
                    self.assertAlmostEqual(max(q[0] for q in p), b['W']/2)
                    self.assertAlmostEqual(min(q[1] for q in p), b['H1'])
                    self.assertAlmostEqual(max(q[1] for q in p), b['H'])
                    chamfer = p[3][1]-b['H1']
                    self.assertAlmostEqual(chamfer, b['W']*2.069/66.1964)
                    self.assertGreater(b['H']-b['H1']-2*chamfer, 0)
                    radius = (b['hole_d'] if b['hole'] == 'through' else float(b['M'][1:]))/2
                    self.assertGreater(b['W']/2-chamfer-b['B']/2-radius, 0)

    def test_top_recess_preserves_mounting_lands(self):
        commands = json.loads((BASE/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())['commands']
        points = next(c['params']['points'] for c in commands
                      if c['command'] == 'sketch.line' and
                      'block0_width*0.031' in str(c))
        with (BASE/'data/block-details.csv').open() as stream:
            for row in csv.DictReader(stream):
                b = parse(row['key']).block
                if row['key'].startswith('HGW'):
                    continue
                with self.subTest(code=row['key']):
                    env = dict(block0_width=b['W'], block0_bottom=b['H1'], block0_top=b['H'], block0_spacing_b=b['B'])
                    p = [[eval(v, {'__builtins__': {}}, env) for v in q] for q in points]
                    self.assertEqual(len(p), 16)
                    radius = float(b['M'][1:])/2
                    self.assertGreater(b['B']/2-radius, p[6][0])
                    self.assertGreater(p[7][1], b['H1']+parse(row['key']).rail['HR']+.3)
                    self.assertAlmostEqual(p[6][1]-p[7][1], b['W']/96)

    def test_measured_corners_have_reading_accuracy(self):
        with (BASE/'data/profile.csv').open() as stream:
            rows = [r for r in csv.DictReader(stream) if r['outline'].startswith('block-')]
        self.assertEqual({int(r['page']) for r in rows}, {38, 39, 40, 41, 42})
        for row in rows:
            self.assertEqual(row['status'], 'drawn-only')
            self.assertEqual(row['source'], 'S7')
            self.assertGreater(float(row['uncertainty']), 0)
