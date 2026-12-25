"""Spec check of an inserted cantilever shaft against the printed 2019 US values, read from data/ (never from the design tables).

The axis is X, x = 0 is the collar face on the mount side. The tapped hole opens in that face, the APC pilot stands on it to -X, the collar and the shaft to +X. Every
length is the place of a flat face that the printed extension lines touch, and every diameter comes from the area of such a face:
  mount face 0, or -5 with the APC pilot; collar 0 and Y;
  groove walls Y + F and Y + F + m, end Y + F + n; the flats end at x = 15 when Y is 17 or more.
Wrench flats are the planes across Z (and across Y with WSC); a hex collar has two faces across Z and four at 60 degrees to them.
"""
from math import acos, pi, sqrt

from runtime.check import GAP, Rows, run_measure

from .catalogue import RULES

TOL = .002


def disk(d):
    return pi * d ** 2 / 4


def segment(d, w):
    """Area one flat at w/2 from the axis removes from a circle of diameter d."""
    r, a = d / 2, w / 2
    return 0 if a >= r else r * r * acos(a / r) - a * sqrt(r * r - a * a)


def chord(d, w):
    r, a = d / 2, w / 2
    return 0 if a >= r else 2 * sqrt(r * r - a * a)


def collar_section(part, d):
    """Area of a round collar of diameter d where the flats run."""
    return disk(d) - (4 if part.four else 2) * segment(d, part.W)


def drilled(part):
    """Length of the hole in the mount face."""
    return part.end if part.through else RULES['thread_factor'] * part.M + part.a


def planes(part, seen):
    """{(sign of the normal along X, x): total area} of every flat face across the axis. `seen` holds what the page gives as a range or not
    at all and the part therefore tells: the undercuts and the bores of the tapped holes."""
    out = {}

    def add(sign, x, area):
        if area > 1e-6:
            key = (sign, round(x, 4))
            out[key] = out.get(key, 0) + area

    hexagon = sqrt(3) / 2 * part.B ** 2 if part.shape == 'hex' else 0
    face = hexagon if part.shape == 'hex' else collar_section(part, part.H)
    bore = seen['bore']
    if part.apc:
        add(-1, part.start, disk(part.D - 2 * RULES['apc_chamfer']) - bore)
        add(-1, 0, face - disk(part.D))
    else:
        add(-1, 0, face - bore)
    if not part.through:
        add(-1, part.start + drilled(part), bore)
    if part.shape == 'hex':
        add(1, part.Y, hexagon - disk(part.D))
    else:
        boss = part.H if part.shape == 'standard' else part.V
        add(1, part.Y, (collar_section(part, boss) if part.flats >= part.Y else disk(boss)) - disk(part.D))
        if part.shape == 'stepped':
            c = RULES['step_collar']
            add(1, c, collar_section(part, part.H) - (collar_section(part, part.V) if part.flats > c else disk(part.V)))
        if part.flats < part.Y:
            add(-1, part.flats, (4 if part.four else 2) * segment(boss, part.W))
    add(1, part.Y + part.F, disk(part.D) - disk(part.d))
    add(-1, part.Y + part.F + part.m, disk(part.D) - disk(part.d))
    add(1, part.end, disk(part.D) - (bore if part.through else 0))
    return out


def volume(part, seen):
    total = -seen['bore'] * drilled(part)
    if part.apc:
        c, d = RULES['apc_chamfer'], part.D
        total += disk(d) * (RULES['apc_length'] - c) + pi * c / 12 * (d * d + d * (d - 2 * c) + (d - 2 * c) ** 2)
    total += disk(part.D) * (part.F + part.n - part.m) + disk(part.d) * part.m
    if part.shape == 'hex':
        return total + sqrt(3) / 2 * part.B ** 2 * part.Y
    sides = 4 if part.four else 2
    if part.shape == 'standard':
        return total + disk(part.H) * part.Y - sides * segment(part.H, part.W) * part.flats
    c = RULES['step_collar']
    total += disk(part.H) * c + disk(part.V) * (part.Y - c)
    return total - sides * (segment(part.H, part.W) * c + segment(part.V, part.W) * (part.flats - c))


def flat_faces(faces):
    """The measured {(sign, x): area}, and {outward (y, z) normal: [distance from the axis, area]} of the faces along the axis."""
    across, along = {}, {}
    for f in faces:
        n, c = f.get('plane_normal'), f.get('centroid')
        # SolidCraft gives a normal for a piece of a cylinder too (what a flat leaves of the collar); a flat is a plane.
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


def area_at(across, sign, x):
    return next((a for (s, at), a in across.items() if s == sign and abs(at - x) < .002), None)


def read_part(part, across, rows, src):
    """What the page leaves open, read from the part, and the planes it was read from: {(sign, x): row name}."""
    seen, used = {}, {}
    seen['bore'] = 0.0
    # The page prints no tap drill. A hole's flat bottom has the area of its bore; where another printed face lies in the same plane,
    # that face's area is taken off first.
    solid = planes(part, seen)
    key = (1, round(part.end, 4)) if part.through else (-1, round(part.start + drilled(part), 4))
    if part.through:
        seen['bore'] = max(0.0, disk(part.D) - (area_at(across, *key) or 0.0))
        used[key] = 'the drilled hole goes through and opens in the end face (M x 1.5 + a reaches Y + F)'
    else:
        seen['bore'] = max(0.0, (area_at(across, *key) or 0.0) - solid.get(key, 0.0))
        used[key] = f"the drilled hole ends M x 1.5 + a = {drilled(part):g} deep"
    return seen, used


