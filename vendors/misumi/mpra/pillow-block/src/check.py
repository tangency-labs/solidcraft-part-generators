"""Spec check of an inserted oil-free bushing pillow block against MISUMI 2019 US pp.456-457, read from data/ on its own (never the
design's tables).

The bore axis is the X axis. Flanged housings: the mounting face of the flange at x = 0, the boss toward +x, the free face with the
counterbores at x = -T; compact flats at y = +-(D+6)/2, square flats on Y and Z. Blocks: centered on x = 0, the top face with the tapped
holes at z = +h; tall blocks have the datum side face at y = -W/2 and the counterbores in the face at y = +W/2; wide blocks have them
from below. Every letter is measured on the feature its extension lines end at, on each side by itself.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .catalogue import NOTES, TAP

TOL = 2e-3
SIDES = (('-Y', -1), ('+Y', 1))
ENDS = (('-X', -1), ('+X', 1))
X, Y, Z = 0, 1, 2


def near(a, b, tol=TOL):
    return a is not None and b is not None and abs(a - b) <= tol


def points(edge):
    found = [edge.get(k) for k in ('start', 'mid', 'end')]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def straight(edge):
    """The two ends of a straight edge, or ()."""
    found = points(edge)
    if not found or math.dist(found[0], found[2]) < TOL:
        return ()
    middle = [(a + b) / 2 for a, b in zip(found[0], found[2])]
    return (found[0], found[2]) if math.dist(middle, found[1]) <= TOL else ()


def on_bore(found, radius):
    return all(near(math.hypot(p[Y], p[Z]), radius) for p in found)


def rims(edges, axis, center, radius, bore=None):
    """Where along `axis` (0, 1, 2) a circular edge of this radius lies about the line through `center` (the other two coordinates in order).
    A closed edge is known by two opposite points only: their middle must be the center too, and the curve in which a hole enters the shaft
    bore can still look like a circle, so edges on that bore are left out."""
    a, b = (i for i in (X, Y, Z) if i != axis)
    out = set()
    for edge in edges:
        found = points(edge)
        if not found or max(math.dist(found[0], p) for p in found) <= TOL or bore and on_bore(found, bore):
            continue
        if math.dist(found[0], found[2]) <= TOL and not all(near((found[0][i] + found[1][i]) / 2, c) for i, c in zip((a, b), center)):
            continue
        if all(near(math.hypot(p[a] - center[0], p[b] - center[1]), radius) and near(p[axis], found[0][axis]) for p in found):
            out.add(round(found[0][axis], 3) + 0.0)
    return sorted(out)


def same(found, wanted):
    return len(found) == len(wanted) and all(near(a, b) for a, b in zip(found, sorted(wanted)))


def bores(faces, axis):
    """The cylinders along one axis, one for each line and radius."""
    return [c for c in hole_cylinders(faces) if abs(c['axis'][axis]) > .999999]


def coaxial(faces):
    return sorted({round(c['radius'], 4) for c in bores(faces, X) if math.hypot(c['origin'][Y], c['origin'][Z]) < TOL})


def swept(radius, depth, steps=200):
    """The volume of a round hole whose depth at the offset u from its middle line is depth(u)."""
    total = 0.0
    for i in range(steps):
        angle = math.pi * ((i + .5) / steps - .5)
        total += 2 * (radius * math.cos(angle)) ** 2 * depth(radius * math.sin(angle)) * math.pi / steps
    return total


# ---- nominal volumes ----

def segment_area(radius, distance):
    """The part of a circle beyond a chord at `distance` from its middle."""
    return radius**2 * math.acos(distance / radius) - distance * math.sqrt(radius**2 - distance**2)


def relief(v):
    return v['D'] + (v['relief_upper'] + v['relief_lower']) / 2


def flanged_volume(part):
    v, circle = part.v, lambda d: math.pi * d * d / 4
    flange = circle(v['H'])
    if part.family == 'square':
        flange -= 4 * segment_area(v['H'] / 2, v['K'] / 2)
    if part.family == 'compact':
        flange -= 2 * segment_area(v['H'] / 2, (v['D'] + NOTES['flat_over_D']) / 2)
    boss = circle(v['D']) * v['L1'] + circle(relief(v)) * (v['L'] - v['T'] - v['L1'])
    hole = circle(v['d1']) * (v['T'] - v['t']) + circle(v['d2']) * v['t']
    return flange * v['T'] + boss - circle(part.bore) * v['L'] - len(centers(part)) * hole


def letters(part):
    """The tall blocks' letters under one name: the table of p.457 writes T, d and D where p.456 writes ell and d1 and has no D."""
    v = part.v
    if part.family == 'tall':
        return {'depth': ('ell', v['ell']), 'cbore': ('d1', v['d1']), 'bore': ('d', part.bore)}
    return {'depth': ('T', v['T']), 'cbore': ('d', v['d']), 'bore': ('D', v['D'])}


