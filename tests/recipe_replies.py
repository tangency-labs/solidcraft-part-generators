"""What SolidCraft would answer about a part made of boxes, cylinders, cones, revolved outlines and threads, worked out from the recipe alone. No SolidCraft, no geometry kernel.

`Part(commands, reply)` takes the commands of a recipe and the code reader's answer (`configuration`, `parameters`) and applies them as SolidCraft
does: the parameters of the recipe, then the configuration row, then the reader's values. `solids` holds the boxes and cylinders that stay
switched on, as numbers a test can change before it asks for the replies; `threads` holds the threads with the cylinder each was picked on.
An outline revolved about X keeps its `points`, each as [x, radius]; a cone has its radius `r` at `low` and `top` at `high`.
Any other solid is an error, never a guess.
"""
import json
import math
from pathlib import Path

NEAR = 1e-6
AXES = {'X': 0, 'Y': 1, 'Z': 2}
FUNCTIONS = {'__builtins__': {}, 'sqrt': math.sqrt, 'min': min, 'max': max}
BOX = ('length', 'width', 'height')


def load(design):
    return json.loads(next(Path(design).glob('*.recipe.json')).read_text())['commands']


def number(expression, values):
    return float(expression) if isinstance(expression, (int, float)) else float(eval(expression, FUNCTIONS, values))


def outlines(commands):
    """{sketch name: the points of its closed line}."""
    out, sketch = {}, None
    for command in commands:
        if command['command'] == 'sketch.create':
            sketch = command['params']['name']
        elif command['command'] == 'sketch.line':
            out[sketch] = command['params']['points']
    return out


def _solid(command, values, sketches=None):
    p = command['params']
    out = {'operation': p.get('operation', 'new')}
    if command['command'] == 'solid.revolve' and p['axis'] == 'X' and p['angle'] == '360 deg':
        out.update(axis=0, at=[0.0, 0.0], points=[[number(v, values) for v in point] for point in sketches[p['sketch']]])
        return out
    if command['command'] == 'solid.box':
        out['low'] = [number(v, values) for v in p['corner']]
        out['high'] = [a + number(p[k], values) for a, k in zip(out['low'], BOX)]
    elif command['command'] == 'solid.cylinder':
        axis = AXES[p['axis']]
        base = [number(v, values) for v in p['base']]
        out.update(axis=axis, at=[v for i, v in enumerate(base) if i != axis], low=base[axis],
                   high=base[axis] + number(p['height'], values), r=number(p['diameter'], values) / 2)
    elif command['command'] == 'solid.cone':
        axis = AXES[p['axis']]
        base = [number(v, values) for v in p['base']]
        out.update(axis=axis, at=[v for i, v in enumerate(base) if i != axis], low=base[axis],
                   high=base[axis] + number(p['height'], values), r=number(p['diameter'], values) / 2, top=number(p['top_diameter'], values) / 2)
    else:
        raise ValueError('not evaluated here: ' + command['command'])
    return out


def _texts(commands):
    return {c['params']['name'] for c in commands if c['command'] == 'parameters.add' and c['params'].get('unit') == 'text'}


def _changes(params):
    return params['changes'] if 'changes' in params else {params['name']: params['expression']}


def picks(commands):
    """{thread name: (the cylinder it is picked on, True when it starts at the upper end)}, from a replay of the recipe. A pick that lies on no
    cylinder wall, or on two, raises: SolidCraft would refuse the recipe or thread the wrong wall."""
    texts, values, features, off, out = _texts(commands), {}, {}, set(), {}
    for command in commands:
        kind, p = command['command'], command['params']
        if kind == 'parameters.add' and p['name'] not in texts:
            values[p['name']] = number(p['expression'], values)
        elif kind == 'parameters.change':
            values.update({k: number(v, values) for k, v in _changes(p).items() if k not in texts})
        elif kind == 'timeline.suppress':
            (off.add if p['suppressed'] else off.discard)(p['feature'])
        elif kind == 'solid.cylinder':
            features[p['name']] = command
        elif kind == 'solid.thread':
            point, start, walls = p['faces'][0]['point'], p['from'], []
            if any(isinstance(v, str) for v in (*point, *start)):
                raise ValueError(f"{p['name']}: a point with an expression")
            for name, feature in features.items():
                if name in off:
                    continue
                s = _solid(feature, values)
                reach = math.dist([v for i, v in enumerate(point) if i != s['axis']], s['at'])
                if s['low'] < point[s['axis']] < s['high'] and abs(reach - s['r']) < NEAR:
                    walls.append((name, s))
            if len(walls) != 1:
                raise ValueError(f"{p['name']} is picked on {[w[0] for w in walls] or 'no wall'}")
            name, s = walls[0]
            ahead = start[s['axis']] - point[s['axis']]
            if abs(ahead) < 1000:
                raise ValueError(f"{p['name']}: `from` is not beyond the longest part")
            out[p['name']] = name, ahead > 0
    return out


