"""Spec check of an inserted flanged cantilever shaft against the printed 2019 US values, read from data/ (never from the design tables).

The axis is X, x = 0 is the mount face of the flange. The flange, the boss and the shaft run to +X, the APC pilot to -X. Every length is the
place of a flat face that the printed extension lines touch, and every diameter comes from the area of such a face:
  mount face 0; flange T; counterbore floors T - h, open to the shaft side; shoulder Y;
  undercut from Y + F over g, end face M x 1.5 behind Y + F.
The mounting holes lie on the Z axis, the round flange has two more on the Y axis; the flats of the compact flange are across Y.
"""
from math import acos, dist, pi, sqrt

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import RULES

TOL = .002


def disk(d):
    return pi * d ** 2 / 4


def flange_area(part):
    if part.W is None:
        return disk(part.H)
    r, a = part.H / 2, part.W / 2
    return disk(part.H) - 2 * (r * r * acos(a / r) - a * sqrt(r * r - a * a))


def planes(part, seen):
    """{(sign of the normal along X, x): total area} of every flat face across the axis. `seen` holds what the page gives as a range or not
    at all and the part therefore tells."""
    out, n = {}, len(part.holes)

    def add(sign, x, area):
        if area > 1e-6:
            key = (sign, round(x, 4))
            out[key] = out.get(key, 0) + area

    if part.pilot:
        add(-1, part.start, disk(part.pilot - 2 * RULES['apc_chamfer']))
    add(-1, 0, flange_area(part) - n * disk(part.d2) - disk(part.pilot))
    add(1, part.T - part.h, n * (disk(part.d1) - disk(part.d2)))
    add(1, part.T, flange_area(part) - n * disk(part.d1) - disk(part.V))
    add(1, part.Y, disk(part.V) - disk(part.D))
    far = part.Y + part.F
    if part.relieved:
        g, f = seen['stud']
        add(1, far, disk(part.D) - disk(f))
        add(-1, far + g, disk(part.M) - disk(f))
    add(1, part.end, disk(part.M))
    return out


def volume(part, seen):
    n = len(part.holes)
    total = flange_area(part) * part.T - n * (disk(part.d2) * (part.T - part.h) + disk(part.d1) * part.h) + disk(part.V) * (part.Y - part.T)
    if part.pilot:
        c, d = RULES['apc_chamfer'], part.pilot
        total += disk(d) * (RULES['apc_length'] - c) + pi * c / 12 * (d * d + d * (d - 2 * c) + (d - 2 * c) ** 2)
    long = RULES['thread_factor'] * part.M
    g, f = seen['stud']
    return total + disk(part.D) * part.F + disk(f) * g + disk(part.M) * (long - g)


def flat_faces(faces):
    """The measured {(sign, x): area}, and {outward (y, z) normal: [distance from the axis, area]} of the faces along the axis."""
    across, along = {}, {}
    for f in faces:
        n, c = f.get('plane_normal'), f.get('centroid')
        # A piece of a cylinder can come with a normal too (what the flats leave of the flange); a flat is a plane.
        if f.get('surface_type', 'plane') != 'plane' or not n or not c:
            continue
        if abs(n[0]) > .999999:
            sign = 1 if n[0] > 0 else -1
            at = next((x for s, x in across if s == sign and abs(x - c[0]) < TOL), round(c[0], 4))
            across[sign, at] = across.get((sign, at), 0) + f['area']
        elif abs(n[0]) < 1e-6:
            key = (round(n[1], 3) + 0.0, round(n[2], 3) + 0.0)
            row = along.setdefault(key, [n[1] * c[1] + n[2] * c[2], 0])
            row[1] += f['area']
    return across, along


def area_at(across, sign, x):
    return next((a for (s, at), a in across.items() if s == sign and abs(at - x) < TOL), None)


def read_part(part, across, rows, src):
    """What the page leaves open, read from the part, and the plane it was read from."""
    if not part.relieved:
        return {'stud': (0.0, 0.0)}, None
    limits, far = part.thread, part.Y + part.F
    step = area_at(across, 1, far)
    f = sqrt(max(0.0, disk(part.D) - step) * 4 / pi) if step is not None else 0.0
    g = min((x - far for s, x in across if s < 0 and far + TOL < x <= far + float(limits['g_max']) + TOL), default=0.0)
    for letter, got in (('g', g), ('f', f)):
        low, high = float(limits[letter + '_min']), float(limits[letter + '_max'])
        rows.true(f'undercut {letter} within the printed {low:g} to {high:g}', low - TOL <= got <= high + TOL, src, f'read {got:.3f}')
    return {'stud': (g, f)}, (1, round(far, 4))


