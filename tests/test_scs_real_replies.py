"""Replay exact, sanitized trial measurements without a SolidCraft installation."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from tests.scs_seats import open_seats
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


def synthetic_split():
    """Complete the missing half synthetically; never label this real evidence."""
    fixture = copy.deepcopy(FIXTURES['SCSP10-10'])
    faces = []
    for original in fixture['replies'][1]['faces']:
        cylinder = original.get('cylinder')
        # The opposite half has clamp threads instead of clearance/head seats.
        if cylinder and abs(cylinder['axis'][0]) > .99:
            continue
        if original.get('plane_normal') and original['centroid'][0] > 1:
            continue
        face = copy.deepcopy(original)
        face['centroid'][0] *= -1
        if face.get('plane_normal'):
            face['plane_normal'][0] *= -1
        faces.append(face)
    for y in (-9, 9):
        faces.append({'cylinder': {'axis': [1, 0, 0],
                                   'origin': [-.75, y, 5], 'radius': 2}})
    edges = copy.deepcopy(fixture['replies'][2]['edges'])
    for edge in edges:
        for key in ('start', 'mid', 'end'):
            edge[key][0] *= -1
    for command, reply in [('model.faces', {'faces': faces}),
                            ('model.edges', {'edges': edges})]:
        fixture['requests'].append({'command': command,
                                    'params': {'body': 'Collar (1)'}})
        fixture['replies'].append(reply)
    return fixture


def opened(code, fixture=None):
    """The recorded collar with calculated open seats (shape revision 2); the recording itself has the released round ones."""
    return open_seats(fixture or FIXTURES[code], parse(code).spec)


class RealReplies(unittest.TestCase):
    def test_real_parts(self):
        for code, fixture in (('SCS10-10', FIXTURES['SCS10-10']), ('SCSG10-10', opened('SCSG10-10'))):
            with self.subTest(code=code):
                self.assertEqual([r[1] for r in replay(code, fixture) if r[0] is False], [])

    def test_the_released_collar_fails_only_its_seats_and_the_mirrored_screw(self):
        rows = replay('SCSG10-10', FIXTURES['SCSG10-10'])
        self.assertEqual({r[1] for r in rows if r[0] is False},
                         {f'd2 seat {what} {side}' for what in ('walls', 'mouth') for side in ('left', 'right')} | {'Y'})
        self.assertEqual([r[3] for r in rows if r[1] == 'Y'], [r[3] for r in rows if r[1] == 'Y' and '-' in str(r[3])])

    def test_missing_second_body_requires_recording(self):
        with self.assertRaisesRegex(AssertionError, 're-record the fixture'):
            replay('SCSP10-10', FIXTURES['SCSP10-10'])

    def test_synthetic_split_two_body_measurements(self):
        fixture = synthetic_split()
        self.assertEqual([r[1] for r in replay('SCSP10-10', fixture)
                          if r[0] is False], [])
        for index in (0, 1):
            changed = copy.deepcopy(fixture)
            changed['replies'][0]['bodies'][index]['closed'] = False
            self.assertIn('inserted closed bodies',
                          [r[1] for r in replay('SCSP10-10', changed) if r[0] is False])

    def test_synthetic_corrected_three_hole_slit(self):
        fixture = opened('PSCSGT8-8')
        for face in fixture['replies'][1]['faces']:
            n = face.get('plane_normal')
            if n and abs(n[0]) > .99 and abs(abs(face['centroid'][0])-.75) < 1e-7:
                face['centroid'][1] = -abs(face['centroid'][1])
        self.assertEqual([r[1] for r in replay('PSCSGT8-8', fixture) if r[0] is False], [])

    def test_wrong_three_hole_slit_fails(self):
        rows = replay('PSCSGT8-8', opened('PSCSGT8-8'))
        self.assertIn('slit walls clamp side', [r[1] for r in rows if r[0] is False])

    def test_removed_features_fail_measured_rows(self):
        for code in ('SCS10-10', 'SCSG10-10', 'PSCSGT8-8', 'SCSP10-10'):
            fixture = (synthetic_split() if code == 'SCSP10-10' else
                       copy.deepcopy(FIXTURES[code]) if code == 'SCS10-10' else opened(code))
            if code == 'PSCSGT8-8':
                for face in fixture['replies'][1]['faces']:
                    n = face.get('plane_normal')
                    if n and abs(n[0]) > .99 and abs(abs(face['centroid'][0])-.75) < 1e-7:
                        face['centroid'][1] = -abs(face['centroid'][1])
            baseline = replay(code, fixture)
            reached = set()
            # Remove each physical face or edge independently, never edit a row.
            for reply_index, key in [(i, key) for i, reply in enumerate(fixture['replies'])
                                     for key in ('faces', 'edges') if key in reply]:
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
            if code == 'SCSP10-10':
                for sign in (-1, 1):
                    changed = copy.deepcopy(fixture)
                    for reply in changed['replies']:
                        for edge in reply.get('edges', []):
                            for key in ('start', 'mid', 'end'):
                                point = edge[key]
                                if sign * point[1] > 0 and abs(abs(point[0]) - .75) < 1e-7:
                                    point[0] += .1
                    reached.update(r[1] for r in replay(code, changed) if r[0] is False)
                for radius in (5.015, 15):
                    changed = copy.deepcopy(fixture)
                    for reply in changed['replies']:
                        if 'faces' in reply:
                            reply['faces'] = [f for f in reply['faces'] if not f.get('cylinder')
                                or abs(f['cylinder']['radius'] - radius) > 1e-7]
                    reached.update(r[1] for r in replay(code, changed) if r[0] is False)
                for axis in (1, 2):
                    changed = copy.deepcopy(fixture)
                    for reply in changed['replies']:
                        for face in reply.get('faces', []):
                            c = face.get('cylinder')
                            if c and abs(c['axis'][0]) > .99:
                                c['origin'][axis] += .1
                    reached.update(r[1] for r in replay(code, changed) if r[0] is False)
            missing = {r[1] for r in baseline if r[0] is True} - reached
            self.assertEqual(missing, set())
