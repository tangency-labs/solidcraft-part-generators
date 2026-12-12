"""Geometry-shaped rail fixtures: no insertion lookup tables in the adapter."""
import copy
import unittest
from test_hiwin_ag_rail import SIZES, parse_catalogue
from ag_rail_tests.rail_measure import evaluate


class RailMeasurementTests(unittest.TestCase):
    def fixture(self, model, axis):
        part = parse_catalogue(model + '2R1000/R1000Z0PII')
        row = SIZES[model]
        along = 0 if axis == 'x' else 1
        across = 1-along
        lo = [12., -39., 7.]
        hi = lo.copy()
        hi[along] += 1000
        hi[across] += float(row['WR'])
        hi[2] += float(row['HR'])
        body = dict(closed=True, bbox=dict(min=lo, max=hi))
        faces = []
        for position in range(20, 981, int(row['P'])):
            for diameter in (float(row['d']), float(row['D'])):
                origin = [(a+b)/2 for a,b in zip(lo, hi)]
                origin[along] = lo[along]+position
                faces.append(dict(cylinder=dict(axis=[0,0,-1], origin=origin, radius=diameter/2)))
        return part, body, faces

    def test_every_size_both_axes_translated_and_split_faces(self):
        for model in SIZES:
            for axis in ('x', 'y'):
                with self.subTest(model=model, axis=axis):
                    part, body, faces = self.fixture(model, axis)
                    split = copy.deepcopy(faces)
                    for face in split:
                        face['cylinder']['axis'] = [0,0,1]
                        face['cylinder']['origin'][2] += 3
                    rows = evaluate(part, axis, body, faces + split).rows
                    self.assertTrue(all(r[0] is True for r in rows[:-1]))
                    self.assertEqual(rows[-1][0], 'GAP')

    def test_wrong_geometry_fails(self):
        part, body, faces = self.fixture('AG25H', 'x')
        mutations = []
        broken = copy.deepcopy(body)
        broken['bbox']['max'][0] += 1
        mutations.append((broken, faces))
        broken = copy.deepcopy(body)
        broken['closed'] = False
        mutations.append((broken, faces))
        for field, value in (('radius', 4.1), ('origin', [40, -39, 7]), ('axis', [1,0,0])):
            broken = copy.deepcopy(faces)
            broken[0]['cylinder'][field] = value
            mutations.append((body, broken))
        mutations.extend(((body, faces[1:]), (body, []), ({}, [])))
        for body, faces in mutations:
            self.assertTrue(any(r[0] is False for r in evaluate(part, 'x', body, faces).rows))
