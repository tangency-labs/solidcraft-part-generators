"""Geometry-shaped rail fixtures: no insertion lookup tables in the adapter."""
import copy
import math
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
                    self.assertIs(rows[-1][0], False)
                    self.assertTrue(rows[-1][1].endswith('counterbore depth'))

    def test_tilted_and_degenerate_axes_fail(self):
        part, body, faces = self.fixture('AG25H', 'x')
        for direction in ([.001, 0, 1], [0, .001, -1], [0, 0, 0], [0, 0, float('nan')]):
            with self.subTest(direction=direction):
                changed = copy.deepcopy(faces)
                changed[0]['cylinder']['axis'] = direction
                rows = evaluate(part, 'x', body, changed).rows
                self.assertTrue(any(r[0] is False for r in rows
                                    if r[1].endswith(('non-vertical cylindrical walls',
                                                     'valid cylinder axes'))))

    def test_scaled_vertical_axes_and_invalid_orientation(self):
        part, body, faces = self.fixture('AG25H', 'x')
        for face in faces:
            face['cylinder']['axis'] = [0, 0, -3]
        rows = evaluate(part, 'x', body, faces).rows
        self.assertTrue(all(r[0] is True for r in rows[:-1]))
        with self.assertRaisesRegex(ValueError, 'axis'):
            evaluate(part, 'z', body, faces)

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


class TrimmedRailMeasurementTests(RailMeasurementTests):
    def edges(self, model, body, faces, split=False):
        depth = float(SIZES[model]['h'])
        low, high = body['bbox']['min'][2], body['bbox']['max'][2]
        edges = []
        for index, face in enumerate(faces):
            wall = face['cylinder']
            cx, cy = wall['origin'][:2]
            radius = wall['radius']
            levels = (low, high-depth) if index % 2 == 0 else (high-depth, high)
            for z in levels:
                count = 4 if split else 1
                for n in range(count):
                    def point(t):
                        return [cx+radius*math.cos(t), cy+radius*math.sin(t), z]
                    a, b = 2*math.pi*n/count, 2*math.pi*(n+1)/count
                    edges.append(dict(start=point(a), end=point(b), mid=point((a+b)/2),
                                      length=radius*(b-a)))
        return edges

    def test_trimmed_depth_every_size_axis_and_split(self):
        for model in SIZES:
            for axis in ('x', 'y'):
                for split in (False, True):
                    with self.subTest(model=model, axis=axis, split=split):
                        part, body, faces = self.fixture(model, axis)
                        edges = self.edges(model, body, faces, split)
                        # Orientation and duplicates cannot affect the depth.
                        reverse = copy.deepcopy(edges)
                        for e in reverse:
                            e['start'], e['end'] = e['end'], e['start']
                        rows = evaluate(part, axis, body, faces, edges+reverse).rows
                        self.assertTrue(all(r[0] is True for r in rows), rows)

    def test_malformed_bounds_preserve_dimension_failures(self):
        invalid = [None, [], {}, {'min': [], 'max': []},
                   {'min': [0, 0], 'max': [1000, 23, 22]},
                   {'min': [0, 0, 0], 'max': [1000, 23, 0]},
                   {'min': [0, 0, 0], 'max': [-1000, 23, 22]},
                   {'min': [0, 0, 0], 'max': [1000, True, 22]},
                   {'min': [0, 0, 0], 'max': [1000, "23", 22]},
                   {'min': [0, 0, 0], 'max': [1000, float('nan'), 22]},
                   {'min': [0, 0, 0], 'max': [1000, 23, float('inf')]}]
        for model in SIZES:
            for axis in ('x', 'y'):
                part, body, faces = self.fixture(model, axis)
                edges = self.edges(model, body, faces)
                for bounds in invalid:
                    with self.subTest(model=model, axis=axis, bounds=bounds):
                        broken = dict(body, bbox=bounds)
                        rows = evaluate(part, axis, broken, faces, edges).rows
                        datum_labels = (' length', ' width', ' height',
                                        'axial center', 'transverse center',
                                        'first end', 'last end',
                                        'counterbore top', 'bore bottom')
                        dependent = [r for r in rows if r[1].endswith(datum_labels)]
                        self.assertGreater(len(dependent), 7)
                        self.assertTrue(all(r[0] is False for r in dependent))
                        independent = [r for r in rows if r not in dependent]
                        self.assertTrue(all(r[0] is True for r in independent), independent)

    def test_wrong_depth_missing_rims_and_disconnected_step_fail(self):
        part, body, faces = self.fixture('AG25H', 'x')
        good = self.edges('AG25H', body, faces)
        mutations = [[], good[1:]]
        for indices, delta in (((1, 2), 1), ((2,), 1), ((3,), -1)):
            broken = copy.deepcopy(good)
            for index in indices:
                for key in ('start', 'mid', 'end'):
                    broken[index][key][2] += delta
            mutations.append(broken)
        broken = copy.deepcopy(good)
        broken[2]['length'] += 1
        mutations.append(broken)
        for edges in mutations:
            rows = evaluate(part, 'x', body, faces, edges).rows
            self.assertTrue(any(r[0] is False for r in rows), rows)
            self.assertFalse(any(r[0] == 'GAP' for r in rows))

    def test_unrelated_edges_and_seams_do_not_define_trims(self):
        part, body, faces = self.fixture('AG30H', 'y')
        edges = self.edges('AG30H', body, faces, split=True)
        junk = copy.deepcopy(edges[:4])
        for edge in junk:
            for key in ('start', 'mid', 'end'):
                edge[key][0] += 200
        # A cylinder seam is not a horizontal circular rim.
        point = faces[0]['cylinder']['origin'].copy()
        seam = dict(start=point, end=[*point[:2], point[2]+10],
                    mid=[*point[:2], point[2]+5], length=10)
        rows = evaluate(part, 'y', body, faces, edges+junk+[seam]).rows
        self.assertTrue(all(row[0] is True for row in rows), rows)

    def test_extra_trim_elevation_fails(self):
        part, body, faces = self.fixture('AG20H', 'x')
        edges = self.edges('AG20H', body, faces)
        extra = copy.deepcopy(edges[-1])
        for key in ('start', 'mid', 'end'):
            extra[key][2] -= 1
        rows = evaluate(part, 'x', body, faces, edges+[extra]).rows
        self.assertTrue(any(row[0] is False for row in rows), rows)


    def test_partial_rims_and_duplicate_arcs_cannot_establish_depth(self):
        for model in SIZES:
            for axis in ('x', 'y'):
                part, body, faces = self.fixture(model, axis)
                edges = self.edges(model, body, faces, split=True)
                # Remove one quarter from just the first bore's bottom rim.
                missing = edges[1:]
                # Repeated surviving quarters exceed a circumference in total
                # length, but still leave the same angular gap.
                duplicate = missing + copy.deepcopy(edges[1:4])*8
                for broken in (missing, duplicate):
                    with self.subTest(model=model, axis=axis):
                        rows = evaluate(part, axis, body, faces, broken).rows
                        self.assertTrue(any(row[0] is False for row in rows))
                        self.assertFalse(any(row[0] == 'GAP' for row in rows))

    def test_overlapping_arcs_with_complete_union_are_valid(self):
        part, body, faces = self.fixture('AG25H', 'x')
        quarters = self.edges('AG25H', body, faces, split=True)
        whole = self.edges('AG25H', body, faces)
        rows = evaluate(part, 'x', body, faces, quarters+whole).rows
        self.assertTrue(all(row[0] is True for row in rows), rows)
