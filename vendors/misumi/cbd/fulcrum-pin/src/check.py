"""Spec check of an inserted fulcrum pin against the 2019 US pp.954-955 values, read from data/ (never from the design tables).

The axis is X and x = 0 is the seat, the face of the head that the shoulder stands on. Every length is the place of a flat face that the
printed extension lines touch, and every diameter comes from the area of such a face:
  -E head end face (chamfer C, slot and socket are here), -E + h slot floor, -E + h1 socket floor, 0 seat, L shoulder end face,
  L + g end of the PC relief, L + F thread tip. The thread runs from the tip to L + the run-out, or to L + g with PC.
Wrench flats are the two planes across Z, W1 apart, over the head. The hex head has two faces across Y and four at 60 degrees to them.
"""
from math import acos, pi, sqrt

from runtime.check import GAP, Rows, run_measure

TOL = .002
HALF = round(sqrt(3) / 2, 3)


def disk(d):
    return pi * d ** 2 / 4


def strip(r, w):
    """Area of a circle of radius r that lies within w/2 of one of its diameters."""
    a = min(w / 2, r)
    return 2 * (a * sqrt(r * r - a * a) + r * r * (pi / 2 - acos(a / r)))


def hexagon(af):
    return sqrt(3) / 2 * af ** 2


def radius(part, t):
    """Radius of the round head, t from its end face: the chamfer is 45 degrees."""
    return part.A / 2 - max(0.0, part.C - t)


def head_area(part, t):
    """The head's section t from its end face, the hex socket included."""
    if part.style == 'hex':
        return hexagon(part.G)
    r = radius(part, t)
    if part.style == 'flats':
        return strip(r, part.W1)
    area = pi * r * r
    if part.style == 'slot' and t < part.h:
        area -= strip(r, part.W)
    return area


def integral(function, stops, steps=4000):
    """Midpoint rule between each two neighboring stops."""
    total = 0.0
    for low, high in zip(stops, stops[1:]):
        step = (high - low) / steps
        total += step * sum(function(low + (i + .5) * step) for i in range(steps))
    return total


def head_stops(part, end):
    inner = [v for v in (part.C, part.h) if v is not None and 0 < v < end]
    return sorted({0.0, end, *inner})


def volume(part):
    head = hexagon(part.G) * part.E if part.style == 'hex' else integral(lambda t: head_area(part, t), head_stops(part, part.E))
    total = head + disk(part.D) * part.L
    total += disk(part.f) * part.g + disk(part.dia) * (part.F - part.g)
    if part.style == 'socket':
        total -= hexagon(part.B) * part.h1
    return total


def planes(part):
    """{(sign of the normal along X, x): total area} of every flat face across the axis."""
    out = {}

    def add(sign, x, area):
        if area > 1e-6:
            key = (sign, round(x, 4))
            out[key] = out.get(key, 0) + area

    end = head_area(part, 0.0)
    if part.style == 'socket':
        end -= hexagon(part.B)
        add(-1, -part.E + part.h1, hexagon(part.B))
    if part.style == 'slot':
        add(-1, -part.E + part.h, strip(radius(part, part.h), part.W))
    add(-1, -part.E, end)
    add(1, 0, head_area(part, part.E) - disk(part.D))
    if part.relief:
        add(1, part.L, disk(part.D) - disk(part.f))
        add(-1, part.L + part.g, disk(part.dia) - disk(part.f))
    else:
        add(1, part.L, disk(part.D) - disk(part.dia))
    add(1, part.L + part.F, disk(part.dia))
    return out


def side_faces(part):
    """{outward (y, z) normal: (distance from the axis along it, area)} of the flat faces along the axis."""
    if part.style == 'flats':
        def chord(t):
            r = radius(part, t)
            return 2 * sqrt(max(0.0, r * r - part.W1 ** 2 / 4))
        area = integral(chord, head_stops(part, part.E))
        return {(0.0, z): (part.W1 / 2, area) for z in (1.0, -1.0)}
    if part.style == 'hex':
        keys = [(1.0, 0.0), (-1.0, 0.0)] + [(y, z) for y in (.5, -.5) for z in (HALF, -HALF)]
        return {key: (part.G / 2, part.E * part.G / sqrt(3)) for key in keys}
    if part.style == 'slot':
        area = integral(lambda t: 2 * sqrt(max(0.0, radius(part, t) ** 2 - part.W ** 2 / 4)), head_stops(part, part.h))
        return {(0.0, z): (-part.W / 2, area) for z in (1.0, -1.0)}
    keys = [(1.0, 0.0), (-1.0, 0.0)] + [(y, z) for y in (.5, -.5) for z in (HALF, -HALF)]
    return {key: (-part.B / 2, part.h1 * part.B / sqrt(3)) for key in keys}


