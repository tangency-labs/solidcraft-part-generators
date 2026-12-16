"""Feature mutations must reach the independent catalog comparisons."""
import unittest
from vendors.misumi.scs.collar.src.check import (
    planar_observations, cylinder_observations, evaluate, evaluate_remaining,
    evaluate_mounting, requirements, mounting_requirements,
)


def plane(axis, value, x=0, y=0):
    normal = [0, 0, 0]
    normal[axis] = 1
    center = [x, y, 4]
    center[axis] = value
    return {'plane_normal': normal, 'centroid': center}


class FeaturePlanes(unittest.TestCase):
    def test_each_slit_dimension_mutation_fails(self):
        good = [plane(0, -.5), plane(0, .5), plane(0, 2.2), plane(1, 3.5)]
        for label, index, value in [('W', 1, .8), ('Y', 2, 2.5), ('Z', 3, 3.8)]:
            faces = [dict(f, centroid=list(f['centroid'])) for f in good]
            axis = 1 if label == 'Z' else 0
            faces[index]['centroid'][axis] = value
            rows = evaluate('SCS3-8', dict({k: sum(v)/2 for k,v in requirements('SCS3-8')[1].items()}, **planar_observations(faces, 'slit'))).rows
            self.assertEqual([r[1] for r in rows if r[0] is False], [label])
        self.assertEqual(planar_observations(good + [good[0]], 'slit')['W'], 1)

    def test_body_width_ends_at_step(self):
        for step, expected in [(8, True), (8.3, False)]:
            faces = [plane(2, 0), plane(2, step), plane(2, 9)]
            obs = planar_observations(faces, 'shoulder')
            row = next(r for r in evaluate_remaining('SCSBN3-5', 'shoulder', obs).rows
                       if r[1] == 'b')
            self.assertIs(row[0], expected)

    def test_counterbore_depths_are_independent(self):
        for side, x in [('left', -7.5), ('right', 7.5)]:
            faces = [plane(2, 3.3, x=-7.5), plane(2, 3.3, x=7.5)]
            faces[0 if side == 'left' else 1] = plane(2, 3.6, x=x)
            faces += [plane(2, 0), plane(2, 8)]
            obs = planar_observations(faces, 'counterbored')
            rows = evaluate_mounting('SCSG6-8', 'counterbored', dict({k: sum(v)/2 for k,v in mounting_requirements('SCSG6-8', 'counterbored')[1].items()}, **obs)).rows
            self.assertEqual([r[1] for r in rows if r[0] is False], ['t ' + side])

    def test_nominal_thread_mutation_is_measured(self):
        for diameter, expected in [(3, True), (2.8, False)]:
            faces = [{'cylinder': {'radius': r, 'axis': [1, 0, 0],
                                   'origin': [100, -4.5, 4]}}
                     for r in (diameter/2, 1.7, 3)]
            obs = cylinder_observations(faces, 'slit')
            row = next(r for r in evaluate('SCS3-8', obs).rows if r[1] == 'M clamp thread')
            self.assertIs(row[0], expected)

    def test_split_seats_are_checked_separately(self):
        for station, sign in [('negative', -1), ('positive', 1)]:
            faces = [plane(0, -.5), plane(0, .5, y=-8), plane(0, .5, y=8),
                     plane(0, 4, y=-8), plane(0, 4, y=8)]
            faces[3 if sign == -1 else 4] = plane(0, 4.3, y=sign*8)
            from vendors.misumi.scs.collar.src.check import mounting_requirements
            _, bounds, _ = mounting_requirements('SCSP10-10', 'split-standard')
            expected = bounds['Y ' + station][0]
            for f in faces:
                if abs(f['centroid'][0]) == .5:
                    f['centroid'][0] *= bounds['W'][0]
            for f in faces:
                if f['centroid'][0] >= 4:
                    f['centroid'][0] += expected - 4
            obs = planar_observations(faces, 'split-standard')
            rows = evaluate_mounting('SCSP10-10', 'split-standard', dict({k: sum(v)/2 for k,v in bounds.items()}, **obs)).rows
            self.assertEqual([r[1] for r in rows if r[0] is False], ['Y ' + station])
