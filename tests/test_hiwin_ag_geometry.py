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

class LiveBlockInspectionTests(unittest.TestCase):
    def inspect_blocks(self, model, missing=(), duplicate=(), damaged=False, extra=False):
        from unittest.mock import patch
        from vendors.hiwin.ag.guideway.src import check
        from test_hiwin_ag_block_measure import fixture, BlockDepthTests
        part = parse_catalogue(f'{model}2R1000/R1000Z0PII')
        bodies = []
        probes = {}
        for axis in ('x', 'y'):
            direction = 0 if axis == 'x' else 1
            for index in (1, 2):
                name = 'Block ' + str(index + (0 if axis == 'x' else part.blocks))
                faces = fixture(model, direction)
                edges = BlockDepthTests().edges(model, direction, False)
                if damaged and name == 'Block 1':
                    faces[0]['cylinder']['radius'] += 1
                probes[name] = (faces, edges)
                if name not in missing:
                    bodies.extend([dict(name=name, closed=True)] *
                                  (2 if name in duplicate else 1))
        if extra:
            bodies.append(dict(name='Block 5', closed=True))
        def inspect(design, commands, out, name):
            if commands[0]['command'] == 'inspect.measure':
                return [{'bodies': bodies}]
            body = commands[0]['params']['body']
            faces, edges = probes[body]
            return [{'faces': faces}, {'edges': edges}]
        with patch.object(check, 'run_measure', side_effect=inspect) as runner:
            rows = check.check(part, 'fixture.sc', 'fixture-output').rows
        return rows, runner.call_count

    def test_mounting_patterns_for_every_size_without_rail_bodies(self):
        for model in SIZES:
            rows, calls = self.inspect_blocks(model)
            self.assertEqual(calls, 5)
            mounting = [r for r in rows if ' mounting ' in r[1]]
            self.assertIs(next(r[0] for r in rows if r[1] == 'assembly block count'), True)
            self.assertTrue(mounting)
            self.assertTrue(all(r[0] is True for r in mounting), mounting)
            # The hole adapter does not certify the rest of the block.
            self.assertIs(next(r[0] for r in rows if r[1] == 'block 1 H'), False)

    def test_missing_duplicate_and_wrong_holes_fail(self):
        for kwargs in ({'missing': ('Block 1',)},
                       {'duplicate': ('Block 1',)}, {'damaged': True}):
            rows, _ = self.inspect_blocks('AG25H', **kwargs)
            selected = [r for r in rows if r[1].startswith('block 1 ')]
            label = ('block 1 Y mounting 1 M' if kwargs.get('damaged')
                     else 'block 1 unique named body')
            self.assertIs(next(r[0] for r in selected if r[1] == label), False)
            if not kwargs.get('damaged'):
                self.assertIs(next(r[0] for r in rows
                                   if r[1] == 'assembly block count'), False)
            self.assertTrue(all(r[0] is True for r in rows
                                if r[1].startswith('block 2 ') and ' mounting ' in r[1]))

    def test_geometric_rows_replace_only_measured_summary_labels(self):
        for model in SIZES:
            rows, _ = self.inspect_blocks(model)
            names = {row[1] for row in rows}
            for index in range(1, 5):
                prefix = f'block {index} '
                for label in ('M', 'B', 'l', 'C'):
                    self.assertNotIn(prefix + label, names)
                for label in ('H', 'L', 'L1', 'K1', 'C3'):
                    self.assertIs(next(row[0] for row in rows
                                       if row[1] == prefix + label), False)

    def test_missing_blocks_keep_unmeasured_summary_requirements(self):
        rows, _ = self.inspect_blocks('AG25H', missing=('Block 1',))
        for label in ('M', 'B', 'l', 'C'):
            self.assertIs(next(row[0] for row in rows
                               if row[1] == 'block 1 ' + label), False)

    def test_unexpected_body_is_not_silently_ignored(self):
        rows, _ = self.inspect_blocks('AG25H', extra=True)
        self.assertIs(next(r[0] for r in rows
                           if r[1] == 'assembly unexpected bodies'), False)


class BlockIdentityTests(unittest.TestCase):
    def test_global_names_do_not_restart_on_second_rail(self):
        from vendors.hiwin.ag.guideway.src.check import block_slots
        for count in (1, 2, 3, 10):
            slots = block_slots(count)
            self.assertEqual([name for _, _, name in slots],
                             [f'Block {i}' for i in range(1, 2 * count + 1)])
            self.assertEqual([axis for axis, _, _ in slots],
                             ['x'] * count + ['y'] * count)

    def test_fourth_slot_cannot_reuse_third_body(self):
        fixture = LiveBlockInspectionTests()
        for model in SIZES:
            rows, calls = fixture.inspect_blocks(model)
            self.assertEqual(calls, 5)
            for index in range(1, 5):
                label = f'block {index} unique named body'
                self.assertIs(next(row[0] for row in rows if row[1] == label), True)
            for kwargs in ({'missing': ('Block 4',)},
                           {'missing': ('Block 4',), 'duplicate': ('Block 3',)}):
                rows, calls = fixture.inspect_blocks(model, **kwargs)
                self.assertIs(next(row[0] for row in rows
                                   if row[1] == 'block 4 unique named body'), False)
                self.assertIs(next(row[0] for row in rows
                                   if row[1] == 'block 4 L'), False)
                self.assertIs(next(row[0] for row in rows
                                   if row[1] == 'assembly block count'), False)
