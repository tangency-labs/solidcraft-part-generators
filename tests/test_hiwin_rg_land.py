"""Evaluate recipe cuts without constructing geometry or inventing face replies."""
import json
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/rg/guideway'


def evaluate(expression, values):
    return eval(str(expression).replace('^', '**'), {'__builtins__': {}, 'sqrt': math.sqrt}, values)


class RGLand(unittest.TestCase):
    def test_no_zero_length_segments(self):
        # Suppressed sketches also rebuild: check every sketch on every row.
        for path in sorted((ROOT/'parametric').glob('*/*.recipe.json')):
            commands = json.loads(path.read_text())['commands']
            defaults = {}
            for c in commands:
                if c['command'] == 'parameters.add':
                    p = c['params']
                    defaults[p['name']] = evaluate(p['expression'], defaults)
            cases = [('defaults', {})] + [(c['params']['name'], c['params']['values'])
                         for c in commands if c['command'] == 'config.row']
            for name, overrides in cases:
                values = dict(defaults)
                values.update({k[6:]: float(value) for k, value in overrides.items()
                               if k.startswith('param:')})
                if 'block_width' in values:
                    values['side_in'] = values['block_width']*.007
                for index, c in enumerate(commands):
                    if c['command'] not in ('sketch.line', 'sketch.polyline'):
                        continue
                    p = c['params']
                    points = [tuple(evaluate(x, values) for x in point)
                              for point in p['points']]
                    segments = list(zip(points, points[1:]))
                    if p.get('closed'):
                        segments.append((points[-1], points[0]))
                    for segment, (start, end) in enumerate(segments):
                        with self.subTest(recipe=path.name, row=name,
                                          command=index, segment=segment):
                            self.assertGreater(math.dist(start, end), 1e-9)

    def test_only_the_left_wall_steps_in_seen_from_the_nipple_end(self):
        """The nipple is at -X, so the viewer's left is +Y: one step per block, on that side, in every design."""
        for path in (ROOT/'parametric').glob('*/*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            blocks = {p['params']['body_name'] for p in commands if re.fullmatch(r'Block \d', p['params'].get('body_name', ''))}
            steps = [c['params'] for c in commands if c['params'].get('name', '').endswith(' side step')]
            with self.subTest(recipe=path.name):
                self.assertEqual(sorted(p['name'] for p in steps), sorted(b+' side step' for b in blocks))
                for step in steps:
                    self.assertEqual(step['corner'][1], 'block_width/2-side_in')
                for fitting in (c['params'] for c in commands if c['params'].get('name', '').endswith('grease fitting (appearance, approximate)')):
                    self.assertIn('-block_length/2-aux_g', fitting['base'][0])

    def test_defaults_and_every_configuration(self):
        for path in (ROOT/'parametric').glob('*/*.recipe.json'):
            self.assertLess(path.stat().st_size, 190000, path.name)
            self.assertIsNone(re.search(r'\^\s*0\.\d|\*\*\s*0\.\d', path.read_text()))
            commands = json.loads(path.read_text())['commands']
            defaults = {}
            for c in commands:
                if c['command'] == 'parameters.add':
                    p = c['params']
                    defaults[p['name']] = evaluate(p['expression'], defaults)
            if 'block_width' not in defaults:
                continue
            cases = [('defaults', {})] + [(c['params']['name'], c['params']['values'])
                         for c in commands if c['command'] == 'config.row']
            for name, overrides in cases:
                v = dict(defaults)
                v.update({k[6:]: float(value) for k, value in overrides.items()
                          if k.startswith('param:')})
                # Dependent parameters are evaluated after configuration overrides.
                v['side_in'] = v['block_width']*.007
                for c in commands:
                    p = c['params']
                    if c['command'] == 'solid.box':
                        for axis in ('length', 'width', 'height'):
                            self.assertGreater(evaluate(p[axis], v), 0, (path.name, name, axis))
                    if c['command'] == 'solid.extrude':
                        self.assertGreater(evaluate(p['distance'], v), 0, (path.name, name))
                self.assertGreater(v['block_height']-v['block_bottom']-v['rail_height']-.3, 0)
                if not v['flange_in']:
                    continue
                self.assertGreater(v['hole_b']/2-v['thread_d']/2-v['rail_width']/2-.3, 0)
                self.assertGreater(v['flange_in']-v['side_in'], 0)
                self.assertGreater(v['block_height']-v['thread_depth']-v['block_bottom'], 0)
                active = False
                for c in commands:
                    p = c['params']
                    if c['command'] == 'sketch.create':
                        active = 'flange underside drawn slope' in p['name']
                    if c['command'] == 'sketch.line' and active:
                        points = [[evaluate(x, v), evaluate(z, v)] for x, z in p['points']]
                        # One 45 degree cut that starts below the underside and
                        # leaves the block above the full-width line: no land.
                        self.assertEqual(points[0][1], points[1][1])
                        self.assertAlmostEqual(points[1][0], points[2][0])
                        self.assertAlmostEqual(abs(points[2][0]-points[0][0]), points[2][1]-points[0][1])
                        self.assertLess(points[0][1], v['block_bottom'])
                        self.assertGreater(abs(points[2][0]), v['block_width']/2)
                        # Side cut leaves the outer ledge at the separate printed T.
                        self.assertGreater(v['side_in'], 0)
                        self.assertGreater(v['block_height']-v['side_t'], v['block_bottom']+v['flange_in'])
