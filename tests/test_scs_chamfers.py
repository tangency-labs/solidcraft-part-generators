"""Use only documented exact edge samples and cylinder face fields."""
import unittest
from vendors.misumi.scs.collar.src.check import (
    chamfer_observations, requirements, evaluate, mounting_requirements,
    evaluate_mounting, cylinder_observations,
)


def ring(radius, z):
    return {'start': [radius, 0, z], 'mid': [0, radius, z],
            'end': [-radius, 0, z]}


class ChamferMeasurements(unittest.TestCase):
    def test_wrong_and_missing_chamfer_fail_only_their_rows(self):
        faces = [{'cylinder': {'radius': r, 'axis': [0, 0, 1],
                                'origin': [0, 0, 0]}}
                 for r in (1.515, 8)]
        faces += [{'centroid': [0, 0, z], 'plane_normal': [0, 0, 1]}
                  for z in (0, 8)]
        edges = [ring(r, z) for r,z in [(7.5,0),(8,.5),(7.5,8),(8,7.5),
                                       (2.015,0),(1.515,.5),(2.015,8),(1.515,7.5)]]
        base = {k: sum(v)/2 for k,v in requirements('SCS3-8')[1].items()}
        self.assertEqual(len(chamfer_observations(edges, faces, 'slit')), 8)
        for index, label in enumerate(['outer bottom radial','outer bottom axial',
                                       'outer top radial','outer top axial',
                                       'bore bottom radial','bore bottom axial',
                                       'bore top radial','bore top axial']):
            for missing in (False, True):
                changed = list(edges)
                if missing:
                    changed.pop(index)
                else:
                    r,z = edges[index]['start'][0], edges[index]['start'][2]
                    changed[index] = ring(r if index % 2 else r+.1,
                                          z+.1 if index % 2 else z)
                obs = dict(base)
                for k in list(obs):
                    if k.startswith('chamfer '):
                        del obs[k]
                obs.update(chamfer_observations(changed, faces, 'slit'))
                failures = [r[1] for r in evaluate('SCS3-8', obs).rows if r[0] is False]
                self.assertEqual(failures, ['chamfer '+label])

    def test_shoulder_step_uses_both_measured_cylinders(self):
        faces = [{'cylinder': {'radius': r, 'axis': [0, 0, 1],
                               'origin': [0, 0, 0]}} for r in (5, 10, 15)]
        faces += [{'centroid': [0, 0, z], 'plane_normal': [0, 0, 1]}
                  for z in (0, 4, 8, 10)]
        edges = [ring(r, z) for r, z in
                 [(14.5, 0), (15, .5), (14.5, 8), (15, 7.5),
                  (5.5, 0), (5, .5), (5.5, 10), (5, 9.5),
                  (10, 8), (10, 10)]]
        observations = chamfer_observations(edges, faces, 'shoulder')
        self.assertEqual(len(observations), 8)
        self.assertTrue(all(abs(v - .5) < 1e-7 for v in observations.values()))
        # A plane above both cylinders' step samples cannot be the step.
        faces[5]['centroid'][2] = 9
        self.assertEqual(chamfer_observations(edges, faces, 'shoulder'), {})

    def test_wrong_thread_at_each_split_station(self):
        _, bounds, _ = mounting_requirements('SCSP3-8','split-standard')
        for sign, station in [(-1,'negative'),(1,'positive')]:
            faces = [{'cylinder': {'radius': r, 'axis': [1,0,0],
                                    'origin': [0,s*4.5,4]}}
                     for s in (-1,1) for r in (1.4 if s==sign else 1.5,1.7,3)]
            obs = {k:sum(v)/2 for k,v in bounds.items()}
            obs.update(cylinder_observations(faces,'split-standard'))
            failures = [r[1] for r in evaluate_mounting('SCSP3-8','split-standard',obs).rows
                        if r[0] is False]
            self.assertEqual(failures,['M clamp thread '+station])