class Part:
    def __init__(self, commands, reply):
        texts, values = _texts(commands), {}
        row = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
        sent = {**{k[6:]: v for k, v in row.items() if k.startswith('param:')}, **reply['parameters']}
        for command in commands:
            if command['command'] == 'parameters.add':
                p = command['params']
                if p['name'] not in texts:
                    values[p['name']] = number(sent.get(p['name'], p['expression']), values)
            elif command['command'] == 'parameters.change':
                values.update({k: number(v, values) for k, v in _changes(command['params']).items() if k not in texts and k not in sent})
        off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}
        self.values, self.solids, self.threads = values, {}, []
        bound, sketches = picks(commands), outlines(commands)
        for command in commands:
            p = command['params']
            if command['command'].startswith('solid.') and p['name'] not in off:
                if command['command'] == 'solid.thread':
                    wall, upper = bound[p['name']]
                    self.threads.append({'name': p['name'], 'designation': p['designation'], 'wall': wall, 'upper': upper,
                                         'length': number(p['length'], values)})
                else:
                    self.solids[p['name']] = _solid(command, values, sketches)

    def thread_replies(self):
        """model.threads: each thread runs from the end of its wall that is nearest to `from`."""
        out = []
        for t in self.threads:
            wall = self.solids[t['wall']]
            start = wall['high'] if t['upper'] else wall['low']
            direction, point = [0.0, 0.0, 0.0], []
            direction[wall['axis']] = -1.0 if t['upper'] else 1.0
            across = iter(wall['at'])
            for i in range(3):
                point.append(start if i == wall['axis'] else next(across))
            out.append({'designation': t['designation'], 'axis': direction, 'axis_point': point, 'start': 0.0, 'end': t['length']})
        return out


def place(axis, at, along):
    across = iter(at)
    return [along if i == axis else next(across) for i in range(3)]


def ring(axis, at, r, along):
    """A full circle as model.edges lists it: it starts and ends at one point, and the middle point is opposite."""
    first, middle = place(axis, [at[0] + r, at[1]], along), place(axis, [at[0] - r, at[1]], along)
    return {'start': first, 'mid': middle, 'end': list(first)}


def plane(axis, sign, centroid):
    normal = [0.0, 0.0, 0.0]
    normal[axis] = float(sign)
    return {'surface_type': 'plane', 'plane_normal': normal, 'centroid': list(centroid)}


def steps(pieces, low, high):
    """The radius of a stack of coaxial cylinders between the stations where it changes: [(from, to, radius)]. pieces are (from, to, radius)."""
    marks = sorted({min(max(v, low), high) for a, b, _ in pieces for v in (a, b)} | {low, high})
    out = []
    for a, b in zip(marks, marks[1:]):
        if b - a < NEAR:
            continue
        r = max((r for p, q, r in pieces if p < (a + b) / 2 < q), default=0.0)
        if out and abs(out[-1][2] - r) < NEAR:
            out[-1] = (out[-1][0], b, r)
        else:
            out.append((a, b, r))
    return out


def crossings(points, radius):
    """The x at which a closed outline of [x, radius] points passes this radius, in order."""
    out = set()
    for (x1, r1), (x2, r2) in zip(points, points[1:] + points[:1]):
        if min(r1, r2) - NEAR <= radius <= max(r1, r2) + NEAR and abs(r1 - r2) > NEAR:
            out.add(round(x1 + (x2 - x1) * (radius - r1) / (r2 - r1), 6))
    return sorted(out)


def coaxial(axis, at, pieces, low, high, hole):
    """(faces, edges) of coaxial bores in a solid that reaches from low to high (`hole`), or of the outside of a turned part."""
    faces, edges, found = [], [], steps(pieces, low, high)
    direction = [0.0, 0.0, 0.0]
    direction[axis] = 1.0
    for a, b, r in found:
        if r:
            faces.append({'surface_type': 'cylinder', 'plane_normal': None, 'centroid': place(axis, at, (a + b) / 2),
                          'cylinder': {'radius': r, 'origin': place(axis, at, a), 'axis': list(direction)}})
            edges += [ring(axis, at, r, a), ring(axis, at, r, b)]
    for (_, x, before), (_, _, after) in zip(found, found[1:]):
        grows = after > before
        faces.append(plane(axis, 1 if grows == hole else -1, place(axis, at, x)))
    return faces, edges
