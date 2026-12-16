"""Replay exact, sanitized trial measurements without a SolidCraft installation."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from vendors.misumi.scs.collar.src import check as checker
from vendors.misumi.scs.collar.src.collar import parse

FIXTURES = json.loads((Path(__file__).parent / 'fixtures/scs_real_replies.json').read_text())


def replay(code, fixture):
    def measure(design, commands, out, name):
        replies = []
        for command in commands:
            if command not in fixture['requests']:
                raise AssertionError('re-record the fixture: ' + str(command))
            replies.append(fixture['replies'][fixture['requests'].index(command)])
        return replies
    with patch.object(checker, 'run_measure', measure):
        return checker.check(parse(code), 'unused', 'unused').rows


class RealReplies(unittest.TestCase):
    def test_real_parts(self):
        for code in ('SCS10-10', 'SCSG10-10'):
            with self.subTest(code=code):
                self.assertEqual([r[1] for r in replay(code, FIXTURES[code]) if r[0] is False], [])

    def test_missing_second_body_requires_recording(self):
        with self.assertRaisesRegex(AssertionError, 're-record the fixture'):
            replay('SCSP10-10', FIXTURES['SCSP10-10'])

    def test_synthetic_corrected_three_hole_slit(self):
        fixture = copy.deepcopy(FIXTURES['PSCSGT8-8'])
        for face in fixture['replies'][1]['faces']:
            n = face.get('plane_normal')
            if n and abs(n[0]) > .99 and abs(abs(face['centroid'][0])-.75) < 1e-7:
                face['centroid'][1] = -abs(face['centroid'][1])
        self.assertEqual([r[1] for r in replay('PSCSGT8-8', fixture) if r[0] is False], [])

    def test_wrong_three_hole_slit_fails(self):
        rows = replay('PSCSGT8-8', FIXTURES['PSCSGT8-8'])
        self.assertIn('slit walls clamp side', [r[1] for r in rows if r[0] is False])

    def test_removed_features_fail_measured_rows(self):
        for code in ('SCS10-10', 'SCSG10-10', 'PSCSGT8-8'):
            fixture = copy.deepcopy(FIXTURES[code])
            if code == 'PSCSGT8-8':
                for face in fixture['replies'][1]['faces']:
                    n = face.get('plane_normal')
                    if n and abs(n[0]) > .99 and abs(abs(face['centroid'][0])-.75) < 1e-7:
                        face['centroid'][1] = -abs(face['centroid'][1])
            baseline = replay(code, fixture)
            reached = set()
            # Remove each physical face or edge independently, never edit a row.
            for reply_index, key in ((1, 'faces'), (2, 'edges')):
                for i in range(len(fixture['replies'][reply_index][key])):
                    changed = copy.deepcopy(fixture)
                    changed['replies'][reply_index][key].pop(i)
                    reached.update(r[1] for r in replay(code, changed) if r[0] is False)
            changed = copy.deepcopy(fixture)
            changed['replies'][0]['bodies'][0]['bbox']['max'][2] += 1
            reached.update(r[1] for r in replay(code, changed) if r[0] is False)
            changed['replies'][0]['bodies'][0]['closed'] = False
            reached.update(r[1] for r in replay(code, changed) if r[0] is False)
            for face in fixture['replies'][1]['faces']:
                changed = copy.deepcopy(fixture)
                if face.get('cylinder'):
                    radius = face['cylinder']['radius']
                    changed['replies'][1]['faces'] = [f for f in changed['replies'][1]['faces']
                        if not f.get('cylinder') or abs(f['cylinder']['radius']-radius) > 1e-7]
                elif face.get('plane_normal'):
                    axis = max(range(3), key=lambda i: abs(face['plane_normal'][i]))
                    at = face['centroid'][axis]
                    changed['replies'][1]['faces'] = [f for f in changed['replies'][1]['faces']
                        if not f.get('plane_normal') or abs(f['plane_normal'][axis]) < .99
                        or abs(f['centroid'][axis]-at) > 1e-7]
                reached.update(r[1] for r in replay(code, changed) if r[0] is False)
            for axis in (1, 2):
                changed = copy.deepcopy(fixture)
                for face in changed['replies'][1]['faces']:
                    c = face.get('cylinder')
                    if c and abs(c['axis'][0]) > .99:
                        c['origin'][axis] += .1
                reached.update(r[1] for r in replay(code, changed) if r[0] is False)
            if code == 'PSCSGT8-8':
                changed = copy.deepcopy(fixture)
                changed['replies'][1]['faces'].append({
                    'plane_normal': [1, 0, 0], 'centroid': [.75, 8, 4]})
                reached.update(r[1] for r in replay(code, changed) if r[0] is False)
            missing = {r[1] for r in baseline if r[0] is True} - reached
            self.assertEqual(missing, set())
