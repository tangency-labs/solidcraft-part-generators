"""Independent nominal mounting-hole probes for all five AG block sizes."""
import copy
import math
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

    def test_perpendicular_patterns_share_longitudinal_datum(self):
        for model in SIZES:
            for longitudinal in (0, 1):
                for mounting in (1-longitudinal, 2):
                    faces = fixture(model, longitudinal)
                    for face in faces:
                        cylinder = face['cylinder']
                        if cylinder['axis'][mounting]:
                            cylinder['origin'][longitudinal] += 1
                    with self.subTest(model=model, longitudinal=longitudinal,
                                      mounting=mounting):
                        rows = evaluate(model, faces, longitudinal).rows
                        alignment = [r for r in rows if r[1] ==
                                     'block mounting longitudinal alignment']
                        self.assertEqual(len(alignment), 1)
                        self.assertIs(alignment[0][0], False)
                        self.assertTrue(all(r[0] is True for r in rows
                                            if r not in alignment))

    def test_invalid_orientation_refused(self):
        with self.assertRaisesRegex(ValueError, 'axis'):
            evaluate('AG20H', [], 2)

    def test_mirrored_patterns_and_unordered_faces(self):
        for model in SIZES:
            for longitudinal in (0, 1):
                for reflected in (0, 1, 2):
                    faces = list(reversed(fixture(model, longitudinal)))
                    for face in faces:
                        cylinder = face['cylinder']
                        cylinder['origin'][reflected] *= -1
                        cylinder['axis'][reflected] *= -1
                    with self.subTest(model=model, longitudinal=longitudinal,
                                      reflected=reflected):
                        self.assertTrue(all(r[0] is True for r in
                                            evaluate(model, faces, longitudinal).rows))

    def test_pattern_defects_preserve_count_and_overall_span(self):
        for model in SIZES:
            for longitudinal in (0, 1):
                for mounting in (1-longitudinal, 2):
                    across = next(i for i in range(3)
                                  if i not in (mounting, longitudinal))
                    original = fixture(model, longitudinal)
                    group = [i for i, f in enumerate(original)
                             if f['cylinder']['axis'][mounting]]
                    mutations = []
                    shifted = copy.deepcopy(original)
                    shifted[group[0]]['cylinder']['origin'][across] += 1
                    mutations.append(shifted)
                    if model.endswith('H'):
                        shifted = copy.deepcopy(original)
                        shifted[group[2]]['cylinder']['origin'][longitudinal] += 1
                        mutations.append(shifted)
                        shifted = copy.deepcopy(original)
                        for index in group[3:]:
                            shifted[index]['cylinder']['origin'][across] += 1
                        mutations.append(shifted)
                    for faces in mutations:
                        with self.subTest(model=model, axis=longitudinal,
                                          mounting=mounting):
                            rows = evaluate(model, faces, longitudinal).rows
                            self.assertTrue(any(r[0] is False for r in rows))
                            self.assertTrue(all(r[0] is True for r in rows
                                                if r[1].endswith(' B')))


