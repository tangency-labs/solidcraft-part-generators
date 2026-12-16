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
        self.assertEqual(next(r[0] for r in rows if r[1] == 'b'), False)
        self.assertNotIn('Ds', cylinder_observations(faces[:2], 'shoulder'))


    @staticmethod
    def walls(radii):
        # Axial surface origins are arbitrary; opposite normals are equivalent.
        return [{'cylinder': {'radius': radius, 'axis': [0, 0, sign],
                              'origin': [0, 0, 100 * index]}}
                for index, (radius, sign) in enumerate(zip(radii, [1, -1, 1, -1]))]

    def test_all_shoulder_diameters_use_independent_bounds(self):
        from vendors.misumi.scs.collar.src.check import remaining_requirements
        for code in shoulder_samples():
            with self.subTest(code=code):
                _, bounds = remaining_requirements(code, 'shoulder')
                diameters = [(sum(bounds[label]) / 2) for label in ('D', 'Ds', 'D1')]
                faces = self.walls([value / 2 for value in diameters])
                observed = cylinder_observations(faces, 'shoulder')
                for label, value in zip(('D', 'Ds', 'D1'), diameters):
                    self.assertEqual(observed[label], value)
                rows = evaluate_remaining(code, 'shoulder', observed).rows
                for label in ('D', 'Ds', 'D1'):
                    self.assertIs(next(r[0] for r in rows if r[1] == label), True)
                # A wrong outside wall must fail without choosing a nominal radius.
                faces[-1]['cylinder']['radius'] += 1
                observed = cylinder_observations(faces, 'shoulder')
                rows = evaluate_remaining(code, 'shoulder', observed).rows
                self.assertIs(next(r[0] for r in rows if r[1] == 'D1'), False)

    def test_incomplete_or_ambiguous_shoulder_walls_are_gaps(self):
        for radii in ((5, 7), (5, 15), (7, 15), (5, 7, 15, 20), (5, 5, 15)):
            with self.subTest(radii=radii):
                observed = cylinder_observations(self.walls(radii), 'shoulder')
                for label in ('D', 'Ds', 'D1'):
                    self.assertNotIn(label, observed)
                rows = evaluate_remaining('SCSBN10-14', 'shoulder', observed).rows
                for label in ('D', 'Ds', 'D1'):
                    self.assertEqual(next(r[0] for r in rows if r[1] == label), False)

    def test_tilted_or_off_center_shoulder_wall_is_not_identified(self):
        for field, value in (('axis', [0.01, 0, 0.99995]), ('origin', [1, 0, 0])):
            with self.subTest(field=field):
                faces = self.walls([5, 7, 15])
                faces[-1]['cylinder'][field] = value
                observed = cylinder_observations(faces, 'shoulder')
                self.assertFalse(set(observed) & {'D', 'Ds', 'D1'})
