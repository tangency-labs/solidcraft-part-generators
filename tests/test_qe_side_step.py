"""Side-step probes must never substitute a mounting-hole floor."""
import csv
import json
from qe_recipe import commands as recipe_commands
from pathlib import Path
import unittest
from vendors.hiwin.qe.guideway.src.check import block_step_measurements, evaluate
from vendors.hiwin.qe.guideway.src.guideway import parse

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/qe/guideway'


class SideStep(unittest.TestCase):
    def test_every_size_and_mounting_has_independent_step(self):
        with (ROOT/'data/blocks.csv').open() as f:
            records = list(csv.DictReader(f))
        for r in records:
            part = parse(r['key']+'ZAC')
            h, w, l = (float(r[k]) for k in ('H', 'W', 'L1'))
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [-w/2, -l/2-10, float(r['H1'])],
                'max': [w/2, l/2+10, h]}}]}
            faces = []
            for side in (-1, 1):
                for end in (-1, 1):
                    faces.append({'plane_normal': [0, 0, -1],
                                  'centroid': [side*(w/2-.1), end*l/4, h-float(r['T'])]})
                    if r['T1'] != 'NONE':
                        faces.append({'plane_normal': [0, 0, -1],
                                      'centroid': [side*w*.4, end*l/4, h-float(r['T1'])]})
            # Sloped exterior faces must never substitute for horizontal lands.
            faces += [{'plane_normal': [side*.25, 0, -.968245837],
                       'centroid': [side*w*.35, 0, h-float(r['T'])-1]}
                      for side in (-1, 1)]
            actual = block_step_measurements(part, measurement, faces)
            self.assertAlmostEqual(actual['T'], float(r['T']))
            if r['T1'] != 'NONE':
                self.assertAlmostEqual(actual['T1'], float(r['T1']))
            # A correct blind hole cannot mask a wrong or missing side land.
            broken = [dict(f, centroid=[*f['centroid'][:2], f['centroid'][2]-1]) for f in faces]
            wrong = block_step_measurements(part, measurement, broken)
            wrong['hole_depth'] = float(r['hole_depth']) if r['hole_depth'] != 'NONE' else 0
            rows = {row[1]: row for row in evaluate(part, wrong).rows}
            self.assertIs(rows['T'][0], False)
            self.assertNotIn('T', block_step_measurements(part, measurement, [
                {'plane_normal': [0, 0, 1], 'point': [0, 0, h-float(r['T'])]}]))
            self.assertNotIn('T', block_step_measurements(part, measurement,
                [f for f in faces if f['centroid'][0] > 0]))

    def test_every_recipe_configures_printed_steps(self):
        for path in (ROOT/'parametric').glob('*/*.recipe.json'):
            commands = recipe_commands(path.read_text())
            for c in commands:
                if c['command'] == 'config.row':
                    self.assertIn('param:side_step', c['params']['values'])
                    self.assertIn('param:flange_under', c['params']['values'])
