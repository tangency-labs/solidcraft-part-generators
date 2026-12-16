"""Use only documented exact edge samples and cylinder face fields."""
import unittest
import json
from pathlib import Path
from vendors.misumi.scs.collar.src.check import (
    chamfer_observations, requirements, evaluate, mounting_requirements,
    evaluate_mounting, cylinder_observations, remaining_requirements, evaluate_remaining,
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

    def test_shoulder_adjacent_radius_excludes_shoulder_rim(self):
        # Synthetic reproduction of the SCSBN15-18 station layout.
        faces = [{'cylinder': {'radius': r, 'axis': [0, 0, 1],
                               'origin': [0, 0, 0]}} for r in (7.515, 8.95, 17)]
        faces += [{'centroid': [0, 0, z], 'plane_normal': [0, 0, 1]}
                  for z in (0, 10, 11.5)]
        edges = [ring(r, z) for r, z in
                 [(16.5, 0), (17, .5), (16.5, 10), (17, 9.5),
                  (8.015, 0), (7.515, .5), (8.015, 11.5), (7.515, 11),
                  (8.95, 10), (8.95, 11.5)]]
        label = 'chamfer bore top radial'
        self.assertAlmostEqual(chamfer_observations(edges, faces, 'shoulder')[label], .5)
        self.assertNotIn(label, chamfer_observations(edges[:6] + edges[7:], faces, 'shoulder'))
        self.assertNotIn(label, chamfer_observations(edges + [ring(8.115, 11.5)], faces, 'shoulder'))

    def test_collapsed_edge_is_not_a_ring_but_full_circle_is(self):
        faces = [{'cylinder': {'radius': r, 'axis': [0, 0, 1],
                               'origin': [0, 0, 0]}} for r in (25.015, 44)]
        faces += [{'centroid': [0, 0, z], 'plane_normal': [0, 0, 1]}
                  for z in (0, 10.8, 22)]
        full = {'start': [44, 0, 1], 'mid': [-44, 0, 1], 'end': [44, 0, 1]}
        collapsed = {k: [44, 0, 10.8] for k in ('start', 'mid', 'end')}
        label = 'chamfer outer bottom axial'
        self.assertEqual(chamfer_observations([full, collapsed], faces, 'counterbored')[label], 1)
        self.assertNotIn(label, chamfer_observations([collapsed], faces, 'counterbored'))
        self.assertEqual(chamfer_observations([full, ring(44, 2)], faces, 'counterbored')[label], 1)


class G50RealChamfer(unittest.TestCase):
    def test_mounting_depth_does_not_hide_end_chamfer(self):
        fixture = json.loads((Path(__file__).parent /
            'fixtures/scsg50_chamfer_replies.json').read_text())
        edges, faces = fixture['edges'], fixture['faces']
        for code in ('SCSG50-22', 'PSCSG50-22', 'SSCSG50-22'):
            with self.subTest(code=code):
                label = 'chamfer outer bottom axial'
                obs = {k: sum(v)/2 for k, v in mounting_requirements(code, 'counterbored')[1].items()}
                obs.update(chamfer_observations(edges, faces, 'counterbored'))
                self.assertAlmostEqual(obs[label], 1)
                self.assertFalse(any(r[0] is False for r in evaluate_mounting(code, 'counterbored', obs).rows))
                # Remove all fragments of the true boundary, keeping the
                # real mounting-depth arcs that caused the ambiguity.
                import math
                missing = [e for e in edges if not all(
                    abs(math.hypot(*e[k][:2])-44) < 1e-7 and
                    abs(e[k][2]-1) < 1e-7 for k in ('start', 'mid', 'end'))]
                obs.pop(label)
                obs.update(chamfer_observations(missing, faces, 'counterbored'))
                self.assertIn(label, [r[1] for r in evaluate_mounting(code, 'counterbored', obs).rows
                                      if r[0] is False])


class ShoulderRealChamfer(unittest.TestCase):
    def test_thin_shoulder_keeps_printed_bore_chamfers(self):
        fixture = json.loads((Path(__file__).parent /
            'fixtures/pscsbn10_chamfer_replies.json').read_text())
        edges, faces = fixture['edges'], fixture['faces']
        observations = chamfer_observations(edges, faces, 'shoulder')
        self.assertEqual(len(observations), 8)
        self.assertTrue(all(abs(v - .5) < 1e-7 for v in observations.values()))
        # Remove each real mouth boundary in turn; the shoulder rim must
        # never stand in for the missing chamfer.
        import math
        for end, z in [('bottom', 0), ('top', 11.5)]:
            missing = [e for e in edges if not all(
                abs(math.hypot(*e[k][:2])-5.515) < 1e-7 and
                abs(e[k][2]-z) < 1e-7 for k in ('start', 'mid', 'end'))]
            label = 'chamfer bore '+end+' radial'
            obs = {k: sum(v)/2 for k, v in remaining_requirements('PSCSBN10-12', 'shoulder')[1].items()
                   if k != label}
            obs.update(chamfer_observations(missing, faces, 'shoulder'))
            self.assertIn(label, [r[1] for r in evaluate_remaining('PSCSBN10-12', 'shoulder', obs).rows
                                  if r[0] is False])
