"""Replay measured RG parts and damage geometry evidence for every PASS row.

The replies were recorded from version 0.1.1, before the rail, the RGW
underside and the end caps were corrected. known_failures lists the rows that report its shape.
It also has the RGW center holes threaded down to the rail channel with no wider bore under them. p.168 draws a short thread over a
wider bore, so the recorded shape fails the two center thread depth rows and the three rows of each center bore, per block. Those rows
cannot take part in the damage faults here; test_hiwin_rg_port.py and test_rg_rim_depth.py hold their passing and failing cases.
"""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from runtime import registry

FIXTURE = Path(__file__).parent/'fixtures/rg_real_replies.json'


def edit(replies, path, value):
    target = replies
    for key in path[:-1]:
        target = target[key]
    old = target[path[-1]]
    target[path[-1]] = value
    return target, old


LEFT = ' T side step left, seen from the nipple end (+Y)'
RIGHT = ' right side wall from the center plane, seen from the nipple end (-Y)'


def drawn_right_wall(record):
    """The recording is of the step on both walls. Turn it into the drawn shape: the right wall, seen from the nipple end (-Y), runs
    at W/2 and has no ledge. Faces keep their places in the lists, so the recorded faults still point at them."""
    record = copy.deepcopy(record)
    boxes = {b['name']: b['bbox'] for reply in record['replies'] if 'bodies' in reply for b in reply['bodies']}
    added, rows = [], []
    for i, request in enumerate(record['requests']):
        name = request['params'].get('body', '')
        if request['command'] != 'model.faces' or not (name.startswith('Block ') and name.removeprefix('Block ').isdigit()):
            continue
        lo, hi = boxes[name]['min'], boxes[name]['max']
        for j, face in enumerate(record['replies'][i]['faces']):
            normal, at = face.get('plane_normal'), face.get('centroid')
            if not normal or at[1]-(lo[1]+hi[1])/2 > -.3*(hi[1]-lo[1]):
                continue
            if normal[1] < -.999 and at[1] > lo[1]+.005:
                added.append(dict(path=[i, 'faces', j, 'centroid', 1], value=at[1], rows=[name+RIGHT]))
                at[1] = lo[1]
                rows.append(name+RIGHT)
            elif normal[2] < -.999 and lo[2]+.005 < at[2] < hi[2]-.005 and at[1] < lo[1]+.02*(hi[1]-lo[1]):
                at[2] = lo[2]
    for fault in record['faults']:
        fault['rows'] = list(dict.fromkeys(
            row[:row.index(' T ')]+LEFT if row.endswith(' side step') else row for row in fault['rows']))
    record['faults'] += added
    assert len(rows) == len(added)
    return record


