"""Independent nominal mounting-hole probes for all five AG block sizes."""
import copy
import unittest

from test_hiwin_ag_rail import SIZES
from ag_rail_tests.block_measure import evaluate


def fixture(model, longitudinal):
    row = SIZES[model]
    span = float(row['B'])
    # H has three holes in one row and two in the other; C has two.
    points = [(-span/2, 0), (span/2, 0)]
    if model.endswith('H'):
        points += [(0, 0), (-span/2, float(row['C'])),
                   (span/2, float(row['C']))]
    faces = []
    for axis in (1-longitudinal, 2):
        across = next(i for i in range(3) if i not in (axis, longitudinal))
        for along, offset in points:
            origin = [17., -23., 61.]
            origin[longitudinal] += along
            origin[across] += offset
            direction = [0, 0, 0]
            direction[axis] = -1
            faces.append(dict(cylinder=dict(origin=origin, axis=direction,
                                           radius=float(row['M'])/2)))
    return faces


class BlockMeasurementTests(unittest.TestCase):
    def test_all_sizes_axes_translation_and_split_walls(self):
        for model in SIZES:
            for longitudinal in (0, 1):
                with self.subTest(model=model, longitudinal=longitudinal):
                    faces = fixture(model, longitudinal)
                    split = copy.deepcopy(faces)
                    for face in split:
                        cylinder = face['cylinder']
                        for i, value in enumerate(cylinder['axis']):
                            cylinder['origin'][i] += 13*value
                        cylinder['axis'] = [-v for v in cylinder['axis']]
                    self.assertTrue(all(r[0] is True for r in
                                        evaluate(model, faces+split, longitudinal).rows))

    def test_wrong_holes_fail_without_expected_value_selection(self):
        for model in SIZES:
            for longitudinal in (0, 1):
                original = fixture(model, longitudinal)
                mutations = [[], original[1:]]
                for field, value in (('radius', 8), ('axis', [1, 1, 1])):
                    changed = copy.deepcopy(original)
                    changed[0]['cylinder'][field] = value
                    mutations.append(changed)
                changed = copy.deepcopy(original)
                changed[0]['cylinder']['origin'][longitudinal] -= 1
                mutations.append(changed)
                changed = copy.deepcopy(original)
                extra = copy.deepcopy(changed[0])
                extra['cylinder']['radius'] += 1
                changed.append(extra)
                mutations.append(changed)
                for faces in mutations:
                    with self.subTest(model=model, longitudinal=longitudinal):
                        self.assertTrue(any(r[0] is False for r in
                                            evaluate(model, faces, longitudinal).rows))

    def test_invalid_orientation_refused(self):
        with self.assertRaisesRegex(ValueError, 'axis'):
            evaluate('AG20H', [], 2)
