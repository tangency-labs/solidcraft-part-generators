"""Coverage and failure semantics of the independent AG assembly ledger."""
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/ag/guideway/src'
SPEC = importlib.util.spec_from_file_location('ag_assembly_tests', ROOT / '__init__.py',
                                           submodule_search_locations=[str(ROOT)])
PACKAGE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PACKAGE
SPEC.loader.exec_module(PACKAGE)
from ag_assembly_tests.catalogue import SIZES, parse_catalogue
from ag_assembly_tests.assembly import evaluate
from ag_assembly_tests.rail import requirements


class AssemblyLedger(unittest.TestCase):
    def fixture(self, model):
        part = parse_catalogue(f'{model}2R1000/R1000Z0PII')
        block = {key: float(value) for key, value in SIZES[model].items()
                 if key not in ('model', 'source', 'page', 'status') and value != '-'}
        probes = {'blocks': [dict(block) for _ in range(4)]}
        for axis in ('x', 'y'):
            probes[axis] = requirements(part, axis)
            probes[axis]['hole_count'] = len(probes[axis]['centres'])
        return part, probes

    def test_every_printed_label_and_no_fabricated_mass(self):
        for model in SIZES:
            part, probes = self.fixture(model)
            rows = evaluate(part, probes).rows
            self.assertEqual(sum(r[0] == 'GAP' for r in rows), 2)
            self.assertTrue(all(r[0] is True or r[0] == 'GAP' for r in rows))
            labels = {r[1] for r in rows}
            for key in ('H', 'H1', 'N', 'L', 'L1', 'L2', 'K1', 'K2',
                        'B', 'B1', 'C3', 'C4', 'M', 'l', 'H2', 'H3', 'G'):
                for i in range(1, 5):
                    self.assertIn(f'block {i} {key}', labels)
            self.assertEqual('block 1 C' in labels, model.endswith('H'))
            missing = evaluate(part, {}).rows
            self.assertEqual(sum(r[0] == 'GAP' for r in missing), 2)
            self.assertTrue(all(r[0] is False for r in missing if 'mass' not in r[1]))

    def test_wrong_available_block_probe_fails_for_every_label(self):
        for model in SIZES:
            part, probes = self.fixture(model)
            for key in probes['blocks'][0]:
                if key in {'WR', 'HR', 'D', 'h', 'd', 'P'}:
                    continue
                with self.subTest(model=model, key=key):
                    probes['blocks'][0][key] += 1
                    self.assertTrue(any(r[0] is False for r in evaluate(part, probes).rows))
                    probes['blocks'][0][key] -= 1
            probes['blocks'].pop()
            self.assertTrue(any(r[0] is False and r[1] == 'assembly block count'
                                for r in evaluate(part, probes).rows))

    def test_bottom_mount_remains_gap(self):
        part, probes = self.fixture('AG25H')
        part = parse_catalogue('AG25H2T1000/R1000Z0PII')
        rows = evaluate(part, probes).rows
        self.assertTrue(any(r[0] == 'GAP' and r[1] == 'x bottom-mount rail' for r in rows))
        self.assertFalse(any(r[1].startswith('x rail') for r in rows))


    def test_incomplete_supplied_blocks_fail_instead_of_declaring_gaps(self):
        for model in SIZES:
            part, probes = self.fixture(model)
            for key in tuple(probes['blocks'][0]):
                if key in {'WR', 'HR', 'D', 'h', 'd', 'P'}:
                    continue
                with self.subTest(model=model, key=key):
                    value = probes['blocks'][0].pop(key)
                    rows = evaluate(part, probes).rows
                    row = next(r for r in rows if r[1] == 'block 1 ' + key)
                    self.assertIs(row[0], False)
                    probes['blocks'][0][key] = value
            for blocks in ([], [{} for _ in range(4)]):
                probes['blocks'] = blocks
                rows = evaluate(part, probes).rows
                self.assertTrue(any(r[0] is False for r in rows))
                self.assertFalse(any(r[0] == 'GAP' and r[1].startswith('block ')
                                     and r[1] != 'block mass' for r in rows))

    def test_missing_block_remains_failed_in_geometry_aggregation(self):
        from ag_assembly_tests.assembly import evaluate_geometry
        for model in SIZES:
            part, probes = self.fixture(model)
            probes['blocks'].pop()
            rows = evaluate_geometry(part, {'blocks': probes['blocks']}).rows
            for label in ('assembly block count', 'block 4 H', 'block 4 M'):
                self.assertIs(next(r[0] for r in rows if r[1] == label), False)

    def test_incomplete_rails_remain_failed_in_assembly(self):
        for model in SIZES:
            part, probes = self.fixture(model)
            for axis in ('x', 'y'):
                complete = probes[axis]
                probes[axis] = {}
                rows = evaluate(part, probes).rows
                rail_rows = [row for row in rows if row[1].startswith(axis + ' rail ')]
                self.assertTrue(rail_rows)
                self.assertTrue(all(row[0] is False for row in rail_rows))
                probes[axis] = complete

    def test_incomplete_dimension_ledger_fails_instead_of_gaps(self):
        from ag_assembly_tests.check import evaluate as dimensions, specifications
        for model in SIZES:
            full = {key: value for key, value, _ in specifications(model)}
            for key in full:
                with self.subTest(model=model, key=key):
                    incomplete = dict(full)
                    del incomplete[key]
                    rows = dimensions(model, incomplete).rows
                    self.assertIs(next(row[0] for row in rows if row[1] == key), False)
                    self.assertEqual(sum(row[0] == 'GAP' for row in rows), 2)

    def test_live_block_length_replaces_summary_and_missing_bounds_fail(self):
        from ag_assembly_tests.assembly import evaluate_geometry
        for model in SIZES:
            part, probes = self.fixture(model)
            for axis in ('x', 'y'):
                coordinate = 0 if axis == 'x' else 1
                lo, hi = [5., 7., 11.], [6., 8., 12.]
                hi[coordinate] = lo[coordinate] + float(SIZES[model]['L'])
                body = {'closed': True, 'bbox': {'min': lo, 'max': hi}}
                for valid in (True, False):
                    if not valid:
                        body.pop('bbox')
                    probes['block_geometry'] = [(axis, {'body': body, 'faces': []})]
                    rows = evaluate_geometry(part, probes).rows
                    length = [r for r in rows if r[1] == 'block 1 L']
                    with self.subTest(model=model, axis=axis, valid=valid):
                        self.assertEqual(len(length), 1)
                        self.assertIs(length[0][0], valid)