def flat_faces(faces):
    """The measured {(sign, x): area}, and {outward (y, z) normal: [distance from the axis, area]} of the faces along the axis."""
    across, along = {}, {}
    for f in faces:
        n, c = f.get('plane_normal'), f.get('centroid')
        # SolidCraft gives a normal for a piece of a cylinder or cone too; only a plane is a flat.
        if f.get('surface_type', 'plane') != 'plane' or not n or not c:
            continue
        if abs(n[0]) > .999999:
            sign = 1 if n[0] > 0 else -1
            at = next((x for s, x in across if s == sign and abs(x - c[0]) < .002), round(c[0], 4))
            across[sign, at] = across.get((sign, at), 0) + f['area']
        elif abs(n[0]) < 1e-6:
            key = (round(n[1], 3) + 0.0, round(n[2], 3) + 0.0)
            distance = n[1] * c[1] + n[2] * c[2]
            row = along.setdefault(key, [distance, 0])
            if abs(row[0] - distance) > .002:
                row[0] = float('nan')
            row[1] += f['area']
    return across, along


def thread_span(thread):
    return sorted(thread['axis_point'][0] + thread['axis'][0] * thread[k] for k in ('start', 'end'))


def extents(part):
    """(size along Y, size along Z) of the part; the head is the widest of it."""
    if part.style == 'hex':
        return part.G, 2 * part.G / sqrt(3)
    return part.A, part.W1 if part.style == 'flats' else part.A


def evaluate(part, measurement, faces, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get('bbox', {}).get(k) or [None] * 3 for k in ('min', 'max'))
    rows.num('head end face at -E', -part.E, low[0], TOL, src, 'x = 0 is the seat')
    rows.num('thread tip at L + F', part.L + part.F, high[0], TOL, src)
    for i, name, size in ((1, 'Y', extents(part)[0]), (2, 'Z', extents(part)[1])):
        rows.num(f'size along {name}', size, None if low[i] is None else high[i] - low[i], TOL, src)
        rows.num('axis ' + name, 0, None if low[i] is None else (low[i] + high[i]) / 2, TOL, 'recipe convention')

    across, along = flat_faces(faces)
    expected = planes(part)
    for (sign, x), area in sorted(expected.items(), key=lambda item: item[0][1]):
        got = next((a for (s, at), a in across.items() if s == sign and abs(at - x) < .002), None)
        rows.num(f'face at x = {x:g} looking {"+" if sign > 0 else "-"}X', area, got, max(.01, area * 2e-5), src, 'mm2')
    rows.eq('no other faces across the axis', len(expected), len(across), src)

    sides = side_faces(part)
    rows.eq('flat faces along the axis: their normals', sorted(sides), sorted(along), src)
    for key, (distance, area) in sorted(sides.items()):
        got = along.get(key, [None, None])
        rows.num(f'distance of flat {key}', distance, got[0], TOL, src, 'negative: the wall of a slot or socket')
        rows.num(f'area of flat {key}', area, got[1], max(.01, area * 2e-4), src, 'mm2')

    total = volume(part)
    rows.num('volume', total, body.get('volume_mm3'), max(.001, total * 2e-6), 'derived from the printed values', 'cosmetic threads')

    if part.thread:
        name = f'M{part.thread}'
        start = part.L + (part.g if part.relief else part.run_l)
        rows.eq('one thread', 1, len(threads), src)
        found = [t for t in threads if t.get('designation') == name and abs(abs(t['axis'][0]) - 1) < 1e-9]
        rows.eq('thread ' + name, 1, len(found), src)
        span = thread_span(found[0]) if found else (None, None)
        rows.num(name + ': starts after the ' + ('relief g' if part.relief else 'run-out'), start, span[0], .01, src)
        rows.num(name + ': ends at the tip', part.L + part.F, span[1], .01, src)
    else:
        rows.eq('no thread feature', 0, len(threads), src)
        rows.rows.append((GAP, 'M2.6 thread', f'{part.dia:g} x {part.pitch:g}', '-', '', src, 'no thread feature; plain stud'))
    rows.rows.append((GAP, 'D limits', f'{part.D_upper:+g} / {part.D_lower:+g}', '-', '', src, 'the model has the nominal diameter'))
    rows.rows.append((GAP, 'thread helix, tip chamfer, socket drill point, hex head chamfer', 'not printed', '-', '', src,
                      'drawn without a size, not modeled; never checked'))
    return rows


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}},
                {'command': 'model.threads', 'params': {}}]
    measured, found, threads = run_measure(design, commands, out, 'fulcrum-pin')
    faces = found['faces'] if isinstance(found, dict) else found[0]['faces']
    return evaluate(part, measured, faces, threads['threads'])