def thread_span(thread):
    return sorted(thread['axis_point'][0] + thread['axis'][0] * thread[k] for k in ('start', 'end'))


def wanted_threads(part, seen):
    """(name, designation, (y, z), low x, high x) of every printed thread."""
    out = [(f'mounting hole at Y {y:g}, Z {z:g}: thread M{part.m1}', f'M{part.m1}', (y, z), 0, part.T - part.h) for y, z in part.holes]
    name = part.thread['designation']
    out.append((f'end thread {name}', name, (0, 0), part.Y + part.F + seen['stud'][0], part.end))
    return out


def check_mounting(part, faces, rows, src):
    """The bores and counterbores of the mounting holes: diameters and places."""
    found = [(2 * c['radius'], c['origin'][1:]) for c in hole_cylinders(faces) if abs(c['axis'][0]) > .999999 and dist(c['origin'][1:], (0, 0)) > TOL]
    rows.eq('mounting holes: bores and counterbores, and no other cylinder beside the axis', 2 * len(part.holes), len(found), src)
    for place in part.holes:
        sizes = sorted(d for d, at in found if dist(at, place) < TOL)
        for name, want, got in zip(('bore d2', 'counterbore d1'), (part.d2, part.d1), sizes + [None] * 2):
            rows.num(f'mounting hole at Y {place[0]:g}, Z {place[1]:g}: {name}', want, got, TOL, src)


def evaluate(part, measurement, faces, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get('bbox', {}).get(k) or [None] * 3 for k in ('min', 'max'))
    rows.num('mount side end (0, or -5 with the APC pilot)', part.start, low[0], TOL, src, 'x = 0 is the mount face of the flange')
    rows.num('end face', part.end, high[0], TOL, src, 'Y + F + M x 1.5')
    rows.num('H/2 to -Z', -part.H / 2, low[2], TOL, src)
    rows.num('H/2 to +Z', part.H / 2, high[2], TOL, src)
    wide = part.H if part.W is None else part.W
    rows.num('flange to -Y', -wide / 2, low[1], TOL, src, 'H/2, or W/2 of the compact flange')
    rows.num('flange to +Y', wide / 2, high[1], TOL, src, 'H/2, or W/2 of the compact flange')

    across, along = flat_faces(faces)
    seen, used = read_part(part, across, rows, src)
    expected = planes(part, seen)
    for (sign, x), area in sorted(expected.items(), key=lambda item: item[0][1]):
        if (sign, x) != used:
            rows.num(f'face at x = {x:g} looking {"+" if sign > 0 else "-"}X', area, area_at(across, sign, x), max(.01, area * 1e-5), src, 'mm2')
    rows.eq('no other faces across the axis', len(expected), len(across), src)
    want = [] if part.W is None else [(-1.0, 0.0), (1.0, 0.0)]
    rows.eq('flats of the flange: across Y on the compact type, none on the round one', want, sorted(along), src)
    for key in want:
        got = along.get(key, [None, None])
        rows.num(f'W/2 flat {key}', part.W / 2, got[0], TOL, src)
        rows.num(f'flat {key} T x chord', part.T * sqrt(part.H ** 2 - part.W ** 2), got[1], .01, src, 'mm2')
    check_mounting(part, faces, rows, src)
    total = volume(part, seen)
    rows.num('volume', total, body.get('volume_mm3'), total * 1e-6, 'derived from the printed values', 'with the undercut as read')

    wanted = wanted_threads(part, seen)
    rows.eq('threads, and no other', len(wanted), len(threads), src)
    for name, designation, place, low_x, high_x in wanted:
        found = [t for t in threads if t.get('designation') == designation and abs(abs(t['axis'][0]) - 1) < 1e-9
                 and dist(t['axis_point'][1:], place) < TOL and abs(thread_span(t)[0] - low_x) < .01]
        rows.eq(name, 1, len(found), src)
        rows.num(name + ': length', high_x - low_x, thread_span(found[0])[1] - thread_span(found[0])[0] if found else None, .01, src)
    rows.rows.append((GAP, 'D g6 limits', f'{part.D_upper:+g} / {part.D_lower:+g}', '-', '', src, 'the model has the nominal diameter'))
    rows.rows.append((GAP, 'thread helix, chamfers, R0.2, R1max, relief groove, center holes', 'not printed or not drawn', '-', '', src, 'not modeled'))
    return rows


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}},
                {'command': 'model.threads', 'params': {}}]
    measured, found, threads = run_measure(design, commands, out, 'cantilever-shaft')
    faces = found['faces'] if isinstance(found, dict) else found[0]['faces']
    return evaluate(part, measured, faces, threads['threads'])
