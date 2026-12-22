"""Replay CI's SolidCraft measurements; no model build or executable is needed.

Trial requests named the inserted body Shaft. Fixture requests use its ordering
code, matching current probes; all measured numbers come from the trial replies.
Only consumed reply fields are retained, rounded to nine decimal places.
"""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from runtime import registry

FIXTURE = Path(__file__).parent / 'fixtures/sfj_real_replies.json'


def mutations(replies):
    """Change one measured feature, leaving catalog inputs and rows untouched.

    Bbox coordinates move an envelope plane; areas change a flat or step wall;
    radii change a cylindrical wall. Thread removal removes that feature alone.
    Multiple failures are permitted because rows share these measured features.
    """
    def walk(value, path=()):
        if isinstance(value, dict):
            for key, child in value.items():
                yield from walk(child, path + (key,))
        elif isinstance(value, list):
            if path and path[-1] == 'threads':
                for i in range(len(value)):
                    yield path + (i,), 'remove', None
            for i, child in enumerate(value):
                yield from walk(child, path + (i,))
        elif isinstance(value, bool):
            yield path, 'set', not value
        elif isinstance(value, (int, float)):
            # Avoid changing the orientation of a thread into an invalid vector.
            if 'axis' in path:
                return
            delta = .05 if 'radius' in path else 1 if 'area_mm2' in path else .1
            if 'volume_mm3' in path:
                delta = 10
            yield path, 'set', value + delta
    for path, operation, value in walk(replies):
        changed = deepcopy(replies)
        target = changed
        for key in path[:-1]:
            target = target[key]
        if operation == 'remove':
            del target[path[-1]]
        else:
            target[path[-1]] = value
        yield path, changed


class RealReplies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = json.loads(FIXTURE.read_text())

    def replay(self, code, record, replies=None):
        generator = registry.find(code)
        def measure(design, commands, out, name):
            self.assertEqual(commands, record['requests'],
                             'Measurement requests changed: re-record the fixture')
            return deepcopy(record['replies'] if replies is None else replies)
        with patch.object(generator.module('check'), 'run_measure', measure):
            return generator.check(generator.parse(code), 'unused.sc', 'unused').rows

    def test_real_parts_and_every_checked_row(self):
        self.assertEqual(set(self.records), {
            'SFJ20-300', 'SFJT30-200-M10',
            'PSFPG20-100-F12-P12-M6-SC0', 'SFHU20-100-F12-P12-M6-T12-SC0'})
        for code, record in self.records.items():
            with self.subTest(code=code):
                rows = self.replay(code, record)
                self.assertEqual([r[1] for r in rows if r[0] is False], [])
                required = {r[1] for r in rows if r[0] is True}
                reached = set()
                for path, replies in mutations(record['replies']):
                    with self.subTest(feature=path):
                        changed = self.replay(code, record, replies)
                        self.assertEqual([r[1] for r in changed], [r[1] for r in rows])
                        reached.update(r[1] for r in changed if r[0] is False)
                self.assertEqual(required - reached, set(),
                                 'Checker accepted a wrong feature for these rows')

    def test_changed_request_requires_recording(self):
        code, record = next(iter(self.records.items()))
        record = deepcopy(record)
        record['requests'][0]['params']['unexpected'] = True
        with self.assertRaisesRegex(AssertionError, 're-record the fixture'):
            self.replay(code, record)
