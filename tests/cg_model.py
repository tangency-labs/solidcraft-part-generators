"""Evaluate the committed CG recipes offline, for the checker's tests only.

This is not SolidCraft and proves nothing about its kernel. It applies a
configuration row, the reader's parameters and the suppression rules, cuts the
axis-aligned boxes exactly on their own grid, and reports faces and circular
edges in the shape of model.faces and model.edges. Sketch extrusions add
segment walls clipped to the stock envelope; the grid uses the envelope of
a new profile and does not resolve its curved cross section. Cylinders are not
subtracted from planar faces.
"""
import csv
import importlib.util
import itertools
import json
import math
import random
import sys
from pathlib import Path

GEN = Path(__file__).resolve().parents[1] / 'vendors/hiwin/cg/guideway'


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


rules_module = _load('cg_model_rules', GEN / 'src/guideway.py')
_commands = {}


def commands(design):
    if design not in _commands:
        path = GEN / 'parametric' / design / f'{design}.recipe.json'
        _commands[design] = json.loads(path.read_text())['commands']
    return _commands[design]


def lengths():
    with (GEN / 'data/lengths.csv').open() as stream:
        return {int(r['size']): r for r in csv.DictReader(stream)}


def reader_parameters(part):
    """What src/reader/*.rhai passes for one code, restated for the tests."""
    out = {}
    if part.kind != 'block':
        row = lengths()[part.size]
        stations = round((part.length - 2 * float(row['E'])) / float(row['P'])) + 1
        out.update(rail_length=part.length, bottom_mount=int(part.mounting == 'T'),
                   station_count=stations, station_copies=max(stations, 2))
    if part.kind != 'rail':
        standard = float(rules_module.BLOCKS[part.model]['L'])
        length = rules_module.sealed_length(part.model, part.options)
        out['seal_extra'] = length - standard
        out['block_count'] = part.count
        out['block_gap'] = 0
        if part.kind == 'assembly':
            gap = (part.length - part.count * length) / (part.count + 1)
            out.update(block_gap=gap, block_pitch=length + gap, block_copies=max(part.count, 2))
    return out


def design_of(part):
    return {'rail': 'cg-guideway', 'block': 'cg-block', 'assembly': 'cg-assembly'}[part.kind]


def applies(condition, env):
    kind = condition['type']
    if kind == 'all':
        return all(applies(c, env) for c in condition['conditions'])
    if kind == 'not':
        return not applies(condition['condition'], env)
    value, target = env[condition['parameter']], float(condition['expression'])
    return value >= target if condition['operator'] == 'ge' else value == target


def state(part):
    """(parameter values, suppression by feature) after inserting this code."""
    cmds = commands(design_of(part))
    env = {}
    for c in cmds:
        p = c['params']
        if c['command'] == 'parameters.add' and p.get('unit') != 'text':
            env[p['name']] = float(eval(p['expression'], {'__builtins__': {}, 'sqrt': math.sqrt}, env))
    wanted = f'CGR{part.size}' if part.kind == 'rail' else part.model
    values = next(c['params']['values'] for c in cmds
                  if c['command'] == 'config.row' and c['params']['name'] == wanted)
    suppressed = {}
    for key, value in values.items():
        prefix, name = key.split(':', 1)
        if prefix == 'param':
            env[name] = float(value)
        else:
            suppressed[name] = value
    env.update(reader_parameters(part))
    # Recompute dependent parameters after the configuration changes WR/HR.
    for c in cmds:
        p = c['params']
        if c['command'] == 'parameters.add' and p.get('unit') != 'text':
            try:
                float(p['expression'])
            except ValueError:
                env[p['name']] = float(eval(p['expression'],
                    {'__builtins__': {}, 'sqrt': math.sqrt}, env))
    for c in cmds:
        if c['command'] == 'config.rule':
            for rule in c['params']['rules']:
                if applies(rule['condition'], env):
                    suppressed[rule['effect']['feature']] = rule['effect']['value']
    return env, suppressed


