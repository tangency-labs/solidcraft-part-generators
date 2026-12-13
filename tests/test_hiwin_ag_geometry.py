"""Raw inspection aggregation must preserve defects and declared gaps."""
import copy
import unittest
import test_hiwin_ag_rail_measure as fixtures
from ag_rail_tests.assembly import evaluate_geometry
from ag_rail_tests.catalogue import SIZES, parse_catalogue


class AssemblyGeometryTests(unittest.TestCase):
    def fixture(self, model):
        fixture = fixtures.TrimmedRailMeasurementTests()
        probes = {}
        for axis in ('x', 'y'):
            part, body, faces = fixture.fixture(model, axis)
            probes[axis] = dict(body=body, faces=faces,
                                edges=fixture.edges(model, body, faces))
        return part, probes

    def test_all_sizes_raw_rails_and_missing_blocks(self):
        for model in SIZES:
            part, probes = self.fixture(model)
            rows = evaluate_geometry(part, probes).rows
            self.assertTrue(any(r[0] is False and r[1] == 'assembly block count' for r in rows))
            for axis in ('x', 'y'):
                for label in ('first end', 'last end', 'pitch 1', 'hole 1 counterbore depth'):
                    self.assertTrue(any(r[0] is True and r[1] == axis+' rail '+label
                                        for r in rows))
            self.assertTrue(any(r[0] is False and r[1] == 'block 1 H' for r in rows))
            for name in ('block mass', 'rail mass per metre'):
                self.assertTrue(any(r[0] == 'GAP' and r[1] == name for r in rows))

    def test_missing_and_empty_inspections_fail(self):
        part, probes = self.fixture('AG25H')
        for supplied, status in (({}, False), ({'x': {}}, False)):
            rows = evaluate_geometry(part, supplied).rows
            self.assertTrue(any(r[0] == status and r[1].startswith('x rail ') for r in rows))

    def test_wrong_geometry_in_either_rail_fails(self):
        part, probes = self.fixture('AG25H')
        for axis in ('x', 'y'):
            broken = copy.deepcopy(probes)
            broken[axis]['faces'][0]['cylinder']['radius'] += 1
            rows = evaluate_geometry(part, broken).rows
            self.assertTrue(any(r[0] is False and r[1].startswith(axis+' rail ') for r in rows))

    def test_bottom_mount_does_not_use_top_mount_probes(self):
        part, probes = self.fixture('AG25H')
        part = parse_catalogue('AG25H2T1000/R1000Z0PII')
        rows = evaluate_geometry(part, probes).rows
        self.assertTrue(any(r[0] == 'GAP' and r[1] == 'x bottom-mount rail' for r in rows))
        self.assertFalse(any(r[1].startswith('x rail ') for r in rows))

    def test_absent_raw_rails_retain_every_requirement_for_every_size(self):
        from ag_rail_tests.rail import evaluate as rail_ledger
        for model in SIZES:
            part, _ = self.fixture(model)
            rows = evaluate_geometry(part, {}).rows
            for axis in ('x', 'y'):
                with self.subTest(model=model, axis=axis):
                    actual = [row for row in rows
                              if row[1].startswith(axis + ' rail ')]
                    self.assertEqual(actual, rail_ledger(part, axis, {}).rows)
                    self.assertTrue(all(row[0] is False for row in actual))
                    for label in ('width', 'height', 'bore', 'counterbore',
                                  'counterbore_depth', 'first end', 'last end',
                                  'pitch 1'):
                        self.assertIn(axis + ' rail ' + label,
                                      [row[1] for row in actual])