class BlockDepthTests(unittest.TestCase):
    def edges(self, model, longitudinal, split):
        edges = []
        for face in fixture(model, longitudinal):
            hole = face['cylinder']
            axis = next(i for i, v in enumerate(hole['axis']) if v)
            across = [i for i in range(3) if i != axis]
            for depth in (0, float(SIZES[model]['l'])):
                count = 4 if split else 2
                for n in range(count):
                    def point(t):
                        p = hole['origin'].copy()
                        p[axis] += depth
                        p[across[0]] += hole['radius'] * math.cos(t)
                        p[across[1]] += hole['radius'] * math.sin(t)
                        return p
                    a, b = 2*math.pi*n/count, 2*math.pi*(n+1)/count
                    edges.append(dict(start=point(a), end=point(b),
                                      mid=point((a+b)/2), length=hole['radius']*(b-a)))
        return edges

    def test_every_size_axis_and_split_rims(self):
        for model in SIZES:
            for axis in (0, 1):
                for split in (False, True):
                    with self.subTest(model=model, axis=axis, split=split):
                        edges = self.edges(model, axis, split)
                        # Duplicated edges do not change the reconstructed rims.
                        rows = evaluate(model, fixture(model, axis), axis, edges+edges).rows
                        self.assertTrue(all(r[0] is True for r in rows))
                        depths = [r for r in rows if r[1].endswith(' l')]
                        self.assertEqual(len(depths), 10 if model.endswith('H') else 4)

    def test_incomplete_and_incorrect_depths_fail(self):
        for model in SIZES:
            for axis in (0, 1):
                edges = self.edges(model, axis, True)
                broken = copy.deepcopy(edges)
                # Move the first rim without changing its circular shape.
                direction = 1-axis
                for edge in broken[:4]:
                    for key in ('start', 'end', 'mid'):
                        edge[key][direction] += 1
                for bad in ([], edges[1:], broken, edges[:3]*4+edges[4:]):
                    with self.subTest(model=model, axis=axis):
                        rows = evaluate(model, fixture(model, axis), axis, bad).rows
                        self.assertTrue(any(r[0] is False for r in rows))


class BlockEnvelopeTests(unittest.TestCase):
    def test_total_length_all_sizes_axes_and_translation(self):
        from ag_rail_tests.block_measure import envelope
        for model, spec in SIZES.items():
            for axis in (0, 1):
                lo, hi = [17., -23., 61.], [18., -22., 62.]
                hi[axis] = lo[axis] + float(spec['L'])
                body = {'bbox': {'min': lo, 'max': hi}}
                with self.subTest(model=model, axis=axis):
                    self.assertIs(envelope(model, body, axis).rows[0][0], True)
                    hi[axis] = lo[axis] + float(spec['L1'])
                    self.assertIs(envelope(model, body, axis).rows[0][0], False)

    def test_missing_reversed_nonfinite_and_flat_bounds_fail(self):
        from ag_rail_tests.block_measure import envelope
        for bounds in (None, [], 'invalid', {}, {'min': [], 'max': []},
                       {'min': [0, 0, 0], 'max': [92.2, 1, 0]},
                       {'min': [0, 0, 0], 'max': [-92.2, 1, 1]},
                       {'min': [0, 0, 0], 'max': [92.2, float('nan'), 1]},
                       {'min': [0, 0, 0], 'max': [92.2, True, 1]}):
            with self.subTest(bounds=bounds):
                self.assertIs(envelope('AG20H', {'bbox': bounds}).rows[0][0], False)


class MalformedRimTests(unittest.TestCase):
    def test_invalid_edges_fail_depth_without_aborting_other_rows(self):
        bad_edges = [None, {}, {'start': [0, 0]},
                     dict(start=[0, 0, 0], end=[1, 1, 1], mid=[True, 0, 0], length=1),
                     dict(start=[0, 0, 0], end=[1, 1, 1], mid=[0, 0, 0], length=float('nan'))]
        for model in SIZES:
            for axis in (0, 1):
                with self.subTest(model=model, axis=axis):
                    rows = evaluate(model, fixture(model, axis), axis, bad_edges).rows
                    depths = [r for r in rows if r[1].endswith(' l')]
                    self.assertTrue(depths)
                    self.assertTrue(all(r[0] is False for r in depths))
                    diameters = [r for r in rows if r[1].endswith(' M')]
                    self.assertTrue(all(r[0] is True for r in diameters))

    def test_invalid_edges_cannot_complete_partial_rail_rim(self):
        from ag_rail_tests.rail_measure import rim_levels
        cylinder = dict(origin=[0, 0, 0], radius=1)
        partial = dict(start=[1, 0, 0], end=[-1, 0, 0], mid=[0, 1, 0], length=math.pi)
        invalid = dict(start=[1, 0, 0], end=[-1, 0, 0], mid=[0, -1, 0], length=True)
        self.assertEqual(rim_levels(cylinder, [partial, invalid, None, {}]), [])