def features(part):
    """body name -> [(operation, kind, data)] in timeline order."""
    env, suppressed = state(part)

    def number(value):
        return float(eval(value, {'__builtins__': {}, 'sqrt': math.sqrt}, env)) if isinstance(value, str) else float(value)

    bodies, made = {}, {}
    for c in commands(design_of(part)):
        kind, p = c['command'], c['params']
        name = p.get('name')
        if suppressed.get(name):
            continue
        if kind == 'sketch.create':
            sketch_start = number(p['plane']['origin'][1])
            continue
        if kind == 'sketch.line':
            sketch_points = [( -number(x), number(z)) for x, z in p['points']]
            continue
        if kind == 'solid.extrude':
            body = p.get('body_name') or p['targets'][0]
            item = (p.get('operation', 'new'), 'profile',
                    (sketch_points, sketch_start, sketch_start + number(p['distance'])))
        elif kind == 'solid.box':
            body = p.get('body_name') or p['targets'][0]
            lo = [number(v) for v in p['corner']]
            size = [number(p[k]) for k in ('length', 'width', 'height')]
            assert all(v > 0 for v in size), (part.code, name, size)
            item = (p.get('operation', 'new'), 'box', (lo, [a + b for a, b in zip(lo, size)]))
        elif kind == 'solid.cylinder':
            body = p['targets'][0]
            item = (p['operation'], 'cylinder',
                    ([number(v) for v in p['base']], 'XYZ'.index(p['axis']),
                     number(p['diameter']) / 2, number(p['height'])))
            assert item[2][2] > 0 and item[2][3] > 0, (part.code, name)
        elif kind == 'solid.pattern.rectangular' and 'features' in p:
            count, spacing = int(number(p['count1'])), number(p['spacing1'])
            for feature in p['features']:
                if feature not in made:
                    continue
                body, (operation, shape, (base, axis, radius, height)) = made[feature]
                for i in range(1, count):
                    moved = [b + d * spacing * i for b, d in zip(base, p['dir1'])]
                    bodies[body].append((operation, shape, (moved, axis, radius, height)))
            continue
        elif kind == 'solid.pattern.rectangular':
            count, spacing = int(number(p['count1'])), number(p['spacing1'])
            for source in p['bodies']:
                for i in range(1, count):
                    shift = [d * spacing * i for d in p['dir1']]
                    copy = []
                    for operation, shape, data in bodies[source]:
                        if shape == 'box':
                            moved = tuple([a + s for a, s in zip(corner, shift)] for corner in data)
                        elif shape == 'profile':
                            points, y0, y1 = data
                            moved = ([(x+shift[0], z+shift[2]) for x, z in points],
                                     y0+shift[1], y1+shift[1])
                        else:
                            moved = ([a + s for a, s in zip(data[0], shift)], *data[1:])
                        copy.append((operation, shape, moved))
                    bodies[f'{source} {i}'] = copy
            continue
        else:
            continue
        bodies.setdefault(body, []).append(item)
        made[name] = (body, item)
    return bodies


def circle(x, y, z, radius):
    """Two half arcs of one horizontal circular edge."""
    a, m, b, n = ([x + radius, y, z], [x, y + radius, z], [x - radius, y, z], [x, y - radius, z])
    return [dict(start=a, mid=m, end=b, length=math.pi * radius),
            dict(start=b, mid=n, end=a, length=math.pi * radius)]


