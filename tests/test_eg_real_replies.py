"""Replay CI kernel measurements and require feature defects to reach every pass."""
import copy
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

from vendors.hiwin.eg.guideway.src import catalogue, check

FIXTURE = Path(__file__).parent / 'fixtures/eg_real_replies.json'


def feature_defects(replies):
    """One measured feature at a time; no catalog sizes or report rows are edited.

    Cylinder walls on the same axis move together, including both counterbore
    steps. Radius defects affect only one wall; removal removes the whole bore.
    Bounds represent the measured body's extreme faces. Distance replies
    represent the separation of the selected faces (a ledge or blind floor).
    """
    for i, reply in enumerate(replies):
        if 'distance_mm' in reply:
            bad = copy.deepcopy(replies)
            bad[i]['distance_mm'] += .1
            yield f'reply {i}: floor shifted 0.1 mm', bad
        for j, body in enumerate(reply.get('bodies', [])):
            for side in ('min', 'max'):
                for axis in range(3):
                    bad = copy.deepcopy(replies)
                    bad[i]['bodies'][j]['bbox'][side][axis] += .1
                    yield f'{body["name"]}: {side} face {axis} shifted 0.1 mm', bad
        faces = reply.get('faces', [])
        groups = {}
        for j, face in enumerate(faces):
            c = face.get('cylinder')
            if not c:
                continue
            axis = max(range(3), key=lambda a: abs(c['axis'][a]))
            # Real walls are axis aligned; group split walls and coaxial steps
            # by transverse location rather than by an expected diameter.
            key = (axis, tuple(round(v, 6) for a, v in enumerate(c['origin']) if a != axis))
            groups.setdefault(key, []).append(j)
        for (along, location), indices in groups.items():
            name = f'reply {i}: bore {along}, {location}'
            bad = copy.deepcopy(replies)
            bad[i]['faces'] = [f for j, f in enumerate(bad[i]['faces']) if j not in indices]
            yield name+' removed', bad
            for axis in range(3):
                if axis == along:
                    continue
                bad = copy.deepcopy(replies)
                for j in indices:
                    bad[i]['faces'][j]['cylinder']['origin'][axis] += .1
                yield name+f' shifted axis {axis} by 0.1 mm', bad
            radii = {faces[j]['cylinder']['radius'] for j in indices}
            for radius in sorted(radii):
                bad = copy.deepcopy(replies)
                for j in indices:
                    if math.isclose(faces[j]['cylinder']['radius'], radius, abs_tol=1e-9):
                        bad[i]['faces'][j]['cylinder']['radius'] += .05
                yield name+f' radius {radius} increased 0.05 mm', bad


# The recordings are of shape revision 1 and keep only the cylinder faces. That revision fails the rows revision 2 changed:
# the EGH step starts below T and is on both sides (p.57), and an EGW block has no step at all (pp.58-59).
RIGHT = 'steps on the right side seen from the nipple end (-Y)'
T_ROW = 'T, left side seen from the nipple end (+Y)'
DEPTH = 'side step depth, left side seen from the nipple end (+Y)'


def with_the_released_step_faces(code, record):
    """The recorded replies plus the step faces of an EGH steel body as released: 45 degrees, on both sides."""
    replies = copy.deepcopy(record['replies'])
    part = catalogue.parse(code)
    if part.series != 'EGH' or not part.block:
        return replies
    boxes = {body['name']: body['bbox'] for body in replies[0]['bodies']}
    depth = part.block['W']*check.STEP_RATIO
    for command, reply in zip(record['commands'], replies):
        name = command.get('params', {}).get('body', '')
        if command['command'] == 'model.faces' and name in boxes and name.count(' ') == 1:
            lo, hi = boxes[name]['min'], boxes[name]['max']
            z = hi[2]-(hi[2]-lo[2])*10.737/34.8291-depth/2
            reply['faces'] += [dict(plane_normal=[0, s*.707106781, -.707106781],
                                    centroid=[(lo[0]+hi[0])/2, (hi[1]-depth/2) if s > 0 else (lo[1]+depth/2), z])
                               for s in (1, -1)]
    return replies