class RGRealReplies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recorded = json.loads(FIXTURE.read_text())
        cls.records = {code: drawn_right_wall(record) for code, record in cls.recorded.items()}

    def test_the_recorded_two_sided_step_fails_the_right_wall(self):
        for code, record in self.recorded.items():
            rows = {r[1]: r[0] for r in self.replay(code, record, record['replies'])}
            with self.subTest(code=code):
                walls = [ok for name, ok in rows.items() if name.endswith(RIGHT)]
                self.assertEqual(walls, [False]*registry.find(code).parse(code).n_blocks)

    def test_fixture_contract(self):
        self.assertLessEqual(FIXTURE.stat().st_size, 200_000)
        self.assertEqual(set(self.records), {
            'RGH25CA', 'RGR25R1000', 'RGW25CC', 'RGW25CC2R640ZAH'})

        def precision(value):
            if isinstance(value, float):
                self.assertEqual(value, round(value, 9))
            elif isinstance(value, dict):
                for item in value.values():
                    precision(item)
            elif isinstance(value, list):
                for item in value:
                    precision(item)

        for code, record in self.records.items():
            with self.subTest(code=code):
                self.assertEqual(len(record['requests']), len(record['replies']))
                for request, reply in zip(record['requests'], record['replies']):
                    if request['command'] == 'model.faces':
                        self.assertEqual(set(reply), {'faces'})
                        for face in reply['faces']:
                            self.assertLessEqual(set(face),
                                                 {'plane_normal', 'centroid', 'cylinder'})
                    elif request['command'] == 'model.edges':
                        self.assertEqual(set(reply), {'edges'})
                        for edge in reply['edges']:
                            self.assertEqual(set(edge), {'start', 'mid', 'end'})
                    elif 'items' in request['params']:
                        self.assertEqual(set(reply), {'distance_mm'})
                    else:
                        self.assertEqual(set(reply), {'bodies'})
                        for body in reply['bodies']:
                            self.assertEqual(set(body),
                                             {'name', 'bbox', 'closed', 'volume_mm3'})
                precision(record['replies'])

    def replay(self, code, record, replies, requests=None):
        generator = registry.find(code)
        # Patch the checker's imported function, so no CLI or model is needed.
        import sys
        module = sys.modules[generator.entry('check').__module__]

        def measure(design, commands, out, name):
            if requests is not None:
                self.assertEqual(commands, requests,
                                 'Measurement requests changed; re-record the fixture')
            else:
                self.assertEqual(commands, record['current_requests'],
                                 'Measurement requests changed; re-record the fixture')
            return copy.deepcopy(replies)

        with patch.object(module, 'run_measure', side_effect=measure):
            return generator.check(generator.parse(code), 'unused.sc', 'unused').rows

    def test_real_parts_and_every_measured_row(self):
        for code, record in self.records.items():
            with self.subTest(code=code):
                replies = record['replies']
                baseline = self.replay(code, record, replies)
                self.assertEqual([r[1] for r in baseline if r[0] is False],
                                 record['known_failures'])
                required = {r[1] for r in baseline if r[0] is True}
                reached = set()
                self.assertEqual({r[1] for r in baseline if isinstance(r[0], str)},
                                 set(record['declarations']))
                for fault in record['faults']:
                    path, value = fault['path'], fault['value']
                    with self.subTest(feature=path):
                        damaged = copy.deepcopy(replies)
                        target, old = edit(damaged, path, value)
                        self.assertNotEqual(old, value, 'Fault must change a feature')
                        self.assertTrue(fault['rows'])
                        self.assertLessEqual(set(fault['rows']), required)
                        rows = self.replay(code, record, damaged)
                        failed = {r[1] for r in rows if r[0] is False}
                        self.assertTrue(set(fault['rows']) <= failed,
                                        f"{code}: feature {path} missed {set(fault['rows'])-failed}")
                        reached.update(fault['rows'])
                self.assertEqual(required-reached, set(),
                                 'Rows insensitive to damaged feature evidence')

    def test_pitch_uses_measured_axes_when_diameters_are_wrong(self):
        record = self.records['RGR25R1000']
        replies = copy.deepcopy(record['replies'])
        index = next(i for i, request in enumerate(record['requests'])
                     if request == {'command': 'model.faces', 'params': {'body': 'Rail'}})
        for face in replies[index]['faces']:
            if face.get('cylinder'):
                face['cylinder']['radius'] += .05
        rows = self.replay('RGR25R1000', record, replies)
        pitch = [r for r in rows if r[1].startswith(('rail P interval', 'rail E '))]
        diameters = [r for r in rows if r[1].endswith('diameter')
                     and r[1].startswith(('rail d ', 'rail D '))]
        self.assertTrue(pitch)
        self.assertTrue(diameters)
        self.assertTrue(all(r[0] is True for r in pitch))
        self.assertTrue(all(r[0] is False for r in diameters))

    def test_changed_request_requires_recording(self):
        code, record = next(iter(self.records.items()))
        requests = copy.deepcopy(record['requests'])
        requests[0]['params']['unexpected'] = True
        with self.assertRaisesRegex(AssertionError, 're-record the fixture'):
            self.replay(code, record, record['replies'], requests)

    def test_shape_of_version_0_1_1_fails(self):
        """Real parts: a rail base of 0.893 WR and one flat land at H-T1 per side."""
        for code, record in self.records.items():
            rows = {r[1]: r[0] for r in self.replay(code, record, record['replies'])}
            part = registry.find(code).parse(code)
            with self.subTest(code=code):
                if part.kind != 'block':
                    self.assertIs(rows['WR at the rail base'], False)
                pockets = [ok for name, ok in rows.items() if ' pocket ' in name]
                slopes = [ok for name, ok in rows.items() if 'underside slope' in name]
                blocks = part.n_blocks if part.series == 'RGW' else 0
                self.assertEqual((len(pockets), len(slopes)), (20*blocks, 2*blocks))
                self.assertFalse(any(pockets+slopes))
                # The end caps had the full W and H of the block.
                caps = [ok for name, ok in rows.items() if ' end cap width' in name or ' end cap top ' in name]
                self.assertEqual(caps, [False]*4*part.n_blocks)


if __name__ == '__main__':
    unittest.main()
