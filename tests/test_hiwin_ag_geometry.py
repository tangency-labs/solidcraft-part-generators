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

class LiveRailInspectionTests(unittest.TestCase):
    fixture = AssemblyGeometryTests.fixture
    def run_check(self, model, missing=(), duplicate=()):
        from unittest.mock import patch
        from vendors.hiwin.ag.guideway.src import check
        part, probes = self.fixture(model)
        bodies = []
        for axis, probe in probes.items():
            if axis in missing:
                continue
            body = dict(probe['body'], name=axis.upper() + 'Rail')
            bodies.extend([body] * (2 if axis in duplicate else 1))

        def inspect(design, commands, out, name):
            if commands[0]['command'] == 'inspect.measure':
                return [{'bodies': bodies}]
            axis = commands[0]['params']['body'][0].lower()
            self.assertEqual([c['command'] for c in commands],
                             ['model.faces', 'model.edges'])
            return [[{'faces': probes[axis]['faces']}],
                    [{'edges': probes[axis]['edges']}]]

        with patch.object(check, 'run_measure', side_effect=inspect) as runner:
            rows = check.check(part, 'fixture.sc', 'fixture-output').rows
        return rows, runner.call_count

    def test_live_entrypoint_measures_both_rails_for_every_size(self):
        for model in SIZES:
            rows, calls = self.run_check(model)
            self.assertEqual(calls, 3)
            rail_rows = [r for r in rows if r[1].startswith(('x rail ', 'y rail '))]
            self.assertTrue(rail_rows)
            self.assertTrue(all(r[0] is True for r in rail_rows))
            self.assertIs(next(r[0] for r in rows if r[1] == 'block 1 H'), False)

    def test_missing_or_ambiguous_body_cannot_be_selected_by_dimensions(self):
        for kwargs in ({'missing': ('x',)}, {'duplicate': ('x',)}):
            rows, calls = self.run_check('AG25H', **kwargs)
            self.assertEqual(calls, 2)
            self.assertTrue(all(r[0] is False for r in rows if r[1].startswith('x rail ')))
            self.assertTrue(all(r[0] is True for r in rows if r[1].startswith('y rail ')))
