"""Validate emitted selectors against configured sketches without a CAD build."""
import math
import unittest
from unittest.mock import patch

from runtime import registry
from vendors.hiwin.rg.guideway.src.picks import configured, expression

CODES = ('RGH25CA', 'RGW25CC', 'RGR25R1000', 'RGW25CC2R640ZAH')


class MeasurePicks(unittest.TestCase):
    def test_proof_code_picks(self):
        for code in CODES:
            generator = registry.find(code)
            part = generator.parse(code)
            import sys
            checker = sys.modules[generator.entry('check').__module__]
            captured = []

            def capture(design, commands, out, name):
                captured.extend(commands)
                raise StopIteration

            with patch.object(checker, 'run_measure', side_effect=capture):
                with self.assertRaises(StopIteration):
                    generator.check(part, 'unused.sc', 'unused')
            if part.kind == 'rail':
                self.assertFalse(any(item['type'] == 'edge' for c in captured
                                     for item in c['params'].get('items', [])))
                continue
            commands, env = configured(part)
            for c in captured:
                for item in c['params'].get('items', []):
                    if not item['body'].startswith('Block '):
                        continue
                    x, y, z = item['point']
                    body = item['body']
                    # Evaluate the actual mounting sketch plane and centers.
                    centers = []
                    for i, command in enumerate(commands):
                        if command['command'] != 'solid.hole' or command['params'].get('targets') != [body]:
                            continue
                        sketch = command['params']['sketch']
                        start = next(j for j in range(i) if commands[j]['command'] == 'sketch.create'
                                     and commands[j]['params'].get('name') == sketch)
                        plane = commands[start]['params']['plane']
                        for point in commands[start+1:i]:
                            if point['command'] == 'sketch.point':
                                q = [expression(v, env) for v in point['params']['point']]
                                origin = [expression(v, env) for v in plane['origin']]
                                centers.append((origin[0]+q[0], origin[1]+q[1]))
                    radius = env['thread_d']/2
                    if item['type'] == 'face':
                        self.assertTrue(z == env['block_height'] or
                                        abs(z-(env['block_height']-env['thread_depth'])) < 1e-8)
                        continue
                    self.assertTrue(any(abs(math.hypot(x-a, y-b)-radius) < 1e-8
                                        for a, b in centers), (code, item))
                    if abs(z-env['block_height']) < 1e-8:
                        continue
                    name = (body+' rail channel drawn clearance' if abs(y) <= radius else
                            body+(' left' if y < 0 else ' right')+' flange underside drawn slope')
                    index = next(i for i, command in enumerate(commands)
                                 if command['params'].get('name') == name)
                    points = [[expression(v, env) for v in q]
                              for q in commands[index+1]['params']['points']]
                    # The rim must intersect an actual segment, not its extension.
                    def on_segment(a, b):
                        cross = (y-a[0])*(b[1]-a[1])-(z-a[1])*(b[0]-a[0])
                        return (abs(cross) < 1e-7 and
                                min(a[0], b[0])-1e-8 <= y <= max(a[0], b[0])+1e-8 and
                                min(a[1], b[1])-1e-8 <= z <= max(a[1], b[1])+1e-8)
                    self.assertTrue(any(on_segment(a, b) for a, b in
                                        zip(points, points[1:]+points[:1])), (code, item))