def tall_volume(part):
    v, name = part.v, letters(part)
    radius = name['bore'][1] / 2
    top, side = TAP[part.row['M1']], TAP[part.row['M2']]
    out = (v['W'] * v['H'] - math.pi * radius**2) * v['L']
    out -= 2 * swept(top / 2, lambda u: v['h'] - math.sqrt(radius**2 - u**2))
    return out - 2 * math.pi / 4 * (side**2 * (v['W'] - v['t']) + name['cbore'][1]**2 * v['t'])


def wide_volume(part):
    v, low = part.v, part.v['H'] - part.v['h']
    area = v['W'] * v['H'] - v['C']**2 - v['A'] * NOTES['recess_d'] - math.pi * v['D']**2 / 4
    # below the counterbore floor the bottom face ends at W/2 - C and the chamfer rises from there at 45 degrees
    below = lambda u: low - v['h1'] - max(0, v['W1'] / 2 + u - (v['W'] / 2 - v['C']))
    hole = math.pi / 4 * (TAP[part.row['M']]**2 * v['t'] + v['d']**2 * (v['h'] + v['h1'] - v['t'])) + swept(v['d1'] / 2, below)
    return area * v['L'] - 4 * hole


# ---- shared rows ----

class Shape:
    """The measured model by body: bounding boxes, faces, the edges of the housing and the threads."""

    def __init__(self, measurement, faces, edges, threads):
        self.bodies = {b.get('name'): b for b in measurement.get('bodies', [])}
        self.faces, self.edges, self.threads = faces, edges, threads

    def end(self, name, which, axis):
        return (self.bodies.get(name, {}).get('bbox') or {}).get(which, [None] * 3)[axis]


def body_names(part):
    if part.family in ('round', 'square', 'compact', 'tall'):
        return ('Main',)
    return ('Housing', 'Bushing1', 'Bushing2') if part.style == 'double' else ('Housing', 'Bushing1')


def closed(rows, part, shape):
    rows.eq('closed bodies', ', '.join(sorted(body_names(part))),
            ', '.join(sorted(str(n) for n, b in shape.bodies.items() if b.get('closed'))), part.source)


def volume_row(rows, part, shape, want):
    rows.num('volume of the nominal shape', want, shape.bodies.get(body_names(part)[0], {}).get('volume_mm3'), want * 1e-4, part.source,
             'derived from the values above; mm3')


def gaps(rows, part):
    left = [('retaining rings, their grooves, graphite plugs', 'no size', 'left out'),
            ('small edge chamfers and rounds', 'no size', 'left out')]
    if part.family in ('round', 'square', 'compact', 'tall'):
        left += [('S length of the bushing', part.row['S'], 'stated, not drawn: no outside diameter is printed for the bushing'),
                 ('openings of the bore ends beyond the bushing', 'no size', 'left out')]
    if part.family == 'tall_compact':
        left += [('step between the housing bore D and the bushing seat', 'no size', 'the bushing is drawn at D')]
    if part.family in ('round', 'square', 'compact'):
        left += [('groove at the flange root', 'no size', 'left out'),
                 ('relief diameter within its limits', f"{relief(part.v):g}", 'the middle of the printed limits, chosen')]
    else:
        left += [('tap drills and thread helix', 'ISO coarse', 'cosmetic thread on a tap drill that is not printed')]
    if part.seal == 'yes':
        left += [('seals', f"{NOTES['seal_t']:g} thick", 'left out: no diameter is printed')]
    for name, spec, why in left:
        rows.rows.append((GAP, name, spec, '-', '', part.source, why + '; never checked'))


