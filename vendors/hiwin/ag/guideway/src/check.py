"""Spec check of an inserted AG station grid against catalog G99TE24-2410 pp.209-210.

Every value is measured from the built bodies (bounding boxes, planar faces,
cylindrical faces and their circular rims); the design's tables and parameters
are never read. Frame: X rails run along X on their base z = min, Y rails run
along Y above them on their base z = max. Each block carries an X carriage and
a Y carriage; for a carriage, u is along its rail, v across it and w is the
height from its own rail base toward the other rail.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .catalogue import SIZES, LENGTHS

TOL = 0.005
HOLE_WINDOW = 0.45
DIM = 'S210 p.210'
LEN = 'S209 p.209'


def body_names(count):
    """(rails, blocks, nipples) that a grid with `count` blocks per rail holds."""
    rails = [f'{axis} rail {i}' for axis in 'XY' for i in range(1, count + 1)]
    blocks = [f'Block {i}' for i in range(1, count * count + 1)]
    nipples = [f'{block} {axis} nipple' for block in blocks for axis in 'XY']
    return rails, blocks, nipples


def circle(edge):
    """(center, radius) of a circular edge, full or partial; None for a line."""
    a, m, b = edge['start'], edge['mid'], edge['end']
    if math.dist(a, b) < 1e-6:
        center = [(p + q) / 2 for p, q in zip(a, m)]
        radius = math.dist(a, m) / 2
    else:
        u = [p - q for p, q in zip(m, a)]
        v = [p - q for p, q in zip(b, a)]
        uu, vv, uv = (sum(p * q for p, q in zip(s, t)) for s, t in ((u, u), (v, v), (u, v)))
        det = uu * vv - uv * uv
        if det <= 1e-12 * max(uu * vv, 1e-12):
            return None
        s = (uu * vv - vv * uv) / (2 * det)
        t = (uu * vv - uu * uv) / (2 * det)
        center = [p + s * q + t * r for p, q, r in zip(a, u, v)]
        radius = math.dist(center, a)
    if radius < 1e-6:
        return None
    return center, radius


def lines_along(faces, edges, axis):
    """Cylinder axis lines parallel to `axis`, each with the levels of its circular rims."""
    circles = [c for c in map(circle, edges) if c]
    found = []
    for wall in hole_cylinders(faces):
        if abs(wall['axis'][axis]) < 1 - 1e-7:
            continue
        across = [i for i in range(3) if i != axis]
        levels = []
        for center, radius in circles:
            if (abs(radius - wall['radius']) < TOL
                    and all(abs(center[i] - wall['origin'][i]) < TOL for i in across)):
                if not any(abs(center[axis] - seen) < TOL for seen in levels):
                    levels.append(center[axis])
        found.append(dict(at=wall['origin'], radius=wall['radius'], levels=sorted(levels)))
    return found


def planes(faces, axis):
    """(position, centroid) of every planar face normal to `axis`."""
    return [(f['centroid'][axis], f['centroid']) for f in faces
            if f.get('plane_normal') and abs(f['plane_normal'][axis]) > 1 - 1e-7]


def extent(box, axis):
    return box['max'][axis] - box['min'][axis] if box else None


def middle(box, axis):
    return (box['max'][axis] + box['min'][axis]) / 2


def difference(a, b):
    return None if a is None or b is None else a - b


def rail_rows(rows, part, spec, name, body, faces, edges):
    axis = 0 if name.startswith('X') else 1
    across = 1 - axis
    length = part.x_length if axis == 0 else part.y_length
    box = body.get('bbox')
    rows.num(name + ' length', length, extent(box, axis), TOL, LEN)
    rows.num(name + ' WR', float(spec['WR']), extent(box, across), TOL, DIM)
    rows.num(name + ' HR', float(spec['HR']), extent(box, 2), TOL, DIM)
    if not box:
        return
    height = float(spec['HR'])
    base = box['min'][2] if axis == 0 else box['max'][2]
    sign = 1 if axis == 0 else -1
    walls = lines_along(faces, edges, 2)
    pitch = float(spec['P'])
    end = float(LENGTHS[part.model[2:4]]['end'])
    count = round((length - 2 * end) / pitch) + 1
    for label, diameter, depth_label, bottom, top in (
            ('D', float(spec['D']), 'h', height - float(spec['h']), height),
            ('d', float(spec['d']), 'bore depth', 0.0, height - float(spec['h']))):
        holes = sorted((w for w in walls if abs(2 * w['radius'] - diameter) < TOL),
                       key=lambda w: w['at'][axis])
        rows.eq(f'{name} {label} hole count', count, len(holes), LEN)
        if not holes:
            rows.num(f'{name} {label}', diameter, None, TOL, DIM)
            rows.num(f'{name} {depth_label}', top - bottom, None, TOL, DIM)
            continue
        for i, hole in enumerate(holes, 1):
            prefix = f'{name} hole {i} '
            rows.num(prefix + label, diameter, 2 * hole['radius'], TOL, DIM)
            rows.num(prefix + label + ' centered', middle(box, across), hole['at'][across], TOL, DIM)
            levels = sorted(sign * (z - base) for z in hole['levels'])
            found = len(levels) == 2
            rows.num(prefix + depth_label, top - bottom,
                     levels[1] - levels[0] if found else None, TOL, DIM)
            rows.num(prefix + depth_label + ' position', top, levels[1] if found else None, TOL, DIM)
        along = [hole['at'][axis] for hole in holes]
        rows.num(f'{name} {label} E first', end, along[0] - box['min'][axis], TOL, LEN)
        rows.num(f'{name} {label} E last', end, box['max'][axis] - along[-1], TOL, LEN)
        for i in range(1, len(along)):
            rows.num(f'{name} {label} P {i}', pitch, along[i] - along[i - 1], TOL, DIM)


def nearest(boxes, axis, value):
    """The rail body whose centerline lies closest to `value` on `axis`."""
    present = [box for box in boxes if box]
    return min(present, key=lambda box: abs(middle(box, axis) - value)) if present else None


def carriage_holes(spec, faces, edges, box, axis):
    """Mounting hole lines on the two faces normal to the carriage axis.

    The window on the diameter only tells them from other bores, so a wrongly
    sized hole is still selected and fails its M row. Screws of the other
    carriage's end caps run along the same axis but sit out near the block's
    ends, past three quarters of the half length.
    """
    across = 1 - axis
    center = middle(box, across)
    reach = 0.75 * extent(box, across) / 2
    return [w for w in lines_along(faces, edges, axis)
            if abs(2 * w['radius'] - float(spec['M'])) < HOLE_WINDOW
            and abs(w['at'][across] - center) < reach]


def mouths(holes, axis):
    """Positions of the two mounting faces, from the outermost hole rims."""
    levels = [level for hole in holes for level in hole['levels']]
    return (min(levels), max(levels)) if levels else (None, None)


def block_rows(rows, part, spec, name, probe, rails, nipples):
    box = probe['body'].get('bbox')
    faces, edges = probe['faces'], probe['edges']
    rows.true(name + ' closed body', probe['body'].get('closed'), DIM)
    for axis, label in ((0, 'X'), (1, 'Y')):
        rows.num(f'{name} L along {label}', float(spec['L']), extent(box, axis), TOL, DIM)
    if not box:
        return
    under = nearest(rails['X'], 1, middle(box, 1))
    over = nearest(rails['Y'], 0, middle(box, 0))
    base = {0: under['min'][2] if under else None, 1: over['max'][2] if over else None}
    holes = {axis: carriage_holes(spec, faces, edges, box, axis) for axis in (0, 1)}
    face_at = {axis: mouths(holes[axis], axis) for axis in (0, 1)}
    for axis, label in ((0, 'X'), (1, 'Y')):
        rail = under if axis == 0 else over
        carriage_rows(rows, part, spec, f'{name} {label} carriage', axis, box, rail,
                      base, holes, face_at, faces, edges, nipples[label])


def carriage_rows(rows, part, spec, name, axis, box, rail, base, holes, face_at,
                  faces, edges, nipple):
    f = lambda key: float(spec[key])
    across = 1 - axis
    sign = 1 if axis == 0 else -1
    own = base[axis]
    height = lambda z: None if own is None or z is None else sign * (z - own)
    uc, vc = middle(box, axis), middle(box, across)
    rows.num(name + ' rail centered', vc, middle(rail, across) if rail else None, TOL, DIM)
    rows.num(name + ' H1', f('H1'), height(box['min' if axis == 0 else 'max'][2]), TOL, DIM)

    mine = holes[axis]
    low, high = face_at[axis]
    rows.num(name + ' L1', f('L1'), difference(high, low), TOL, DIM)
    half = None if low is None else (high - low) / 2
    two_rows = part.model.endswith('H')
    expected = 5 if two_rows else 2
    rows.eq(name + ' mounting hole axes', expected, len(mine), DIM)
    for i, hole in enumerate(mine, 1):
        prefix = f'{name} mounting hole {i} '
        rows.num(prefix + 'M', f('M'), 2 * hole['radius'], TOL, DIM)
        levels = hole['levels']
        blind = len(levels) == 4
        rows.num(prefix + 'l near', f('l'), levels[1] - levels[0] if blind else None, TOL, DIM)
        rows.num(prefix + 'l far', f('l'), levels[3] - levels[2] if blind else None, TOL, DIM)

    grid = [(h['at'][across] - vc, height(h['at'][2])) for h in mine] if own is not None else []
    levels = sorted({round(w, 3) for _, w in grid})
    far = levels[-1] if levels else None
    far_row = [v for v, w in grid if abs(w - far) < TOL] if grid else []
    near_row = [v for v, w in grid if levels and abs(w - levels[0]) < TOL]
    rows.num(name + ' C4', f('C4'), far, TOL, DIM)
    rows.num(name + ' B', f('B'), max(far_row) - min(far_row) if far_row else None, TOL, DIM)
    side_low, side_high = face_at[across]
    for label, value in (('left', None if not near_row or side_low is None else vc + min(near_row) - side_low),
                         ('right', None if not near_row or side_high is None else side_high - vc - max(near_row))):
        rows.num(f'{name} B1 {label}', f('B1'), value, TOL, DIM)
    if two_rows:
        rows.eq(name + ' hole rows', 2, len(levels), DIM)
        near = levels[0] if len(levels) == 2 else None
        rows.num(name + ' C1', f('C1'), near, TOL, DIM)
        rows.num(name + ' C', f('C'), difference(far, near), TOL, DIM)
        rows.num(name + ' far row middle hole', 0, sorted(far_row)[1] if len(far_row) == 3 else None, TOL, DIM)
    # N runs from the block face to the far side of the rail.
    rows.num(name + ' N', f('N'),
             difference(rail['max'][across], side_low) if rail else None, TOL, DIM)

    beyond = lambda point: half is not None and abs(point[axis] - uc) > half + TOL
    sides = [p for p, c in planes(faces, across) if beyond(c)]
    rows.num(name + ' L2', f('L2'), max(sides) - min(sides) if sides else None, TOL, DIM)
    tops = [height(p) for p, c in planes(faces, 2) if beyond(c)] if own is not None else []
    rows.num(name + ' C3', f('C3'), difference(far, max(tops) if tops else None), TOL, DIM)

    for label, key, candidates in (
            ('K1', 'K1', [w for w in lines_along(faces, edges, 2)
                          if abs(w['at'][across] - vc) < TOL and beyond(w['at'])]),
            ('K2', 'K2', [w for w in lines_along(faces, edges, across) if beyond(w['at'])])):
        rows.eq(f'{name} {label} screw axes', 2, len(candidates), DIM)
        for i, wall in enumerate(sorted(candidates, key=lambda w: w['at'][axis]), 1):
            rows.num(f'{name} {label} {i}', f(key),
                     None if half is None else abs(wall['at'][axis] - uc) - half, TOL, DIM)
        if not candidates:
            rows.num(f'{name} {label}', f(key), None, TOL, DIM)

    ports = [w for w in lines_along(faces, edges, axis)
             if abs(w['at'][across] - vc) < TOL and abs(2 * w['radius'] - f('M')) >= HOLE_WINDOW]
    port = ports[0] if len(ports) == 1 else None
    z = port['at'][2] if port else None
    rows.num(name + ' H2 end port', f('H2'), height(z), TOL, DIM)
    # H3 uses the other rail's base; the two carriages are turned over.
    other = base[across]
    screws = [w for w in lines_along(faces, edges, across) if beyond(w['at'])]
    for i, screw in enumerate(sorted(screws, key=lambda w: w['at'][axis]), 1):
        measured = None if other is None else -sign * (screw['at'][2] - other)
        label = f'{name} H3 side screw {i} from the other rail base'
        if part.model == 'AG20H':
            rows.num(label, f('H3'), measured, TOL, DIM)
        else:
            reason = ('printed 31, drawn 39 from the same base; it fits when measured from the other rail base'
                      if part.model.startswith('AG25') else
                      'printed 31.2, inferred 50.8 from the same base from AG25; it fits when measured from the other rail base; no AG30 drawing has these proportions')
            rows.conflict(label, f('H3'), measured, TOL, DIM, reason)
    if not screws:
        rows.num(name + ' H3 side screw axis', f('H3'), None, TOL, DIM)

    nbox = nipple.get('bbox')
    rows.num(name + ' G', f('G'), extent(nbox, axis), TOL, DIM)
    rows.num(name + ' nipple seat', uc - f('L') / 2, nbox['max'][axis] if nbox else None, TOL, DIM)
    rows.num(name + ' nipple height', f('H2'),
             height(middle(nbox, 2)) if nbox else None, TOL, DIM)


def evaluate(part, bodies, probes):
    """bodies: name -> inspect.measure record; probes: name -> {faces, edges}."""
    spec = SIZES[part.model]
    rows = Rows()
    rails, blocks, nipples = body_names(part.blocks)
    for item in ("block mass (kg)", "rail mass per length (kg/m)"):
        rows.rows.append((GAP, item, "not published", "not checked", "", DIM,
                          "DECLARED GAP: Chapter 2-12 prints neither mass nor density; "
                          "no mass comparison or inferred density is claimed."))
    expected = rails + blocks + nipples
    for name in expected:
        rows.eq('one body ' + name, 1, 1 if name in bodies else 0, 'S203 p.203')
    rows.eq('unexpected bodies', 0, len(set(bodies) - set(expected)), 'S203 p.203')
    probe = lambda name: probes.get(name) or dict(faces=[], edges=[])
    for name in rails:
        rail_rows(rows, part, spec, name, bodies.get(name, {}), probe(name)['faces'], probe(name)['edges'])
    boxes = {axis: [bodies.get(f'{axis} rail {i}', {}).get('bbox') for i in range(1, part.blocks + 1)]
             for axis in 'XY'}
    for i, under in enumerate(boxes['X'], 1):
        over = boxes['Y'][i - 1]
        rows.num(f'assembly H rail pair {i}', float(spec['H']),
                 over['max'][2] - under['min'][2] if under and over else None, TOL, DIM)
    for name in blocks:
        block_rows(rows, part, spec, name, dict(body=bodies.get(name, {}), **probe(name)), boxes,
                   {axis: bodies.get(f'{name} {axis} nipple', {}) for axis in 'XY'})
    return rows


def reply(response, key):
    if isinstance(response, list):
        response = response[0] if len(response) == 1 else {}
    return response.get(key, []) if isinstance(response, dict) else []


def check(part, design, out):
    measured = run_measure(design, [{'command': 'inspect.measure', 'params': {}}], out, 'ag-bodies')[0]
    records = measured.get('bodies', [])
    bodies = {body.get('name'): body for body in records}
    rails, blocks, _ = body_names(part.blocks)
    wanted = [name for name in rails + blocks if name in bodies]
    commands = [{'command': command, 'params': {'body': name}}
                for name in wanted for command in ('model.faces', 'model.edges')]
    results = run_measure(design, commands, out, 'ag-geometry') if commands else []
    probes = {name: dict(faces=reply(results[2 * i], 'faces'), edges=reply(results[2 * i + 1], 'edges'))
              for i, name in enumerate(wanted)}
    rows = evaluate(part, bodies, probes)
    rows.eq('unique body names', len(records), len(bodies), 'S203 p.203')
    return rows
