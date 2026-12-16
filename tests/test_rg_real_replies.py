"""Replay measured RG parts and damage geometry evidence for every PASS row."""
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


class RGRealReplies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = json.loads(FIXTURE.read_text())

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
                        self.assertEqual(reply, {'edges': []})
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