def bushing_rows(rows, part, shape):
    v, src = part.v, part.source
    count = 2 if part.style == 'double' else 1
    long = v['S'] / count
    for i in range(count):
        name = f'Bushing{i + 1}'
        radii = coaxial(shape.faces.get(name, []))
        rows.num(f'dr shaft bore of {name}', part.bore, 2 * radii[0] if len(radii) == 2 else None, TOL, src)
        outside = 2 * radii[1] if len(radii) == 2 else None
        if part.family == 'tall_compact':      # p.457 draws this bushing inside D and prints no size for it: never a pass
            rows.gap(f'outside of {name}', v['D'], outside, src, 'no size is printed; drawn at D, appearance; never checked')
            rows.true(f'{name} fits in the housing bore D', outside is not None and outside <= v['D'] + TOL, src)
        else:
            rows.num(f'D outside of {name}', v['D'], outside, TOL, src)
        rows.num(f'S -X end of {name}', -v['S'] / 2 + i * long, shape.end(name, 'min', X), TOL, src, 'S is centered on L')
        rows.num(f'S +X end of {name}', -v['S'] / 2 + (i + 1) * long, shape.end(name, 'max', X), TOL, src)


def thread_rows(rows, shape, name, axis, center, designation, first, deep, letter, src):
    """One thread on the line along `axis` through `center`: size, the face it starts at and its length, `deep` with its direction."""
    a, b = (i for i in (X, Y, Z) if i != axis)
    mine = [t for t in shape.threads if near(t['axis_point'][a], center[0], .01) and near(t['axis_point'][b], center[1], .01)
            and abs(t['axis'][axis]) > .999999]
    rows.eq(f'{name}: {letter} thread', designation, ', '.join(t.get('designation', '') for t in mine), src)
    reach = sorted(t['axis_point'][axis] + t['axis'][axis] * t[k] for t in mine[:1] for k in ('start', 'end'))
    outer, inner = (reach[::-1] if deep < 0 else reach) if reach else (None, None)
    rows.num(f'{name}: thread starts at its face', first, outer, .01, src)
    rows.num(f'{name}: thread ends', first + deep, inner, .01, src)


# ---- flanged housings ----

def centers(part):
    """The mounting holes as (name, y, z)."""
    v, half = part.v, part.v['PCD'] / 2
    if part.family == 'round':
        return [('+Y', half, 0), ('-Y', -half, 0), ('+Z', 0, half), ('-Z', 0, -half)]
    if part.family == 'square':
        y = z = half / math.sqrt(2)
    elif 'F' not in v:
        return [('+Z', 0, v['A'] / 2), ('-Z', 0, -v['A'] / 2)]
    else:
        y, z = v['F'] / 2, v['A'] / 2
    return [(f'{a}Y {b}Z', i * y, j * z) for a, i in (('+', 1), ('-', -1)) for b, j in (('+', 1), ('-', -1))]


def flat_rows(rows, part, shape, letter, distance, sides):
    """Each flat of the flange by itself: a straight edge in both flange faces, ending on the circle H."""
    v, src = part.v, part.source
    half = math.sqrt((v['H'] / 2)**2 - distance**2)
    for label, axis, sign in sides:
        other = Y + Z - axis
        for face, x in (('free face', -v['T']), ('mounting face', 0)):
            lines = [e for e in map(straight, shape.edges) if e and all(near(p[X], x) for p in e) and sign * e[0][axis] > TOL
                     and near(e[0][axis], e[1][axis])]
            rows.num(f'{letter} flat {label}, {face}', distance, sign * lines[0][0][axis] if len(lines) == 1 else None, TOL, src)
            rows.num(f'H circle at the ends of flat {label}, {face}', half,
                     max(abs(p[other]) for p in lines[0]) if len(lines) == 1 else None, TOL, src)


