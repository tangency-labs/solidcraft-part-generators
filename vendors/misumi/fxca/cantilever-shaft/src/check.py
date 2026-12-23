"""Spec check of an inserted cantilever shaft against the printed 2019 US values, read from data/ (never from the design tables).

The axis is X, x = 0 is the collar face on the thread side. The thread and the pilot run to -X, the collar and the shaft to +X. Every
length is the place of a flat face that the printed extension lines touch, and every diameter comes from the area of such a face:
  tip -(N + G), collar 0 and Y, groove walls Y + F and Y + F + m, end Y + F + n; the flats end at x = 15 when Y is 17 or more.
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


def across_x(faces, sign, x):
    """Total area of the flat faces at x that look to -X (sign -1) or +X (sign 1); None without one."""
    found = [f['area'] for f in faces if f.get('plane_normal') and f.get('centroid') and f['plane_normal'][0] * sign > .999999
             and abs(f['centroid'][0] - x) < .002]
    return sum(found) if found else None


def other_faces(faces, want):
    """Where each flat face along the axis that is no wrench flat lies, for the row that names it."""
    out = []
    for f in faces:
        n, c = f.get('plane_normal'), f.get('centroid')
        if n and c and abs(n[0]) < 1e-6 and (round(n[1], 3) + 0.0, round(n[2], 3) + 0.0) not in want:
            out.append(f"{f.get('surface_type')} n=({n[1]:.3f},{n[2]:.3f}) at x={c[0]:.3f} y={c[1]:.3f} z={c[2]:.3f} area {f['area']:.4f}")
    return '; '.join(out)


def side_faces(faces):
    """{outward normal (y, z), rounded: [distance from the axis, area]} of the flat faces along the axis."""
    out = {}
    for f in faces:
        n, c = f.get('plane_normal'), f.get('centroid')
        if not n or not c or abs(n[0]) > 1e-6:
            continue
        key = (round(n[1], 3) + 0.0, round(n[2], 3) + 0.0)
        at = n[1] * c[1] + n[2] * c[2]
        row = out.setdefault(key, [at, 0])
        if abs(row[0] - at) > .002:
            row[0] = float('nan')
        row[1] += f['area']
    return out


def collar_section(part, d):
    """Area of a round collar of diameter d where the flats run."""
    return disk(d) - (4 if part.four else 2) * segment(d, part.W)


def volume(part):
    front = disk(part.P) * (part.G + part.N)
    shaft = disk(part.D) * (part.F + part.n - part.m) + disk(part.d) * part.m
    if part.shape == 'hex':
        return front + shaft + sqrt(3) / 2 * part.B ** 2 * part.Y
    sides = 4 if part.four else 2
    if part.shape == 'standard':
        collar = disk(part.H) * part.Y - sides * segment(part.H, part.W) * part.flats
    else:
        c = RULES['step_collar']
        collar = disk(part.H) * c + disk(part.V) * (part.Y - c)
        collar -= sides * (segment(part.H, part.W) * c + segment(part.V, part.W) * (part.flats - c))
    return front + shaft + collar


def evaluate(part, measurement, faces, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get('bbox', {}).get(k) or [None] * 3 for k in ('min', 'max'))
    span = lambda i: None if low[i] is None else high[i] - low[i]
    tip, end = -(part.G + part.N), part.Y + part.F + part.n
    rows.num('overall length (thread + G + Y + F + n)', end - tip, span(0), TOL, src)
    rows.num('thread end face', tip, low[0], TOL, src, 'x = 0 is the collar face on the thread side')
    rows.num('shaft end face', end, high[0], TOL, src)
    for i in (1, 2):
        rows.num('axis ' + 'XYZ'[i], 0, None if low[i] is None else (low[i] + high[i]) / 2, TOL, 'recipe convention')

    def face(name, expected, sign, x, note=''):
        rows.num(name, expected, across_x(faces, sign, x), max(.01, expected * 1e-5), src, note or f'face at x = {x:g}; mm2')

    face('P: thread end face area', disk(part.P), -1, tip)
    if part.shape == 'hex':
        hexagon = sqrt(3) / 2 * part.B ** 2
        face('B, P: collar face on the thread side', hexagon - disk(part.P), -1, 0)
        face('Y: collar face on the shaft side', hexagon - disk(part.D), 1, part.Y)
    else:
        boss = part.H if part.shape == 'standard' else part.V
        face('H, P: collar face on the thread side', collar_section(part, part.H) - disk(part.P), -1, 0)
        face('Y: collar face on the shaft side', (collar_section(part, boss) if part.flats >= part.Y else disk(boss)) - disk(part.D), 1, part.Y)
        if part.shape == 'stepped':
            c = RULES['step_collar']
            face(f'{c:g}: step from H down to V', collar_section(part, part.H) - (collar_section(part, part.V) if part.flats > c else disk(part.V)),
                 1, c, 'H collar length from the thread-side face; mm2')
        if part.flats < part.Y and segment(boss, part.W) > 1e-6:
            face(f'flats length {part.flats:g} from the thread-side face', (4 if part.four else 2) * segment(boss, part.W), -1, part.flats,
                 'end wall of the flats; mm2')
    face('F, D, d: groove wall on the collar side', disk(part.D) - disk(part.d), 1, part.Y + part.F)
    face('m: groove wall on the end side', disk(part.D) - disk(part.d), -1, part.Y + part.F + part.m)
    face('D: shaft end face area', disk(part.D), 1, end)

    sides = side_faces(faces)
    if part.shape == 'hex':
        half = round(sqrt(3) / 2, 3)
        want = [(0.0, 1.0), (0.0, -1.0), (half, .5), (half, -.5), (-half, .5), (-half, -.5)]
        rows.eq('hex: two faces across Z, four at 60 degrees', sorted(want), sorted(sides), src)
        for key in want:
            got = sides.get(key, [None, None])
            rows.num(f'B/2 face {key}', part.B / 2, got[0], TOL, src)
            rows.num(f'Y x side of face {key}', part.Y * part.B / sqrt(3), got[1], .01, src, 'mm2')
        rows.rows.append((GAP, '(C) across corners', f'{part.C:g}', '-' if span(1) is None else f'{span(1):.3f}', '', src,
                          'printed in parentheses as a reference; the collar is a regular hexagon of the printed B'))
    else:
        want = [(0.0, 1.0), (0.0, -1.0)] + ([(1.0, 0.0), (-1.0, 0.0)] if part.four else [])
        rows.eq('wrench flats: sides', sorted(want), sorted(sides), src, other_faces(faces, want))
        if part.shape == 'standard':
            area = chord(part.H, part.W) * part.flats
        else:
            c = RULES['step_collar']
            area = chord(part.H, part.W) * c + chord(part.V, part.W) * (part.flats - c)
        for key in want:
            got = sides.get(key, [None, None])
            rows.num(f'W/2 flat {key}', part.W / 2, got[0], TOL, src)
            rows.num(f'flat {key} length x chord', area, got[1], .01, src, 'mm2')
    expected = volume(part)
    rows.num('volume', expected, body.get('volume_mm3'), expected * 1e-6, 'derived from the printed values', 'no chamfer or relief')
    mine = [t for t in threads if t.get('designation') == f'M{part.M}' and abs(abs(t['axis'][0]) - 1) < 1e-9]
    rows.eq(f'one M{part.M} thread and no other', (1, 1), (len(mine), len(threads)), src)
    span_x = sorted(mine[0]['axis_point'][0] + mine[0]['axis'][0] * mine[0][k] for k in ('start', 'end')) if mine else [None, None]
    rows.num('thread starts at the thread end face', tip, span_x[0], .01, src)
    rows.num('thread length (M x 1.5 or N)', part.N, None if span_x[0] is None else span_x[1] - span_x[0], .01, src)
    for name, nominal, limits in (('D g6', part.D, (part.D_upper, part.D_lower)), ('d', part.d, (part.d_upper, part.d_lower))):
        rows.rows.append((GAP, f'{name} limits', f'{limits[0]:+g} / {limits[1]:+g}', '-', '', src, 'the model has the nominal diameter'))
    rows.rows.append((GAP, 'thread helix, reliefs, chamfers, center holes, other tolerances', 'not printed', '-', '', src, 'not modeled'))
    return rows


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}},
                {'command': 'model.threads', 'params': {}}]
    measured, found, threads = run_measure(design, commands, out, 'cantilever-shaft')
    faces = found['faces'] if isinstance(found, dict) else found[0]['faces']
    return evaluate(part, measured, faces, threads['threads'])