def solidify(ops):
    """(bbox, faces, edges) of one body."""
    boxes = [(op, data) for op, shape, data in ops if shape == 'box']
    profiles = [(op, data) for op, shape, data in ops if shape == 'profile']
    for op, (points, y0, y1) in profiles:
        if op == 'new':
            boxes.append((op, ([min(x for x,z in points), y0, min(z for x,z in points)],
                               [max(x for x,z in points), y1, max(z for x,z in points)])))
    grid = [sorted({round(data[i][axis], 7) for _, data in boxes for i in (0, 1)})
            for axis in range(3)]
    solid = set()
    for op, (lo, hi) in boxes:
        spans = [range(grid[a].index(round(lo[a], 7)), grid[a].index(round(hi[a], 7)))
                 for a in range(3)]
        cells = set(itertools.product(*spans))
        solid = solid - cells if op == 'cut' else solid | cells
    lo = [min(grid[a][cell[a]] for cell in solid) for a in range(3)]
    hi = [max(grid[a][cell[a] + 1] for cell in solid) for a in range(3)]
    faces, edges = [], []
    for axis in range(3):
        u, v = [a for a in range(3) if a != axis]
        for sign in (-1, 1):
            boundary = {}
            for cell in solid:
                beyond = list(cell)
                beyond[axis] += sign
                if tuple(beyond) not in solid:
                    boundary.setdefault(cell[axis] + (sign > 0), set()).add((cell[u], cell[v]))
                    # Every exposed box cell contributes its boundary edges.
                    corners = []
                    for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        point = [0, 0, 0]
                        point[axis] = grid[axis][cell[axis] + (sign > 0)]
                        point[u], point[v] = grid[u][cell[u]+du], grid[v][cell[v]+dv]
                        corners.append(point)
                    for a, b in zip(corners, corners[1:] + corners[:1]):
                        edges.append(dict(start=a, mid=[(x+y)/2 for x, y in zip(a,b)],
                                          end=b, length=math.dist(a,b)))
            for plane, todo in boundary.items():
                while todo:
                    stack, area, moment = [todo.pop()], 0, [0, 0]
                    while stack:
                        i, j = stack.pop()
                        du = grid[u][i + 1] - grid[u][i]
                        dv = grid[v][j + 1] - grid[v][j]
                        area += du * dv
                        moment[0] += du * dv * (grid[u][i] + grid[u][i + 1]) / 2
                        moment[1] += du * dv * (grid[v][j] + grid[v][j + 1]) / 2
                        for step in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                            if step in todo:
                                todo.remove(step)
                                stack.append(step)
                    centroid = [0, 0, 0]
                    centroid[axis] = grid[axis][plane]
                    centroid[u], centroid[v] = moment[0] / area, moment[1] / area
                    normal = [0, 0, 0]
                    normal[axis] = sign
                    faces.append(dict(surface_type='plane', plane_normal=normal, centroid=centroid, area=area))

    for op, (points, y0, y1) in profiles:
        signed_area = sum(x*zz-xx*z for (x,z),(xx,zz) in
                          zip(points, points[1:]+points[:1]))
        for (x,z), (xx,zz) in zip(points, points[1:]+points[:1]):
            if op == 'cut':
                # Clip the sketch wall to the stock envelope. Cutters extend
                # beyond it; their outboard walls are not model faces.
                t0, t1 = 0., 1.
                for start, delta, low, high in ((x, xx-x, lo[0], hi[0]),
                                               (z, zz-z, lo[2], hi[2])):
                    if abs(delta) < 1e-12:
                        if not low <= start <= high:
                            t1 = -1
                    else:
                        a, b = sorted(((low-start)/delta, (high-start)/delta))
                        t0, t1 = max(t0, a), min(t1, b)
                if t1 <= t0:
                    continue
                x, xx, z, zz = (x+(xx-x)*t0, x+(xx-x)*t1,
                                z+(zz-z)*t0, z+(zz-z)*t1)
            length = math.hypot(xx-x, zz-z)
            if length < 1e-10:
                continue
            sign = (1 if signed_area > 0 else -1) * (-1 if op == 'cut' else 1)
            normal = [sign*(zz-z)/length, 0, sign*(x-xx)/length]
            faces.append(dict(surface_type='plane', plane_normal=normal,
                              centroid=[(x+xx)/2, (y0+y1)/2, (z+zz)/2],
                              area=length*(y1-y0)))
            for y in (y0, y1):
                a, b = [x,y,z], [xx,y,zz]
                edges.append(dict(start=a, mid=[(v+w)/2 for v,w in zip(a,b)],
                                  end=b, length=length))

    def material(point):
        cell = []
        for a in range(3):
            below = [i for i in range(len(grid[a]) - 1) if grid[a][i] <= point[a] <= grid[a][i + 1]]
            if not below:
                return False
            cell.append(below[0])
        return tuple(cell) in solid

    cylinders = [(op, data) for op, shape, data in ops if shape == 'cylinder']
    for op, (base, axis, radius, height) in cylinders:
        start, end = base[axis], base[axis] + height
        direction = [0, 0, 0]
        direction[axis] = 1
        faces.append(dict(surface_type='cylinder',
                          cylinder=dict(origin=list(base), axis=direction, radius=radius)))
        if op == 'join':
            lo[axis], hi[axis] = min(lo[axis], start), max(hi[axis], end)
            centroid = list(base)
            faces.append(dict(surface_type='plane', plane_normal=[-d for d in direction],
                              centroid=centroid, area=math.pi*radius**2))
            continue
        if axis != 2:
            # Side ports end in material at one end and open at the other.
            for level, sign in ((start, 1), (end, -1)):
                point = list(base)
                point[axis] = level
                probe = list(point)
                probe[axis] -= sign * 1e-5
                if material(probe):
                    normal = [0, 0, 0]
                    normal[axis] = sign
                    faces.append(dict(surface_type='plane', plane_normal=normal,
                                      centroid=point, area=math.pi*radius**2))
                for edge in circle(0, 0, level, radius):
                    for key in ('start', 'mid', 'end'):
                        x, y, z = edge[key]
                        edge[key] = [z, base[1]+x, base[2]+y]
                    edges.append(edge)
            continue
        # The part of this hole in material, less any larger coaxial hole.
        marks = sorted({start, end, *[z for z in grid[2] if start < z < end]})
        inside = []
        for z0, z1 in zip(marks, marks[1:]):
            if material([base[0], base[1], (z0 + z1) / 2]):
                inside.append((z0, z1))
        if not inside:
            continue
        low, high = inside[0][0], inside[-1][1]
        for _, (other, other_axis, other_radius, other_height) in cylinders:
            if (other_axis == 2 and other_radius > radius
                    and abs(other[0] - base[0]) < 1e-9 and abs(other[1] - base[1]) < 1e-9):
                high = min(high, other[2])
        for z in (low, high):
            edges.extend(circle(base[0], base[1], z, radius))
        # A blind floor or a counterbore's annular floor faces the opening.
        if low > lo[2] + 1e-7:
            smaller = [r for _, (b, a, r, h) in cylinders
                       if a == axis and r < radius and b[:2] == base[:2]
                       and b[2] <= low < b[2]+h]
            area = math.pi*(radius**2 - (max(smaller)**2 if smaller else 0))
            faces.append(dict(surface_type='plane', plane_normal=[0,0,1],
                              centroid=[base[0],base[1],low], area=area))
    # Split cylindrical walls and mix kernel enumeration order deterministically.
    split = []
    for face in faces:
        if 'cylinder' in face:
            split.append(dict(face, cylinder=dict(face['cylinder'])))
    faces.extend(split)
    random.Random(71).shuffle(faces)
    random.Random(93).shuffle(edges)
    return (lo, hi), faces, edges


def model(code, shift=(0, 0, 0)):
    """(part, inspect.measure reply, [(one-body measurement, faces, edges)])."""
    part = rules_module.parse(code)
    components, listed = [], []
    for name, ops in features(part).items():
        (lo, hi), faces, edges = solidify(ops)

        def move(point):
            return [a + s for a, s in zip(point, shift)]

        for face in faces:
            if 'centroid' in face:
                face['centroid'] = move(face['centroid'])
            if 'cylinder' in face:
                face['cylinder']['origin'] = move(face['cylinder']['origin'])
        edges = [dict(e, start=move(e['start']), mid=move(e['mid']), end=move(e['end']))
                 for e in edges]
        body = dict(name=name, closed=True, bbox=dict(min=move(lo), max=move(hi)))
        listed.append(body)
        components.append(({'bodies': [body]}, faces, edges))
    return part, {'bodies': listed}, components