def flanged(rows, part, shape):
    v, src, edges = part.v, part.source, shape.edges
    faces = shape.faces.get('Main', [])
    limits = (v['D'] + v['relief_lower'], v['D'] + v['relief_upper'])
    rows.num('T free face of the flange, away from the boss', -v['T'], shape.end('Main', 'min', X), TOL, src)
    rows.num('L free end of the boss, from the free face of the flange', v['L'] - v['T'], shape.end('Main', 'max', X), TOL, src)
    rows.true('H outer circle of the flange in both faces', same(rims(edges, X, (0, 0), v['H'] / 2), (-v['T'], 0)), src)
    found = coaxial(faces)
    rows.num('d shaft bore', part.bore, 2 * found[0] if found else None, TOL, src)
    rows.true('d shaft bore open at both ends', same(rims(edges, X, (0, 0), part.bore / 2), (-v['T'], v['L'] - v['T'])), src)
    rows.true('D boss from the mounting face to L1', same(rims(edges, X, (0, 0), v['D'] / 2), (0, v['L1'])), src)
    low = [r for r in found if limits[0] - TOL <= 2 * r <= limits[1] + TOL]
    rows.num('housing relief diameter within its printed limits', sum(limits) / 2, 2 * low[0] if len(low) == 1 else None,
             (limits[1] - limits[0]) / 2, src)
    rows.true('housing relief from L1 to the free end', len(low) == 1 and same(rims(edges, X, (0, 0), low[0]), (v['L1'], v['L'] - v['T'])), src)
    if part.family == 'square':
        flat_rows(rows, part, shape, 'K', v['K'] / 2, [('+Y', Y, 1), ('-Y', Y, -1), ('+Z', Z, 1), ('-Z', Z, -1)])
    if part.family == 'compact':
        flat_rows(rows, part, shape, 'D+6', (v['D'] + NOTES['flat_over_D']) / 2, [('+Y', Y, 1), ('-Y', Y, -1)])
        for label, end, sign in (('+Z', 'max', 1), ('-Z', 'min', -1)):
            rows.num(f'H height of the flange, {label}', sign * v['H'] / 2, shape.end('Main', end, Z), TOL, src)
    holes = centers(part)
    away = [c for c in bores(faces, X) if math.hypot(c['origin'][Y], c['origin'][Z]) > TOL]
    for letter, count in (('d1', len(holes)), ('d2', len(holes))):
        rows.eq(f'{letter}: number', count, sum(near(2 * c['radius'], v[letter]) for c in away), src)
    rows.eq('no other hole in the flange', 2 * len(holes), len(away), src)
    for name, y, z in holes:
        rows.true(f'hole {name}: d1 from the counterbore floor to the mounting face',
                  same(rims(edges, X, (y, z), v['d1'] / 2), (v['t'] - v['T'], 0)), src, 'place: P.C.D., or A and F')
        rows.true(f'hole {name}: d2 counterbore t deep from the free face',
                  same(rims(edges, X, (y, z), v['d2'] / 2), (-v['T'], v['t'] - v['T'])), src)
    volume_row(rows, part, shape, flanged_volume(part))


# ---- blocks ----

def block_box(rows, part, shape, body):
    v, src = part.v, part.source
    for name, sign in ENDS:
        rows.num(f'L {name} end face', sign * v['L'] / 2, shape.end(body, 'min' if sign < 0 else 'max', X), TOL, src)
    rows.num('h top face above the bore axis', v['h'], shape.end(body, 'max', Z), TOL, src)
    rows.num('H bottom face below the bore axis', v['h'] - v['H'], shape.end(body, 'min', Z), TOL, src)
    for name, sign in SIDES:
        rows.num(f'W/2 side face {name}', sign * v['W'] / 2, shape.end(body, 'min' if sign < 0 else 'max', Y), TOL, src)