def thread_span(thread):
    return sorted(thread['axis_point'][0] + thread['axis'][0] * thread[k] for k in ('start', 'end'))


def wanted_threads(part, seen):
    """(name, designation, low x, high x) of every printed thread."""
    out = []
    out.append((f'tapped hole M{part.M} in the mount face', f'M{part.M}', part.start, part.start + part.tap_len))
    return out


def evaluate(part, measurement, faces, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get('bbox', {}).get(k) or [None] * 3 for k in ('min', 'max'))
    tip = part.start
    rows.num('mount end (0, or -5 with the APC pilot)', tip, low[0], TOL, src, 'x = 0 is the collar face on the mount side')
    rows.num('end face (Y + F + n)', part.end, high[0], TOL, src)
    for i in (1, 2):
        rows.num('axis ' + 'XYZ'[i], 0, None if low[i] is None else (low[i] + high[i]) / 2, TOL, 'recipe convention')

    across, along = flat_faces(faces)
    seen, used = read_part(part, across, rows, src)
    expected = planes(part, seen)
    size = {'bore': part.M}
    for name, m in size.items():
        rows.true(f'{name}: a bore smaller than M{m}', 0 < seen[name] < disk(m), src, 'the page prints no tap drill')
    for (sign, x), area in sorted(expected.items(), key=lambda item: item[0][1]):
        got = area_at(across, sign, x)
        if (sign, x) in used:
            if used[sign, x]:                                     # that face gave the bore; its place is the printed depth
                rows.true(used[sign, x], got is not None, src)
            continue
        rows.num(f'face at x = {x:g} looking {"+" if sign > 0 else "-"}X', area, got, max(.01, area * 1e-5), src, 'mm2')
    rows.eq('no other faces across the axis', len(expected), len(across), src)

    if part.shape == 'hex':
        half = round(sqrt(3) / 2, 3)
        want = [(0.0, 1.0), (0.0, -1.0), (half, .5), (half, -.5), (-half, .5), (-half, -.5)]
        rows.eq('hex: two faces across Z, four at 60 degrees', sorted(want), sorted(along), src)
        for key in want:
            got = along.get(key, [None, None])
            rows.num(f'B/2 face {key}', part.B / 2, got[0], TOL, src)
            rows.num(f'Y x side of face {key}', part.Y * part.B / sqrt(3), got[1], .01, src, 'mm2')
        rows.rows.append((GAP, '(C) across corners', f'{part.C:g}', '-' if low[1] is None else f'{high[1] - low[1]:.3f}', '', src,
                          'printed in parentheses as a reference; the collar is a regular hexagon of the printed B'))
    else:
        want = [(0.0, 1.0), (0.0, -1.0)] + ([(1.0, 0.0), (-1.0, 0.0)] if part.four else [])
        rows.eq('wrench flats: sides', sorted(want), sorted(along), src)
        if part.shape == 'standard':
            area = chord(part.H, part.W) * part.flats
        else:
            c = RULES['step_collar']
            area = chord(part.H, part.W) * c + chord(part.V, part.W) * (part.flats - c)
        for key in want:
            got = along.get(key, [None, None])
            rows.num(f'W/2 flat {key}', part.W / 2, got[0], TOL, src)
            rows.num(f'flat {key} length x chord', area, got[1], .01, src, 'mm2')
    total = volume(part, seen)
    rows.num('volume', total, body.get('volume_mm3'), total * 1e-6, 'derived from the printed values', 'with the bores as read')

    wanted = wanted_threads(part, seen)
    rows.eq('threads, and no other', len(wanted), len(threads), src)
    for name, designation, low_x, high_x in wanted:
        found = [t for t in threads if t.get('designation') == designation and abs(abs(t['axis'][0]) - 1) < 1e-9
                 and abs(thread_span(t)[0] - low_x) < .01]
        rows.eq(name, 1, len(found), src)
        rows.num(name + ': length', high_x - low_x, thread_span(found[0])[1] - thread_span(found[0])[0] if found else None, .01, src)
    rows.rows.append((GAP, 'D g6 limits', f'{part.D_upper:+g} / {part.D_lower:+g}', '-', '', src, 'the model has the nominal diameter'))
    rows.rows.append((GAP, 'd limits', f'{part.d_upper:+g} / {part.d_lower:+g}', '-', '', src, 'the model has the nominal diameter'))
    rows.rows.append((GAP, 'tap drill bores and their flat bottoms', 'not printed', '-', '', src, 'appearance, approximate; never checked'))
    rows.rows.append((GAP, 'thread helix, chamfers, reliefs, drill points, center holes', 'not printed', '-', '', src, 'not modeled'))
    return rows


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}},
                {'command': 'model.threads', 'params': {}}]
    measured, found, threads = run_measure(design, commands, out, 'cantilever-shaft')
    faces = found['faces'] if isinstance(found, dict) else found[0]['faces']
    return evaluate(part, measured, faces, threads['threads'])
