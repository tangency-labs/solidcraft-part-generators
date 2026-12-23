"""Spec check of an inserted flanged linear bushing against MISUMI 2019 US pp.380-381, read from data/ on its own.

The bushing lies along X, the free end face of the flange at x = 0 and the far end of the sleeve at x = L. Compact flats are at
y = +-(D+6)/2 and the holes of the two-hole flange are on the Z axis. Square flats are on the Y and Z axes, the holes at 45 degrees.

Holes and counterbores are read from the circular and straight edges of the inserted body: the face each counterbore opens to, its
depth, its diameter and, on the compact single types, the direction in which each recess is open.

Never checked (not modeled): balls, retainer, seals and their seats, the rounds on the flange and sleeve ends, the relief groove at
the flange root, grease, material, hardness, plating, load ratings, accuracy and mass.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .catalogue import COMPACT_OVER_D

NEAR = .005


def spot(a, b):
    return math.dist(a, b) < NEAR


def circle(edge):
    """(x, (y, z), radius) of a circle or arc in a plane x = constant, else None."""
    a, b, c = (edge.get(k) for k in ('start', 'mid', 'end'))
    if a is None or b is None or c is None or max(abs(a[0] - b[0]), abs(a[0] - c[0])) > NEAR:
        return None
    if spot(a, c):                                     # a full circle: the middle point is opposite the start
        if spot(a, b):
            return None
        return a[0], ((a[1] + b[1]) / 2, (a[2] + b[2]) / 2), math.dist(a, b) / 2
    (ay, az), (by, bz), (cy, cz) = a[1:], b[1:], c[1:]
    d = 2 * (ay * (bz - cz) + by * (cz - az) + cy * (az - bz))
    if abs(d) < 1e-6:
        return None
    squares = [p[1] ** 2 + p[2] ** 2 for p in (a, b, c)]
    y = (squares[0] * (bz - cz) + squares[1] * (cz - az) + squares[2] * (az - bz)) / d
    z = (squares[0] * (cy - by) + squares[1] * (ay - cy) + squares[2] * (by - ay)) / d
    return a[0], (y, z), math.dist((y, z), (ay, az))


def segment(edge):
    """(x, (y, z), (y, z)) of a straight edge in a plane x = constant, else None."""
    a, b, c = (edge.get(k) for k in ('start', 'mid', 'end'))
    if a is None or b is None or c is None or spot(a, c) or max(abs(a[0] - b[0]), abs(a[0] - c[0])) > NEAR:
        return None
    if not spot(b, [(p + q) / 2 for p, q in zip(a, c)]):
        return None
    return a[0], (a[1], a[2]), (c[1], c[2])


def levels(circles, center, radius):
    """The x stations at which an arc of this radius about this center is found."""
    out = []
    for x, at, r in sorted(circles):
        if spot(at, center) and abs(r - radius) < NEAR and not any(abs(x - y) < NEAR for y in out):
            out.append(x)
    return out


def centers(part, spec):
    if part.shape == 'round':
        half = spec['pitch_d'] / 2
        return [(half, 0), (0, half), (-half, 0), (0, -half)]
    if part.shape == 'square':
        half = spec['pitch_d'] / (2 * math.sqrt(2))
        return [(half, half), (half, -half), (-half, -half), (-half, half)]
    if part.holes == 2:
        return [(0, spec['compact_a'] / 2), (0, -spec['compact_a'] / 2)]
    f, a = spec['compact_f'] / 2, spec['compact_a'] / 2
    return [(f, a), (f, -a), (-f, -a), (-f, a)]


def sides(part, center, radius):
    """The straight floor edges of the recess about one hole, as (point on the line, unit direction of the line, unit normal that
    the edge must not lie behind, least distance along that normal)."""
    y, z = center
    sign = lambda v: 1 if v > NEAR else -1 if v < -NEAR else 0
    if part.shape == 'square':                        # the chord through the hole center, outside the half circle
        u = (sign(y) / math.sqrt(2), sign(z) / math.sqrt(2))
        v = (-u[1], u[0])
        return [((y, z), v, (s * v[0], s * v[1]), radius) for s in (1, -1)]
    if part.holes == 2 or part.shape == 'round':      # open radially: two sides from the hole outward
        u = (sign(y), sign(z))
        v = (-u[1], u[0])
        return [((y + s * radius * v[0], z + s * radius * v[1]), u, u, 0) for s in (1, -1)]
    u, v = (sign(y), 0), (0, sign(z))                 # open to the rim and to the flat
    return [((y - radius * u[0], z), v, v, 0), ((y, z - radius * v[1]), u, u, 0)]


def bulge(edges, floor, center, radius):
    """For each arc of the recess about one hole on its floor: how far its middle lies outward of the hole center, along the radius."""
    out = []
    for edge in edges:
        found = circle(edge)
        if found and abs(found[0] - floor) < NEAR and spot(found[1], center) and abs(found[2] - radius) < NEAR:
            middle = edge['mid'][1:]
            out.append(sum((m - c) * c for m, c in zip(middle, center)) / math.hypot(*center))
    return out


def side_found(lines, floor, side):
    point, along, normal, least = side
    for x, a, b in lines:
        if abs(x - floor) > NEAR:
            continue
        on = all(abs((p[0] - point[0]) * along[1] - (p[1] - point[1]) * along[0]) < NEAR for p in (a, b))
        if on and all((p[0] - point[0]) * normal[0] + (p[1] - point[1]) * normal[1] > least - NEAR for p in (a, b)):
            return True
    return False


def evaluate(part, measurement, faces, edges):
    rows = Rows()
    src = f"S1 p.{part.spec['page']}"
    spec = {k: float(v) for k, v in part.spec.items() if k not in ('key', 'source', 'page', 'status') and v}
    count = part.holes
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    box = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    lo, hi = box.get('min'), box.get('max')
    across = {'round': (spec['flange_h'], spec['flange_h']),
              'square': (spec.get('square_w'), spec.get('square_w')),
              'compact': (spec['outer_d'] + COMPACT_OVER_D, spec['flange_h'])}[part.shape]
    rows.num('free end face of the flange at x', 0, lo[0] if lo else None, NEAR, src)
    rows.num('L length', spec['length'], hi[0] - lo[0] if lo else None, NEAR, src)
    for axis, name, value in ((1, {'round': 'H over Y', 'square': 'W over Y', 'compact': 'D+6 over the flats (Y)'}[part.shape], across[0]),
                              (2, {'round': 'H over Z', 'square': 'W over Z', 'compact': 'H over Z'}[part.shape], across[1])):
        rows.num(name, value, hi[axis] - lo[axis] if lo else None, NEAR, src)
        rows.num(name + ', centered', 0, (hi[axis] + lo[axis]) / 2 if lo else None, NEAR, src)
    cylinders = [c for c in hole_cylinders(faces) if abs(c['axis'][0]) > .999999]
    coaxial = sorted(c['radius'] for c in cylinders if math.hypot(*c['origin'][1:]) < NEAR)
    rows.eq('coaxial cylinders (bore, sleeve, flange rim)', 3, len(coaxial), src)
    for index, (name, key) in enumerate((('dr bore', 'shaft_d'), ('D outside', 'outer_d'), ('H flange diameter', 'flange_h'))):
        rows.num(name, spec[key], 2 * coaxial[index] if len(coaxial) == 3 else None, NEAR, src)
    off = [c for c in cylinders if math.hypot(*c['origin'][1:]) >= NEAR]
    axes = []
    for c in off:
        if not any(spot(c['origin'][1:], at) for at in axes):
            axes.append(c['origin'][1:])
    rows.eq('mounting holes', count, len(axes), src)

    circles = [c for c in map(circle, edges) if c]
    lines = [s for s in map(segment, edges) if s]
    rim = levels(circles, (0, 0), spec['flange_h'] / 2)
    rows.num('T flange thickness', spec['flange_t'], max(rim) if rim else None, NEAR, src)
    hole_r = spec['mounting_d'] / 2
    bore_r = spec['counterbore_d'] / 2
    back = part.style == 'opposite'
    thick, depth = spec['flange_t'], spec['counterbore_depth']
    open_face, floor = (thick, thick - depth) if back else (0, depth)
    far_face = 0 if back else thick
    word = 'the flange face toward the body' if back else 'the free end face'
    for index, center in enumerate(centers(part, spec), 1):
        name = f'hole {index} at y {center[0]:+.6g} z {center[1]:+.6g}'
        radii = sorted(c['radius'] for c in off if spot(c['origin'][1:], center))
        rows.eq(f'{name}: hole and counterbore walls', 2, len(radii), src)
        rows.num(f'{name}: d', spec['mounting_d'], 2 * radii[0] if len(radii) == 2 else None, NEAR, src)
        rows.num(f'{name}: d1', spec['counterbore_d'], 2 * radii[1] if len(radii) == 2 else None, NEAR, src)
        ends = levels(circles, center, bore_r)
        holes = levels(circles, center, hole_r)
        floors = [x for x in ends if any(abs(x - y) < NEAR for y in holes)]
        rows.num(f'{name}: t', depth, abs(floors[0] - open_face) if len(floors) == 1 else None, NEAR, src)
        rows.true(f'{name}: counterbore opens to {word}', len(ends) == 2 and abs(ends[0] - min(open_face, floor)) < NEAR
                  and abs(ends[1] - max(open_face, floor)) < NEAR, src)
        rows.true(f'{name}: d runs from the counterbore to the other face', len(holes) == 2
                  and abs(holes[0] - min(far_face, floor)) < NEAR and abs(holes[1] - max(far_face, floor)) < NEAR, src)
        if part.style == 'single':
            arcs = bulge(edges, floor, center, bore_r)
            rows.true(f'{name}: the rounded end of the recess is on the bore side', arcs and all(a < NEAR for a in arcs), src)
            for number, side in enumerate(sides(part, center, bore_r), 1):
                rows.true(f'{name}: straight side {number} of the recess', side_found(lines, floor, side), src,
                          {'square': 'on the chord through the hole center', 'round': 'open radially to the rim',
                           'compact': 'open radially to the rim' if part.holes == 2 else 'open to the rim and to the flat'}[part.shape])
    keys = ['eccentricity_max', 'ball_rows', 'perpendicularity_max', 'dynamic_n', 'static_n', 'static_moment_nm', part.shape + '_mass_g']
    for key in keys:
        if part.spec.get(key):
            rows.rows.append((GAP, key, part.spec[key], '-', '', src, 'DECLARED GAP: not geometry; never checked'))
    for name, value in (('material', part.kind['material']), ('surface', part.kind['surface'])):
        rows.rows.append((GAP, name, value, '-', '', src, 'DECLARED GAP: not geometry; never checked'))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out, measure=None):
    result = (measure or run_measure)(design, [{'command': 'inspect.measure', 'params': {}},
                                               {'command': 'model.faces', 'params': {'body': part.code}},
                                               {'command': 'model.edges', 'params': {'body': part.code}}], out, 'flanged-bushing')
    return evaluate(part, result[0], _reply(result[1], 'faces'), _reply(result[2], 'edges'))