def bore_rows(rows, part, shape, body, letter, diameter):
    found = coaxial(shape.faces.get(body, []))
    rows.num(f'{letter} bore along the block, on the axis', diameter, 2 * found[0] if len(found) == 1 else None, TOL, part.source)
    rows.true(f'{letter} bore open at both end faces',
              same(rims(shape.edges, X, (0, 0), diameter / 2), (-part.v['L'] / 2, part.v['L'] / 2)), part.source)


def enters(edges, x, radius, bore):
    """An edge of the hole down from the top at (x, 0) that lies on the bore along X."""
    return any(found and on_bore(found, bore) and all(near(math.hypot(p[X] - x, p[Y]), radius) for p in found) for found in map(points, edges))


def tall(rows, part, shape):
    v, src, edges, name = part.v, part.source, shape.edges, letters(part)
    body = body_names(part)[0]
    faces = shape.faces.get(body, [])
    (depth_l, depth), (cbore_l, cbore), (bore_l, bore) = name['depth'], name['cbore'], name['bore']
    m1, m2 = part.row['M1'], part.row['M2']
    block_box(rows, part, shape, body)
    bore_rows(rows, part, shape, body, bore_l, bore)
    down, across = bores(faces, Z), bores(faces, Y)
    rows.eq('M1: number of holes from the top', 2, len(down), src)
    rows.eq(f'M2: number of cross holes and counterbores {cbore_l}', 4, len(across), src)
    for end, sign in ENDS:
        x = sign * v['L1'] / 2
        where = f'M1 hole {end} at L1/2'
        rows.true(f'{where}: tap drill open at the top face', same(rims(edges, Z, (x, 0), TAP[m1] / 2, bore / 2), (v['h'],)), src)
        rows.true(f'{where}: goes through to the bore', enters(edges, x, TAP[m1] / 2, bore / 2), src)
        thread_rows(rows, shape, where, Z, (x, 0), m1, v['h'], bore / 2 - v['h'], 'M1', src)
        x, z = sign * v['L2'] / 2, v['h'] - depth
        where = f'M2 hole {end} at L2/2, {depth_l} below the top face'
        rows.true(f'{where}: tap drill from the datum side -Y to the counterbore floor',
                  same(rims(edges, Y, (x, z), TAP[m2] / 2), (-v['W'] / 2, v['W'] / 2 - v['t'])), src)
        rows.true(f'{where}: counterbore {cbore_l} t deep from the side +Y',
                  same(rims(edges, Y, (x, z), cbore / 2), (v['W'] / 2 - v['t'], v['W'] / 2)), src)
        thread_rows(rows, shape, where, Y, (x, z), m2, -v['W'] / 2, v['W'] - v['t'], 'M2', src)
    rows.eq('threads in the part', 4, len(shape.threads), src)
    if part.family == 'tall_compact':
        bushing_rows(rows, part, shape)
    volume_row(rows, part, shape, tall_volume(part))


def corners(edges, x):
    """The (y, z) ends of the straight edges in the end face at x."""
    return [(p[Y], p[Z]) for e in map(straight, edges) if e and all(near(p[X], x) for p in e) for p in e]


