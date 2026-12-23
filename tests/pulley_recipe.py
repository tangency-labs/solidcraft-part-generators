"""Evaluate the ATP pulley recipe offline and answer like inspect.measure and model.faces. No CAD kernel and nothing from src/check.py.

The recipe is made of coaxial cylinders along X (join and cut) and radial holes, so the solid of revolution is sampled on the grid of
all its stations and radii. Any command, axis or condition not listed here raises an error.
"""
import math


def number(text, values):
    return float(eval(str(text), {'__builtins__': {}}, dict(values)))


def build(steps, configuration, extra):
    """(values, live cylinders [(cut, x0, x1, radius)], radial holes [(x, direction, radius, reach)])."""
    values = {c['params']['name']: c['params']['expression'] for c in steps if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in steps if c['command'] == 'config.row' and c['params']['name'] == configuration)
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    values.update(extra)
    texts = {c['params']['name'] for c in steps if c['command'] == 'parameters.add' and c['params']['unit'] == 'text'}
    values = {k: float(v) for k, v in values.items() if k not in texts}
    off = {}
    for rule in next(c['params']['rules'] for c in steps if c['command'] == 'config.rule'):
        condition, negated = rule['condition'], rule['condition']['type'] == 'not'
        condition = condition['condition'] if negated else condition
        assert condition['operator'] == 'eq'
        if (values[condition['parameter']] == float(condition['expression'])) != negated:
            assert rule['effect']['feature'] not in off
            off[rule['effect']['feature']] = rule['effect']['value']
    cylinders, holes = [], []
    for command in steps:
        kind, p = command['command'], command['params']
        if kind in ('parameters.add', 'component.create', 'config.configure', 'config.row', 'config.rule', 'config.activate', 'timeline.suppress'):
            continue
        if off.get(p['name']):
            continue
        if kind == 'solid.thread':
            # SolidCraft takes numbers for the picking point: it lies on the hole as the recipe's defaults make it, when the feature is made.
            x, y, z = p['faces'][0]['point']
            hx, direction, radius, reach = holes[-1] if p['name'].startswith('Thread2') else holes[0]
            made = {c['params']['name']: c['params']['expression'] for c in steps if c['command'] == 'parameters.add'}
            along = y * direction[1] + z * direction[2]
            across = math.dist((x, y, z), (float(made['screw_x']), along * direction[1], along * direction[2]))
            assert math.isclose(across, radius, abs_tol=1e-6), 'the thread point is not on its hole'
            assert float(made['bore']) / 2 < along < float(made['screw_reach']), 'the thread point is beyond its hole'
            past = values.get('keyway_floor', values['bore'] / 2) if p['name'].startswith('Thread1') else values['bore'] / 2
            assert past < reach and math.isclose(number(p['length'], values), reach - past)
            continue
        if kind == 'solid.box':             # the keyway: along X, key_b wide in Y, from the axis toward +Z
            corner = [number(v, values) for v in p['corner']]
            size = [number(p[k], values) for k in ('length', 'width', 'height')]
            assert p['operation'] == 'cut' and corner[0] < 0 and corner[2] == 0 and min(size) > 0, p['name']
            assert math.isclose(corner[1], -size[1] / 2)
            values['keyway_half'], values['keyway_floor'] = size[1] / 2, size[2]
            continue
        assert kind == 'solid.cylinder', kind
        height, radius = number(p['height'], values), number(p['diameter'], values) / 2
        base = [number(v, values) for v in p['base']]
        assert height > 0 and radius > 0, p['name']
        if p['axis'] == 'X':
            cylinders.append((p['operation'] == 'cut', base[0], base[0] + height, radius))
        else:
            assert p['operation'] == 'cut' and p['axis'][0] == 0 and base[1:] == [0, 0]
            holes.append((base[0], tuple(p['axis']), radius, height - 1))
    return values, cylinders, holes


def inside(cylinders, x, r):
    here = False
    for cut, x0, x1, radius in cylinders:
        if x0 < x < x1 and r < radius:
            here = not cut
    return here


def reply(steps, configuration, extra):
    """(measurement, faces)."""
    values, cylinders, holes = build(steps, configuration, extra)
    xs = sorted({round(v, 6) for c in cylinders for v in c[1:3]})
    rs = sorted({0} | {round(c[3], 6) for c in cylinders})
    cells = {(i, j) for i in range(len(xs) - 1) for j in range(len(rs) - 1)
             if inside(cylinders, (xs[i] + xs[i + 1]) / 2, (rs[j] + rs[j + 1]) / 2)}
    faces = []
    for j, r in enumerate(rs[1:], 1):           # cylindrical faces: runs of cells whose neighbour across r differs
        for below in (True, False):             # material below the surface (an outside wall), or above it (a hole wall)
            run = []
            for i in range(len(xs)):
                if i < len(xs) - 1 and ((i, j - 1) in cells) == below and ((i, j) in cells) != below:
                    run.append(i)
                elif run:
                    faces.append({'cylinder': {'axis': [1, 0, 0], 'radius': r}, 'centroid': [(xs[run[0]] + xs[run[-1] + 1]) / 2, 0, 0]})
                    run = []
    for i, x in enumerate(xs):                  # plane faces: material on one side of x only
        for side in (-1, 1):
            if any(((i - 1, j) in cells) == (side > 0) and ((i, j) in cells) != (side > 0) for j in range(len(rs) - 1)):
                faces.append({'plane_normal': [side, 0, 0], 'centroid': [x, 0, 0]})
    for x, direction, radius, reach in holes:
        middle = (values['bore'] / 2 + reach) / 2
        faces.append({'cylinder': {'axis': list(direction), 'radius': radius}, 'centroid': [x, middle * direction[1], middle * direction[2]]})
    if 'keyway_floor' in values:                # floor and walls face into the slot
        length = max(x for c in cylinders for x in c[1:3] if x <= values['overall'])
        half, floor, bore = values['keyway_half'], values['keyway_floor'], values['bore'] / 2
        assert half < bore < floor
        faces.append({'plane_normal': [0, 0, -1], 'centroid': [length / 2, 0, floor]})
        for side in (-1, 1):
            faces.append({'plane_normal': [0, -side, 0], 'centroid': [length / 2, side * half, (math.sqrt(bore ** 2 - half ** 2) + floor) / 2]})
    used = [(xs[i], xs[i + 1], rs[j + 1]) for i, j in cells]
    top = max(u[2] for u in used)
    box = {'min': [min(u[0] for u in used), -top, -top], 'max': [max(u[1] for u in used), top, top]}
    return {'bodies': [{'closed': True, 'bbox': box}]}, faces
