"""A small offline evaluator of the AG recipes: enough of the commands they use
to give the checker the body boxes, planar faces, cylinders and rims a built
model reports. It is not a solid modeler; CI builds the real parts."""
import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / 'vendors/hiwin/ag/guideway'
AXES = {'X': [1, 0, 0], 'Y': [0, 1, 0], 'Z': [0, 0, 1]}


def recipe(model):
    slug = model[2:].lower()
    return json.loads((BASE / f'parametric/ag-{slug}/ag-{slug}.recipe.json').read_text())['commands']


def run(part, commands=None):
    """-> (bodies, probes) as check.evaluate takes them, for the checker's reading of a code."""
    commands = commands or recipe(part.model)
    spec_l = {'20': 60, '25': 60, '30': 80}[part.model[2:4]]
    values = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
    overall = max(c['params']['length'] for c in commands
                  if c['command'] == 'solid.box' and c['params']['name'].endswith(' steel'))
    half_gap = float(values['half_gap']) if part.blocks == 2 else 0.0
    values.update(x_length=part.x_length, y_length=part.y_length, half_gap=half_gap,
                  x_holes=(part.x_length - 40) // spec_l + 1, y_holes=(part.y_length - 40) // spec_l + 1)
    assert overall
    names = {k: float(v) for k, v in values.items() if k not in ('preload_code', 'set_code')}

    def ev(value):
        if isinstance(value, list):
            return [ev(v) for v in value]
        if isinstance(value, str):
            return float(eval(value, {'__builtins__': {}}, names))
        return float(value)

    rows = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
    off = {k.removeprefix('suppress:') for k, v in rows[f'N{part.blocks}'].items() if v}
    bodies, probes = {}, {}

    def grow(name, lo, hi):
        box = bodies.setdefault(name, dict(name=name, closed=True, bbox=dict(min=list(lo), max=list(hi))))['bbox']
        box['min'] = [min(a, b) for a, b in zip(box['min'], lo)]
        box['max'] = [max(a, b) for a, b in zip(box['max'], hi)]

    def probe(name):
        return probes.setdefault(name, dict(faces=[], edges=[]))

    def plane(name, axis, position, centroid):
        normal = [0, 0, 0]
        normal[axis] = 1
        centroid = list(centroid)
        centroid[axis] = position
        probe(name)['faces'].append(dict(plane_normal=normal, centroid=centroid))

    def rim(name, center, axis, radius):
        side = (axis + 1) % 3
        a, m = list(center), list(center)
        a[side] += radius
        m[side] -= radius
        probe(name)['edges'].append(dict(start=a, mid=m, end=a, length=2 * math.pi * radius))

    def cylinder(name, base, direction, radius, low, high):
        axis = next(i for i in range(3) if direction[i])
        probe(name)['faces'].append(dict(cylinder=dict(origin=list(base), axis=list(direction), radius=radius)))
        for level in (low, high):
            center = list(base)
            center[axis] = level
            rim(name, center, axis, radius)

    sketch, points, hole_point, holes = None, [], None, {}
    for command in commands:
        kind, p = command['command'], command['params']
        if kind == 'sketch.create':
            sketch = p
        elif kind == 'sketch.line':
            frame = sketch['plane']
            origin = ev(frame['origin'])
            points = [[o + u * a + v * b for o, a, b in zip(origin, frame['x_dir'], frame['y_dir'])]
                      for u, v in (ev(q) for q in p['points'])]
        elif kind == 'sketch.point':
            frame = sketch['plane']
            u, v = ev(p['point'])
            hole_point = [o + u * a + v * b for o, a, b in zip(ev(frame['origin']), frame['x_dir'], frame['y_dir'])]
        elif kind == 'solid.extrude' and p['name'] not in off and p['operation'] == 'new':
            a, b = sketch['plane']['x_dir'], sketch['plane']['y_dir']
            normal = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
            far = [[q + n * ev(p['distance']) for q, n in zip(point, normal)] for point in points]
            for point in points + far:
                grow(p['body_name'], point, point)
        elif kind == 'solid.box' and p['name'] not in off:
            name = p.get('body_name') or p['targets'][0]
            lo = ev(p['corner'])
            hi = [a + b for a, b in zip(lo, ev([p['length'], p['width'], p['height']]))]
            grow(name, lo, hi)
            mid = [(a + b) / 2 for a, b in zip(lo, hi)]
            for axis in range(3):
                plane(name, axis, lo[axis], mid)
                plane(name, axis, hi[axis], mid)
        elif kind == 'solid.cylinder' and p['name'] not in off:
            base, direction, height = ev(p['base']), AXES[p['axis']], ev(p['height'])
            axis = next(i for i in range(3) if direction[i])
            radius = ev(p['diameter']) / 2
            end = [a + d * height for a, d in zip(base, direction)]
            if p['operation'] == 'new':
                lo = [a if i == axis else a - radius for i, a in enumerate(base)]
                hi = [b if i == axis else a + radius for i, (a, b) in enumerate(zip(base, end))]
                grow(p['body_name'], lo, hi)
            else:
                cylinder(p['targets'][0], base, direction, radius, base[axis], end[axis])
        elif kind == 'solid.hole' and p['name'] not in off:
            holes[p['name']] = dict(p, point=hole_point)
        elif kind == 'solid.pattern.rectangular' and p['name'] not in off:
            hole = holes[p['features'][0]]
            name = hole['targets'][0]
            box = bodies[name]['bbox']
            top = hole['point'][2]
            other = box['min'][2] if abs(top - box['max'][2]) < 1e-6 else box['max'][2]
            sign = 1 if top > other else -1
            floor = top - sign * ev(hole['cb_depth'])
            for i in range(int(ev(p['count1']))):
                at = [a + i * ev(p['spacing1']) * d for a, d in zip(hole['point'], p['dir1'])]
                cylinder(name, at, [0, 0, 1], ev(hole['cb_diameter']) / 2, floor, top)
                cylinder(name, at, [0, 0, 1], ev(hole['diameter']) / 2, other, floor)
    return bodies, probes
