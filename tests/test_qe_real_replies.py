"""Replay recorded SolidCraft inspections; mutate features, never check rows."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from vendors.hiwin.qe.guideway.src import check
from vendors.hiwin.qe.guideway.src.guideway import parse

FIXTURE = json.loads((Path(__file__).parent / 'fixtures/qe_real_replies.json').read_text())


def rounded(value):
    if isinstance(value, float):
        return round(value, 9)
    if isinstance(value, list):
        return [rounded(v) for v in value]
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    return value


def replay(code, probes, strict=True):
    used = set()

    def measure(design, commands, out, name):
        if name not in probes:
            raise AssertionError(f'{name}: re-record the fixture')
        if strict and rounded(commands) != rounded(probes[name]['commands']):
            raise AssertionError(f'{name}: requests changed; re-record the fixture')
        used.add(name)
        return copy.deepcopy(probes[name]['replies'])

    with patch.object(check, 'run_measure', side_effect=measure), patch.object(
            check, 'save_assembly_diagnostic'):
        rows = check.check(parse(code), None, None).rows
    if strict:
        assert used == set(probes), 'Unused requests; re-record the fixture'
    return {row[1]: row[0] for row in rows}


def cases(code):
    """Feature paths and the rows sharing each feature or its datum."""
    assembly = '2R' in code
    flange = code.startswith('QEW')
    block = 'qe-block-Block1' if assembly else 'qe-block'
    whole = 'qe-assembly' if assembly else block
    steel = 10 if assembly else 5
    cap = 'qe-cap-A-Block1' if assembly else 'qe-cap-A'
    hole = 18 if flange else 15
    def body(index, side, axis):
        return (whole, 0, 'bodies', index, 'bbox', side, axis)
    def face(index, *tail):
        return (block, 1, 'faces', index, *tail)
    yield [body(steel, 'max', 2)], {'H', 'T', 'T1', 'H2', 'H3'}
    yield [body(steel, 'min', 2)], {'H1'}
    # Move both sides outward together, preserving the assembly center.
    yield [body(steel, 'min', 0), body(steel, 'max', 0)], {'W', 'N', 'B1', 'K1', 'H2'}
    yield [body(steel, 'min', 1)], {'L1', 'K2', 'C', 'L', 'T', 'T1', 'K1'}
    yield [body(3, 'max', 1)], {'L'}
    yield [body(0, 'min', 1)], {'L_max'}
    yield [body(4, 'min', 1)], {'G'}
    yield [face(hole, 'cylinder', 'radius')], {'hole_d'}
    yield [face(hole, 'cylinder', 'origin', 0)], {'B', 'B1'}
    yield [face(hole, 'cylinder', 'origin', 1)], {'C'}
    yield [face(1, 'centroid', 0)], {'N'}
    yield [face(5 if flange else 7, 'centroid', 2)], {'T'}
    if flange:
        yield [face(9, 'centroid', 2)], {'T1'}
    else:
        depth = 'qe-block-depth-Block1' if assembly else 'qe-block-depth'
        yield [(depth, 0, 'distance_mm')], {'hole_depth'}
    for index, axis, rows in [(16, 1, {'K1'}), (18, 1, {'K2', 'H3'}),
                               (18, 2, {'K2', 'H3'}), (22, 2, {'H2'})]:
        yield [(cap, 0, 'faces', index, 'cylinder', 'origin', axis)], rows
    if assembly:
        yield [body(12, 'min', 2)], {'HR'}
        yield [body(12, 'min', 1)], {'rail_length', 'E'}
        yield [body(12, 'min', 0), body(12, 'max', 0)], {'WR'}
        rail = 'qe-rail-Rail'
        yield [(rail, 1, 'faces', 6, 'cylinder', 'radius')], {'d'}
        yield [(rail, 1, 'faces', 8, 'cylinder', 'radius')], {'D'}
        yield [(rail, 1, 'faces', i, 'cylinder', 'origin', 1)
               for i in (6, 8)], {'P', 'E'}
        yield [('qe-rail-depth-Rail', 0, 'distance_mm')], {'h'}


def mutate(probes, path, delta):
    result = copy.deepcopy(probes)
    node = result[path[0]]['replies']
    for key in path[1:-1]:
        node = node[key]
    node[path[-1]] += delta
    return result


class RealReplies(unittest.TestCase):
    def test_all_real_codes(self):
        for code, probes in FIXTURE.items():
            with self.subTest(code=code):
                self.assertFalse([k for k, v in replay(code, probes).items() if v is False])

    def test_every_numeric_row_rejects_a_wrong_feature(self):
        for code, probes in FIXTURE.items():
            baseline = replay(code, probes)
            pending = {name for name, status in baseline.items() if status is True}
            for paths, allowed in cases(code):
                changed = probes
                for i, path in enumerate(paths):
                    delta = -.1 if len(paths) == 2 and path[-2] == 'min' else .1
                    changed = mutate(changed, path, delta)
                result = replay(code, changed, strict=False)
                failed = {name for name, status in result.items() if status is False}
                with self.subTest(code=code, feature=paths):
                    self.assertTrue(failed, 'Wrong feature was accepted')
                    self.assertLessEqual(failed, allowed)
                pending -= failed
            self.assertEqual(set(), pending, code)

    def test_new_requests_require_recording(self):
        code = next(iter(FIXTURE))
        probes = copy.deepcopy(FIXTURE[code])
        next(iter(probes.values()))['commands'] = []
        with self.assertRaisesRegex(AssertionError, 're-record the fixture'):
            replay(code, probes)
