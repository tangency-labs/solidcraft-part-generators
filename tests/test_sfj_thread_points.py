"""Offline selector checks; SolidCraft CI must verify stored face attachments."""
import ast
import json
import math
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
RECIPES = ROOT / 'vendors/misumi/sfj/shaft/parametric'


def number(expression, parameters):
    """Evaluate the recipes' arithmetic without accepting executable code."""
    if isinstance(expression, (int, float)):
        return float(expression)
    node = ast.parse(expression, mode='eval').body
    def value(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return float(n.value)
        if isinstance(n, ast.Name):
            return parameters[n.id]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -value(n.operand)
        if isinstance(n, ast.BinOp):
            a, b = value(n.left), value(n.right)
            if isinstance(n.op, ast.Add): return a + b
            if isinstance(n.op, ast.Sub): return a - b
            if isinstance(n.op, ast.Mult): return a * b
            if isinstance(n.op, ast.Div): return a / b
        raise ValueError(expression)
    return value(node)


class ThreadPoints(unittest.TestCase):
    def point(self, point):
        self.assertIsInstance(point, list)
        self.assertEqual(len(point), 3)
        self.assertTrue(all(type(v) in (int, float) and math.isfinite(v) for v in point))

    def test_threads_start_beyond_every_sold_length(self):
        """SolidCraft starts a thread at the bore end nearest to `from`; a start inside the longest shaft picks the inner end."""
        for design in ('end-tapped-shaft', 'end-stepped-shaft'):
            commands = json.loads((RECIPES / design / f'{design}.recipe.json').read_text())['commands']
            starts = [c['params']['from'][0] for c in commands
                      if c['command'] == 'solid.thread' and c['params']['name'].startswith('TapR')]
            self.assertTrue(starts and min(starts) > 1500, design)
        # A left step reaches up to 235 mm past x = 0, so its start point must lie past the longest shaft too.
        # The shaft with no step ends at x = 0 itself, and starts there.
        for design, limit in (('end-stepped-shaft', -1500), ('end-tapped-shaft', 1)):
            commands = json.loads((RECIPES / design / f'{design}.recipe.json').read_text())['commands']
            starts = [c['params']['from'][0] for c in commands
                      if c['command'] == 'solid.thread' and c['params']['name'].startswith('TapL')]
            self.assertTrue(starts and max(starts) < limit, design)

    def test_all_seed_and_configuration_points(self):
        count = 0
        for path in sorted(RECIPES.glob('*/*.recipe.json')):
            commands = json.loads(path.read_text())['commands']
            seed = {}
            for c in commands:
                p = c['params']
                if c['command'] == 'parameters.add' and p.get('unit') != 'text':
                    seed[p['name']] = number(p['expression'], seed)
            cylinders = {c['params']['name']: c['params'] for c in commands
                         if c['command'] == 'solid.cylinder'}
            rows = [c['params'] for c in commands if c['command'] == 'config.row']
            for c in commands:
                if c['command'] != 'solid.thread': continue
                p = c['params']
                with self.subTest(recipe=path.parent.name, thread=p['name']):
                    self.point(p['from'])
                    self.assertEqual(len(p['faces']), 1)
                    self.assertEqual(p['faces'][0]['body'], 'Shaft')
                    face = p['faces'][0]['point']
                    self.point(face)
                    pilot = cylinders[p['name'].replace('Tap', 'Pilot', 1)]
                    left = p['name'].startswith('TapL')
                    def cylinder(values):
                        base = number(pilot['base'][0], values)
                        end = base + number(pilot['height'], values)
                        # The cutter extends 1 mm into air past the shaft end.
                        start = base + 1 if left else end - 1
                        return start, number(pilot['diameter'], values)/2
                    start, radius = cylinder(seed)
                    for point in (p['from'], face):
                        self.assertAlmostEqual(math.hypot(*point[1:]), radius)
                    # `from` only chooses the bore end: on it, or beyond it away from the bore.
                    self.assertGreaterEqual((start - p['from'][0])*(1 if left else -1), -1e-9)
                    self.assertAlmostEqual(face[0], start + (.5 if left else -.5))
                    for row in rows:
                        values = dict(seed)
                        for key, expression in row['values'].items():
                            if key.startswith('param:'):
                                values[key[6:]] = number(expression, values)
                        # Suppressed threads have no cylinder in this row.
                        if row['values'].get('suppress:' + p['name'], False): continue
                        with self.subTest(row=row['name']):
                            row_start, row_radius = cylinder(values)
                            depth = values['pilot_l' if left else 'pilot_r']
                            self.assertGreater(depth, 1.5)
                            # Numeric picks become stored face/end references.
                            # Project their seed offsets onto the row's cylinder.
                            for point in (face,):
                                projected = [row_start + point[0] - start, *point[1:]]
                                self.point(projected)
                                self.assertAlmostEqual(math.hypot(*projected[1:]), row_radius)
                                inward = (projected[0]-row_start)*(1 if left else -1)
                                self.assertGreaterEqual(inward, 0)
                                self.assertLessEqual(inward, depth/3)
                            count += 1
        self.assertGreater(count, 20)

    def test_positive_primitive_sizes_at_defaults_and_rows(self):
        for path in RECIPES.glob('*/*.recipe.json'):
            self.assertLess(path.stat().st_size, 190000)
            commands = json.loads(path.read_text())['commands']
            seed = {}
            for c in commands:
                p = c['params']
                if c['command'] == 'parameters.add' and p.get('unit') != 'text':
                    seed[p['name']] = number(p['expression'], seed)
            rows = [c['params'] for c in commands if c['command'] == 'config.row']
            for row in [None, *rows]:
                values = dict(seed)
                overrides = row['values'] if row else {}
                for key, expression in overrides.items():
                    if key.startswith('param:'):
                        values[key[6:]] = number(expression, values)
                for c in commands:
                    if c['command'] not in ('solid.cylinder', 'solid.box'):
                        continue
                    p = c['params']
                    if overrides.get('suppress:' + p['name'], False):
                        continue
                    for field in ('diameter', 'height', 'width', 'length'):
                        if field in p:
                            with self.subTest(recipe=path.parent.name, row=row and row['name'],
                                              feature=p['name'], field=field):
                                self.assertGreater(number(p[field], values), 0)

    def test_point_rejects_strings_and_malformed_vectors(self):
        for point in (["0", 1, 0], [0, 1], [0, 1, 0, 0], [0, float('nan'), 0]):
            with self.assertRaises(AssertionError): self.point(point)

    def test_primitive_operations_match_command_contract(self):
        for path in RECIPES.glob('*/*.recipe.json'):
            for c in json.loads(path.read_text())['commands']:
                if c['command'] in ('solid.cylinder', 'solid.box', 'solid.extrude'):
                    self.assertIn(c['params'].get('operation', 'new'),
                                  ('new', 'join', 'cut', 'intersect', 'new_component', 'auto'))
