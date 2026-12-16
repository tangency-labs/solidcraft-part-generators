"""Replay native trial measurements and damage one measured feature per row."""
import copy
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

from runtime import registry

FIXTURES = json.loads((Path(__file__).parent / 'fixtures/lb_real_replies.json').read_text())


def replay(code, fixture):
    generator = registry.find(code)
    part = generator.parse(code)

    def measure(design, commands, out, name):
        # JSON rounding is the only permitted request difference.
        def normalized(value):
            if isinstance(value, float):
                return round(value, 9)
            if isinstance(value, list):
                return [normalized(v) for v in value]
            if isinstance(value, dict):
                return {k: normalized(v) for k, v in value.items()}
            return value
        if normalized(commands) != fixture['requests']:
            raise AssertionError('Measurement requests changed: re-record the fixture')
        return copy.deepcopy(fixture['replies'])

    with patch.object(generator.module('check'), 'run_measure', measure):
        return generator.check(part, 'unused.sc', Path('.lane')).rows


def damage(code, fixture, name):
    """Mutate native feature measurements, never the checker's result rows."""
    replies = fixture['replies']
    body = replies[0]['bodies'][0]
    bounds = body['bbox']
    faces = replies[1]['faces']
    cylinders = [f['cylinder'] for f in faces if f.get('cylinder')]
    if name == 'one closed body':
        body['closed'] = False
    elif name == 'first end axial datum':
        for end in ('min', 'max'):
            bounds[end][0] += .1
    elif name.startswith('outside center'):
        axis = 1 if name.endswith(('Y', '1')) else 2
        for end in ('min', 'max'):
            bounds[end][axis] += .1
    elif name == 'simplified sleeve volume':
        body['volume_mm3'] += 1
    elif name in ('length0', 'outer_d1', 'outer_d2', 'flange_h1', 'flange_h2', 'square_w1', 'square_w2'):
        bounds['max'][int(name[-1])] += 1
    elif name in ('shaft bore', 'shaft_d', 'outer_d', 'groove_d', 'coaxial cylinder count'):
        coaxial = sorted({c['radius'] for c in cylinders if math.hypot(*c['origin'][1:]) < .005})
        radius = coaxial[0 if name in ('shaft bore', 'shaft_d', 'coaxial cylinder count') else 1]
        for face in faces:
            c = face.get('cylinder')
            if c and c['radius'] == radius and math.hypot(*c['origin'][1:]) < .005:
                if name == 'coaxial cylinder count':
                    face.clear()
                else:
                    c['radius'] += .05
    elif name.startswith(('groove_w', 'groove_span', 'groove_first_end_land')):
        index = {'groove_w first': 3, 'groove_w last': 4, 'groove_span': 5, 'groove_first_end_land': 6}[name]
        replies[index]['distance_mm'] += 1
        if name == 'groove_first_end_land' and code == 'LMU12':
            replies[index]['delta'][0] += 1
    elif name in ('flange_t', 'counterbore_depth'):
        replies[2 if name == 'flange_t' else 3]['distance_mm'] += .1
    elif name.startswith(('mounting_d ', 'counterbore_d ', 'pitch_d ', 'hole axis pattern ', 'hole ')) or name == 'mounting hole count':
        groups = []
        for c in cylinders:
            if math.hypot(*c['origin'][1:]) < .005:
                continue
            group = next((g for g in groups if math.dist(g[0]['origin'][1:], c['origin'][1:]) < .005), None)
            if group is None:
                group = []
                groups.append(group)
            group.append(c)
        index = 0 if name == 'mounting hole count' else int(name.split()[1] if name.startswith('hole ') and not name.startswith('hole axis') else name.split()[-1])-1
        group = groups[index]
        if name.startswith(('mounting_d ', 'counterbore_d ')):
            radius = sorted(c['radius'] for c in group)[int(name.startswith('counterbore'))]
            for c in group:
                if c['radius'] == radius:
                    c['radius'] += .05
        elif name.startswith(('pitch_d ', 'hole axis pattern ')):
            for c in group:
                if name.startswith('hole axis'):
                    axis = min((1, 2), key=lambda i: abs(c['origin'][i]))
                    c['origin'][axis] += .1
                else:
                    for axis in (1, 2):
                        c['origin'][axis] *= 1.02
        else:
            remove = group if name == 'mounting hole count' else [max(group, key=lambda c: c['radius'])]
            for face in faces:
                if any(face.get('cylinder') is c for c in remove):
                    face.clear()
    elif name.startswith(('end_r', 'end_c', 'printed_', 'groove axial')):
        edges = replies[2]['edges']
        length = bounds['max'][0]-bounds['min'][0]
        for edge in edges:
            points = [edge[k] for k in ('start', 'mid', 'end')]
            if max(p[0] for p in points)-min(p[0] for p in points) < 1e-6:
                continue
            center = sum(p[0] for p in points)/3
            if name.startswith(('printed_', 'groove axial')):
                selected = length*.25 < center < length*.75
            else:
                selected = center < length*.25 if 'first' in name else center > length*.75
            if selected:
                if name == 'groove axial center':
                    for point in points:
                        point[0] += .1
                else:
                    # Scale a meridian feature about its first endpoint,
                    # preserving its shape and native arc/line length.
                    anchor = points[0][:]
                    for point in points:
                        for axis in range(3):
                            point[axis] = anchor[axis]+1.2*(point[axis]-anchor[axis])
                    edge['length'] *= 1.2
    else:
        raise AssertionError('No feature mutation for ' + name)


class RealReplies(unittest.TestCase):
    def test_real_parts(self):
        for code, fixture in FIXTURES.items():
            with self.subTest(code=code):
                rows = replay(code, fixture)
                self.assertFalse([r for r in rows if r[0] is False])
                self.assertEqual(sum(r[0] is True for r in rows),
                                 {'LMU12': 17, 'LMUT12': 13, 'LMK12': 18,
                                  'LHFR12': 31, 'LHFS12': 31}[code])

    def test_each_measured_row_rejects_wrong_feature(self):
        for code, original in FIXTURES.items():
            for row in replay(code, original):
                if row[0] is not True:
                    continue
                name = row[1]
                with self.subTest(code=code, row=name):
                    fixture = copy.deepcopy(original)
                    damage(code, fixture, name)
                    rows = replay(code, fixture)
                    self.assertTrue(any(r[1] == name and r[0] is False for r in rows), name)

    def test_request_drift(self):
        fixture = copy.deepcopy(FIXTURES['LMU12'])
        fixture['requests'][0]['params']['unexpected'] = True
        with self.assertRaisesRegex(AssertionError, 're-record the fixture'):
            replay('LMU12', fixture)
