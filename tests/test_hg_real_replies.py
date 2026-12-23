"""Replay captured SolidCraft measurements and damage individual measured features."""
import copy
import importlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

CHECK = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
FIXTURE = Path(__file__).parent / 'fixtures/hg_real_replies.json'


def replay(code, records):
    def measure(design, commands, out, name):
        if name not in records:
            raise AssertionError('Measurement request changed: re-record the fixture')
        recorded = records[name]
        if any(c not in recorded['request'] for c in commands):
            raise AssertionError('Measurement request changed: re-record the fixture')
        return [recorded['reply'][recorded['request'].index(c)] for c in commands]
    with patch.object(CHECK, 'run_measure', measure):
        return CHECK.check(CHECK.parse(code), None, None).rows


# The recordings are of shape revision 1, which steps in on both sides. p.38-42 step in on the left only, so on them
# every block fails its right-hand row and nothing else: the proof that the released shape fails.
RIGHT = 'steps on the right side seen from the nipple end (-Y)'


def row_name(name):
    """A row name of hg_real_mutations.json as the checker names it now; +Y is the left seen from the nipple end."""
    return name.replace('T side 1', 'T, left side seen from the nipple end (+Y)').replace('T side -1', RIGHT)


def mutations(records):
    """Move bounds, cylinder axes, or complete edge boundaries; remove features."""
    bodies = records['hg-envelope']['reply'][0]['bodies']
    for i, body in enumerate(records['hg-envelope']['reply'][0]['bodies']):
        if '_Block' in body['name']:
            yield [('hg-envelope', ('reply', 0, 'bodies'), bodies[:i]+bodies[i+1:])]
        for side in ('min', 'max'):
            for axis in range(3):
                yield [('hg-envelope', ('reply', 0, 'bodies', i, 'bbox', side, axis),
                        body['bbox'][side][axis]+.1)]
    for i, result in enumerate(records['hg-mounting']['reply']):
        for j, face in enumerate(result['faces']):
            if not face.get('cylinder'):
                continue
            c = face['cylinder']
            # Split faces on the same physical cylinder move together.
            indices = [k for k, f in enumerate(result['faces'])
                       if f.get('cylinder') and
                       abs(f['cylinder']['radius']-c['radius']) < 1e-8 and
                       all(abs(f['cylinder']['origin'][a]-c['origin'][a]) < 1e-8
                           for a in range(3) if abs(c['axis'][a]) < .999)]
            if j != indices[0]:
                continue
            for field, axis, delta in [('radius', None, .05)] + [
                    ('origin', a, .1) for a in range(3) if abs(c['axis'][a]) < .999]:
                selected = indices if axis is None else [k for k, f in enumerate(result['faces'])
                    if f.get('cylinder') and all(
                        abs(f['cylinder']['origin'][a]-c['origin'][a]) < 1e-8
                        for a in range(3) if abs(c['axis'][a]) < .999)]
                yield [('hg-mounting', ('reply', i, 'faces', k, 'cylinder', field)
                        + (() if axis is None else (axis,)),
                        result['faces'][k]['cylinder'][field] + delta if axis is None
                        else result['faces'][k]['cylinder'][field][axis] + delta)
                       for k in selected]
            yield [('hg-mounting', ('reply', i, 'faces', k), {}) for k in indices]
    for i, result in enumerate(records['hg-depths']['reply']):
        for j, edge in enumerate(result['edges']):
            if abs(edge['start'][0]-edge['end'][0]) > 1:
                yield [('hg-depths', ('reply', i, 'edges'),
                        result['edges'][:j]+result['edges'][j+1:])]
        # A boundary at one height or one side is a feature, even when split
        # into several edges. Move all its samples together.
        for axis in (1, 2):
            levels = sorted(set(e['start'][axis] for e in result['edges']
                                if all(abs(e[k][axis]-e['start'][axis]) < 1e-8
                                       for k in ('mid', 'end'))))
            for level in levels:
                edits = []
                for j, e in enumerate(result['edges']):
                    if all(abs(e[k][axis]-level) < 1e-8 for k in ('start', 'mid', 'end')):
                        edits.extend(('hg-depths', ('reply', i, 'edges', j, k, axis),
                                      e[k][axis]+.1) for k in ('start', 'mid', 'end'))
                yield edits


def apply(records, edits):
    for name, path, value in edits:
        item = records[name]
        for key in path[:-1]:
            item = item[key]
        item[path[-1]] = value


class RealRepliesTests(unittest.TestCase):
    def test_real_parts(self):
        for code, records in json.loads(FIXTURE.read_text()).items():
            with self.subTest(code=code):
                rows = replay(code, records)
                self.assertTrue(rows)
                part = CHECK.parse(code)
                blocks = 0 if part.kind == 'rail' else part.n_blocks
                self.assertEqual([r[1] for r in rows if r[0] is False],
                                 [f'block {i} {RIGHT}' for i in range(1, blocks+1)])

    def test_every_measured_row_rejects_a_damaged_feature(self):
        cases = json.loads(FIXTURE.with_name('hg_real_mutations.json').read_text())
        for code, records in json.loads(FIXTURE.read_text()).items():
            baseline = replay(code, records)
            covered = set()
            for case in cases[code]:
                damaged = copy.deepcopy(records)
                apply(damaged, case['edits'])
                failed = {r[1] for r in replay(code, damaged) if r[0] is False}
                names = {row_name(name) for name in case['rows']}
                with self.subTest(code=code, rows=case['rows']):
                    self.assertTrue(names <= failed)
                covered.update(names)
            # Grid labels contain measured coordinates, which change under damage.
            def label(name):
                return name.split('mounting grid')[0]+'mounting grid' if 'mounting grid' in name else name
            self.assertLessEqual({label(r[1]) for r in baseline if r[0] is True},
                                 {label(name) for name in covered})

    def test_chamfered_profile_T_for_every_proof_block(self):
        for code, records in json.loads(FIXTURE.read_text()).items():
            part = CHECK.parse(code)
            rows = replay(code, records)
            measured = [r for r in rows if 'T, left side' in r[1]]
            with self.subTest(code=code):
                count = 0 if part.kind == 'rail' else part.n_blocks
                self.assertEqual(len(measured), count)
                self.assertTrue(all(r[0] is True for r in measured))

    def test_changed_request_requires_new_recording(self):
        for code, records in json.loads(FIXTURE.read_text()).items():
            records['hg-envelope']['request'] = []
            with self.assertRaisesRegex(AssertionError, 're-record the fixture'):
                replay(code, records)
