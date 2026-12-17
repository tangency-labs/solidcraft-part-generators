"""Replay SolidCraft's four measured supports and damage physical features.

The proof builds named the body Support; normal insertion names it by code.
Only that body alias is normalized when comparing requests. No CAD is built.
"""
import copy
import importlib
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

from runtime.check import hole_cylinders

BASE = 'vendors.misumi.sth.flanged-shaft-support.src.'
checker = importlib.import_module(BASE+'check')
support = importlib.import_module(BASE+'support')
FIXTURES = json.loads((Path(__file__).parent/'fixtures/sth_real_replies.json').read_text())


def normalize(value, code):
    if isinstance(value, dict):
        return {k: ('Support' if k == 'body' and v == code else normalize(v, code))
                for k, v in value.items()}
    if isinstance(value, list):
        return [normalize(v, code) for v in value]
    return round(value, 9) if isinstance(value, float) else value


def replay(code, replies=None):
    fixture = FIXTURES[code]
    def measure(design, requests, out, name):
        if normalize(requests, code) != fixture['requests']:
            raise AssertionError('Measurement requests changed: re-record the fixture')
        return copy.deepcopy(fixture['replies'] if replies is None else replies)
    with patch.object(checker, 'run_measure', side_effect=measure):
        return checker.check(support.parse(code), 'unused', 'unused').rows


def mutations(replies):
    """Change measured features, never catalog expectations or checker rows."""
    for bound in ('min', 'max'):
        for axis in range(3):
            damaged = copy.deepcopy(replies)
            damaged[0]['bodies'][0]['bbox'][bound][axis] += .1
            yield f'envelope {bound} {axis}', damaged
    damaged = copy.deepcopy(replies)
    damaged[0]['bodies'][0]['closed'] = False
    yield 'open body', damaged
    for index in range(2, len(replies)):
        damaged = copy.deepcopy(replies)
        damaged[index]['distance_mm'] += .1
        yield f'face distance {index}', damaged
    # Group split faces by the measured axis line and radius, without using
    # expected sizes. All pieces of a physical wall change together.
    faces = replies[1]['faces']
    for group, cylinder in enumerate(hole_cylinders(faces)):
        indices = [i for i, f in enumerate(faces) if f.get('cylinder') and
                   len(hole_cylinders([{'cylinder': cylinder}, f])) == 1]
        for feature in ('radius', 'remove', 'reverse side', 'tilt', 'move X', 'move Y', 'move Z'):
            damaged = copy.deepcopy(replies)
            for i in indices:
                face = damaged[1]['faces'][i]
                wall = face['cylinder']
                if feature == 'radius':
                    wall['radius'] += .05
                elif feature == 'reverse side':
                    face['centroid'] = [-v for v in face['centroid']]
                elif feature == 'tilt':
                    # Rotate the physical axis about a direction not parallel
                    # to it, so both axial and radial walls change direction.
                    a = wall['axis']
                    axis = 2
                    b, c = (axis+1)%3, (axis+2)%3
                    a[b], a[c] = (a[b]*math.cos(.02)-a[c]*math.sin(.02),
                                  a[b]*math.sin(.02)+a[c]*math.cos(.02))
                elif feature.startswith('move'):
                    axis = 'XYZ'.index(feature[-1])
                    wall['origin'][axis] += .1
                    face['centroid'][axis] += .1
            if feature == 'remove':
                damaged[1]['faces'] = [f for i,f in enumerate(damaged[1]['faces']) if i not in indices]
            yield f'wall {group} {feature}', damaged


class STHRealReplies(unittest.TestCase):
    def test_real_parts_pass(self):
        self.assertEqual(set(FIXTURES), {'STHRB12', 'STHSB12', 'STHRBN12', 'STHSBN12'})
        for code in FIXTURES:
            if code in ('STHRBN12', 'STHSBN12'):
                with self.assertRaisesRegex(ValueError, 'd1-gap'): replay(code)
                continue
            with self.subTest(code=code):
                self.assertFalse([r for r in replay(code) if r[0] is False])
        self.assertLess((Path(__file__).parent/'fixtures/sth_real_replies.json').stat().st_size, 200_000)

    def test_every_measured_row_detects_a_damaged_feature(self):
        for code, fixture in FIXTURES.items():
            if code in ('STHRBN12', 'STHSBN12'):
                continue
            passing = {r[1] for r in replay(code) if r[0] is True}
            detected = set()
            variants = dict(mutations(fixture['replies']))
            for feature, expected in fixture['mutations'].items():
                with self.subTest(code=code, feature=feature):
                    failed = {r[1] for r in replay(code, variants[feature]) if r[0] is False}
                    # Extra failures are allowed only for rows sharing this
                    # feature, explicitly listed alongside each mutation.
                    self.assertEqual(failed, set(expected) & passing)
                    detected.update(failed)
            self.assertEqual(passing - detected, set(), code)

    def test_changed_requests_require_recording(self):
        with patch.object(checker, 'thickness_probe', return_value={
                'command': 'inspect.measure', 'params': {'items': []}}):
            with self.assertRaisesRegex(AssertionError, 're-record the fixture'):
                replay('STHRB12')