class EGRealReplies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = json.loads(FIXTURE.read_text())

    def replay(self, code, record, replies):
        def measure(design, commands, out, name):
            self.assertEqual(name, 'eg-envelope', 're-record the fixture: measurement name changed')
            def rounded(value):
                if isinstance(value, float):
                    return round(value, 9)
                if isinstance(value, list):
                    return [rounded(v) for v in value]
                if isinstance(value, dict):
                    return {k: rounded(v) for k, v in value.items()}
                return value
            self.assertEqual(rounded(commands), record['commands'],
                             're-record the fixture: requests changed')
            self.assertEqual(len(commands), len(replies), 're-record the fixture: reply count changed')
            return replies
        with patch.object(check, 'run_measure', side_effect=measure):
            return check.check(catalogue.parse(code), None, None).rows

    def test_recorded_parts_and_feature_defects(self):
        self.assertEqual(set(self.records), {'EGH20CA', 'EGW15CBZAP', 'EGR25R640', 'EGH25SA2R460ZBP'})
        self.assertLessEqual(FIXTURE.stat().st_size, 200_000)
        for code, record in self.records.items():
            with self.subTest(code=code):
                replies = with_the_released_step_faces(code, record)
                rows = self.replay(code, record, replies)
                part = catalogue.parse(code)
                wrong = {'EGH': (T_ROW, RIGHT), 'EGW': (DEPTH, T_ROW)}.get(part.series, ()) if part.block else ()
                self.assertEqual(sorted(r[1] for r in rows if r[0] is False),
                                 sorted(f'Block {i+1} {label}' for i in range(part.n_blocks) for label in wrong))
                # A count of zero faces has no recorded face to damage; SideStep in the revision tests covers the mirrored shape.
                expected = {r[1] for r in rows if r[0] is True and not (part.series == 'EGW' and r[1].endswith(RIGHT))}
                witnesses = {}
                for feature, bad in feature_defects(replies):
                    mutated = self.replay(code, record, bad)
                    self.assertEqual([r[1] for r in rows], [r[1] for r in mutated], feature)
                    # Removal proves counts, but dimensions must also reject a
                    # present feature with the wrong size or position.
                    for row in mutated:
                        if row[0] is False and (not feature.endswith(' removed') or 'count' in row[1]):
                            witnesses.setdefault(row[1], feature)
                for label in sorted(expected):
                    with self.subTest(row=label):
                        self.assertIn(label, witnesses,
                                      'Wrong feature escaped detection; add a feature mutation or fix the checker')

    def test_changed_request_requires_recording(self):
        code, record = next(iter(self.records.items()))
        record = copy.deepcopy(record)
        record['commands'][0]['params']['unexpected'] = True
        with self.assertRaisesRegex(AssertionError, 're-record the fixture'):
            self.replay(code, record, record['replies'])

    def test_missing_reply_requires_recording(self):
        for code, record in self.records.items():
            with self.subTest(code=code):
                with self.assertRaisesRegex(AssertionError, 're-record the fixture: reply count'):
                    self.replay(code, record, record['replies'][:-1])

    def test_fixture_contains_only_consumed_fields(self):
        def validate_numbers(value):
            if isinstance(value, float):
                self.assertEqual(value, round(value, 9))
            elif isinstance(value, dict):
                for child in value.values():
                    validate_numbers(child)
            elif isinstance(value, list):
                for child in value:
                    validate_numbers(child)

        for code, record in self.records.items():
            with self.subTest(code=code):
                validate_numbers(record)
                self.assertEqual(len(record['commands']), len(record['replies']))
                for reply in record['replies']:
                    self.assertIn(set(reply).pop(), ('bodies', 'faces', 'distance_mm'))
                    self.assertEqual(len(reply), 1)
                    for body in reply.get('bodies', []):
                        self.assertEqual(set(body), {'name', 'bbox', 'volume_mm3'})
                    for face in reply.get('faces', []):
                        self.assertLessEqual(set(face), {'cylinder'})
                        if 'cylinder' in face:
                            self.assertEqual(set(face['cylinder']), {'axis', 'origin', 'radius'})