def section_rows(rows, part, edges):
    v, src, deep = part.v, part.source, NOTES['recess_d']
    low = v['h'] - v['H']
    for end, at in ENDS:
        found = corners(edges, at * v['L'] / 2)
        for side, sign in SIDES:
            mine = {(round(sign * y, 4) + 0.0, round(z, 4) + 0.0) for y, z in found if sign * y > TOL}
            where = f'{side} side, {end} end'
            top = sorted(y for y, z in mine if near(z, v['h']))
            outer = sorted(z for y, z in mine if near(y, v['W'] / 2))
            bottom = [y for y, z in mine if near(z, low)]
            floor = [z for y, z in mine if near(y, v['A'] / 2) and z < v['h'] - TOL]
            rows.num(f'A/2 side of the recess, {where}', v['A'] / 2, top[0] if len(top) == 2 else None, TOL, src)
            rows.num(f'(1) recess below the top face, {where}', deep, v['h'] - floor[0] if len(floor) == 1 else None, TOL, src)
            rows.num(f'C chamfer up the side, {where}', v['C'], outer[0] - low if len(outer) == 2 else None, TOL, src)
            rows.num(f'C chamfer along the bottom, {where}', v['C'], v['W'] / 2 - bottom[0] if len(bottom) == 1 else None, TOL, src)


def wide(rows, part, shape):
    v, src, edges = part.v, part.source, shape.edges
    faces, tap = shape.faces.get('Housing', []), TAP[part.row['M']]
    block_box(rows, part, shape, 'Housing')
    bore_rows(rows, part, shape, 'Housing', 'D', v['D'])
    section_rows(rows, part, edges)
    down = bores(faces, Z)
    for letter, diameter in (('d', v['d']), ('d1', v['d1']), (f"{part.row['M']} tap drill", tap)):
        rows.eq(f'{letter}: number', 4, sum(near(2 * c['radius'], diameter) for c in down), src)
    for end, i in ENDS:
        for side, j in SIDES:
            x, y = i * v['L1'] / 2, j * v['W1'] / 2
            where = f'hole {end} {side} at L1/2, W1/2'
            rows.true(f'{where}: tap drill from the top face to t', same(rims(edges, Z, (x, y), tap / 2), (v['h'] - v['t'], v['h'])), src)
            rows.true(f'{where}: d from t down to the counterbore', same(rims(edges, Z, (x, y), v['d'] / 2), (-v['h1'], v['h'] - v['t'])), src)
            found = rims(edges, Z, (x, y), v['d1'] / 2)
            rows.num(f'{where}: h1 counterbore floor below the bore axis', v['h1'], -found[-1] if found else None, TOL, src,
                     'it opens downward, through the bottom and the chamfer C')
            thread_rows(rows, shape, where, Z, (x, y), part.row['M'], v['h'], -v['t'], 'M', src)
    for side, sign in SIDES:
        rows_at = [sign * c['origin'][Y] for c in down if near(2 * c['radius'], v['d']) and sign * c['origin'][Y] > 0]
        face = shape.end('Housing', 'min' if sign < 0 else 'max', Y)
        rows.num(f'W2 side face {side} to its hole row', v['W2'], sign * face - max(rows_at) if rows_at and face is not None else None, TOL, src)
    rows.eq('threads in the part', 4, len(shape.threads), src)
    bushing_rows(rows, part, shape)
    volume_row(rows, part, shape, wide_volume(part))


def evaluate(part, measurement, faces, edges, threads):
    """faces: {body: model.faces}; edges: model.edges of the housing (Main or Housing); threads: model.threads."""
    rows, shape = Rows(), Shape(measurement, faces, edges, threads)
    closed(rows, part, shape)
    {'tall': tall, 'tall_compact': tall, 'wide_compact': wide}.get(part.family, flanged)(rows, part, shape)
    gaps(rows, part)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = body_names(part)
    commands = [{'command': 'inspect.measure', 'params': {}}] + [{'command': 'model.faces', 'params': {'body': n}} for n in names] \
        + [{'command': 'model.edges', 'params': {'body': names[0]}}, {'command': 'model.threads', 'params': {}}]
    result = run_measure(design, commands, out, 'pillow-block')
    measurement = result[0][0] if isinstance(result[0], list) else result[0]
    faces = {n: _reply(r, 'faces') for n, r in zip(names, result[1:])}
    return evaluate(part, measurement, faces, _reply(result[-2], 'edges'), _reply(result[-1], 'threads'))
