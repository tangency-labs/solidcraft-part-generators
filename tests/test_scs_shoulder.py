"""Shoulder ordering, topology and independent observations without SolidCraft."""
import json
from pathlib import Path
import unittest
from vendors.misumi.scs.collar.src.catalog import shoulder_samples
from vendors.misumi.scs.collar.src.collar import parse
from vendors.misumi.scs.collar.src.check import cylinder_observations, evaluate_remaining
from runtime.check import GAP

ROOT = Path(__file__).resolve().parents[1] / 'vendors/misumi/scs/collar'


class Shoulder(unittest.TestCase):
    def test_every_available_code_has_matching_dimensions(self):
        recipe = json.loads((ROOT / 'parametric/scs-shoulder/scs-shoulder.recipe.json').read_text())
        rows = {c['params']['name']: c['params']['values'] for c in recipe['commands']
                if c['command'] == 'config.row'}
        for code in shoulder_samples():
            with self.subTest(code=code):
                part = parse(code)
                self.assertEqual(part.family, 'shoulder')
                spec = part.spec
                length = 'long' if spec['type'].endswith('LS') else 'short'
                row = rows[spec['D'] + '-' + spec['Ds'] + '-' + length]
                for parameter, label in [('width', 'width'), ('body_width', 'b'),
                                         ('shoulder_d', 'Ds'), ('outer_d', 'D1')]:
                    self.assertEqual(row['param:' + parameter], spec[label])
        features = {c['params'].get('name'): c['params'] for c in recipe['commands']
                    if c['command'] == 'solid.cylinder'}
        self.assertEqual(features['BearingShoulder']['height'], 'width-body_width')
        self.assertEqual(features['ClampClearance']['base'][2], 'body_width/2')

    def test_refusals(self):
        for code, rule in [('SCSNAW6-9', 'CONFLICT'), ('SCSBN10-15', 'Ds must'),
                           ('PSCSBN3-6', 'unavailable'), ('SCSBN10-14-X', 'no added options')]:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, rule):
                parse(code)

    def test_wrong_shoulder_diameter_fails_without_nominal_filter(self):
        faces = [{'cylinder': {'radius': radius, 'axis': [0, 0, 1], 'origin': [0, 0, 0]}}
                 for radius in (5.015, 8, 15)]
        observed = cylinder_observations(faces, 'shoulder')
        self.assertEqual(observed['Ds'], 16)
        rows = evaluate_remaining('SCSBN10-14', 'shoulder', observed).rows
        self.assertIs(next(r[0] for r in rows if r[1] == 'Ds'), False)
        self.assertEqual(next(r[0] for r in rows if r[1] == 'b'), GAP)
        self.assertNotIn('Ds', cylinder_observations(faces[:2], 'shoulder'))
