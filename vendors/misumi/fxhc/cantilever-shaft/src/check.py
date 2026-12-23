"""Spec check of an inserted bolt mount cantilever shaft against the printed 2019 US values, read from data/ (never from the design tables).

The axis is X, x = 0 is the mount face of the collar. The tapped hole opens there and the stud thread is at the far end, +X. Every length
is the place of a flat face that the printed extension lines touch, and every diameter comes from the area of such a face:
  0 mount face, Y shoulder of the D section, Y + F its far shoulder, Y + F + g end of the undercut, Y + F + MA x 1.5 end face.
With APC a pilot of diameter D stands on the mount face, -5 to 0, and the hole depth is taken from its face.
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


def start(part):
    return -RULES['apc_length'] if part.apc else 0


def depth(part):
    return RULES['thread_factor'] * part.M


def planes(part, bore, f):
    """{(sign of the normal along X, x): total area} of every flat face across the axis."""
    out = {}

    def add(sign, x, area):
        if area > 1e-6:
            key = (sign, round(x, 4))
            out[key] = out.get(key, 0) + area

    x0, far, end = start(part), part.Y + part.F, part.Y + part.F + part.length
    hexagon = sqrt(3) / 2 * part.B ** 2 if part.shape == 'hex' else 0
    face = hexagon if part.shape == 'hex' else collar_section(part, part.H)
    if part.apc:
        add(-1, x0, disk(part.D - 2 * RULES['apc_chamfer']) - bore)
        add(-1, 0, face - disk(part.D))
    else:
        add(-1, 0, face - bore)
    add(-1, x0 + depth(part), bore)                               # bottom of the tapped hole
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
    if part.relieved:
        add(1, far, disk(part.D) - disk(f))
        add(-1, far + part.g, disk(part.MA) - disk(f))
    add(1, end, disk(part.MA))
    return out


def volume(part, bore, f, g):
    L = part.length
    total = disk(part.D) * part.F - bore * depth(part)
    total += disk(f) * g + disk(part.MA) * (L - g) if part.relieved else disk(part.D) * L
    if part.apc:
        c, d = RULES['apc_chamfer'], part.D
        total += disk(d) * (RULES['apc_length'] - c) + pi * c / 12 * (d * d + d * (d - 2 * c) + (d - 2 * c) ** 2)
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
        if not n or not c:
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


def other_faces(faces, want):
    """Where each flat face along the axis that is no wrench flat lies, for the row that names it."""
    out = []
    for f in faces:
        n, c = f.get('plane_normal'), f.get('centroid')
        if n and c and abs(n[0]) < 1e-6 and (round(n[1], 3) + 0.0, round(n[2], 3) + 0.0) not in want:
            out.append(f"{f.get('surface_type')} n=({n[1]:.3f},{n[2]:.3f}) at x={c[0]:.3f} y={c[1]:.3f} z={c[2]:.3f} area {f['area']:.4f}")
    return '; '.join(out)


def thread_span(thread):
    return sorted(thread['axis_point'][0] + thread['axis'][0] * thread[k] for k in ('start', 'end'))


def evaluate(part, measurement, faces, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get('bbox', {}).get(k) or [None] * 3 for k in ('min', 'max'))
    span = lambda i: None if low[i] is None else high[i] - low[i]
    x0, far, end = start(part), part.Y + part.F, part.Y + part.F + part.length
    rows.num('mount end (0, or -5 with the APC pilot)', x0, low[0], TOL, src, 'x = 0 is the mount face of the collar')
    rows.num('stud end face (Y + F + MA x 1.5)', end, high[0], TOL, src)
    for i in (1, 2):
        rows.num('axis ' + 'XYZ'[i], 0, None if low[i] is None else (low[i] + high[i]) / 2, TOL, 'recipe convention')

    across, along = flat_faces(faces)

    def area_at(sign, x):
        return next((a for (s, at), a in across.items() if s == sign and abs(at - x) < .002), None)

    # The page prints no tap drill and only ranges for the undercut: the bore and the undercut are read from the part,
    # taken as they are in the printed areas and volume, and f and g are held to their printed ranges.
    drilled = (-1, round(x0 + depth(part), 4))
    g, f = 0.0, 0.0
    if part.relieved:
        limits = {k: float(part.thread[k]) for k in ('g_min', 'g_max', 'f_min', 'f_max')}
        step = area_at(1, far)
        f = sqrt(max(0.0, disk(part.D) - step) * 4 / pi) if step is not None else 0.0
        g = next((at - far for (s, at) in sorted(across, key=lambda k: k[1])
                  if s < 0 and far + .002 < at <= far + limits['g_max'] + .002), 0.0)
        for name, got, low_end, high_end in (('undercut width g', g, limits['g_min'], limits['g_max']),
                                             ('undercut diameter f', f, limits['f_min'], limits['f_max'])):
            rows.true(f'{name} within the printed {low_end:g} to {high_end:g}', low_end - .002 <= got <= high_end + .002, src,
                      f'read {got:.3f}')
    # the bottom of the tapped hole can lie on the plane where the flats end: what is left there is the bore
    bore = max(0.0, (area_at(*drilled) or 0.0) - planes(part, 0.0, f).get(drilled, 0.0))
    expected = planes(part, bore, f)
    if part.relieved:
        expected = {(sign, round(far + g, 4)) if sign < 0 and abs(x - (far + part.g)) < .002 else (sign, x): area
                    for (sign, x), area in expected.items()}
    for (sign, x), area in sorted(expected.items(), key=lambda item: item[0][1]):
        got = area_at(sign, x)
        if (sign, x) == drilled:
            rows.true(f'tapped hole ends M x 1.5 = {depth(part):g} deep', got is not None and 0 < bore < disk(part.M), src)
        elif not (part.relieved and sign > 0 and abs(x - far) < .002):      # that area gave f, above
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
        rows.rows.append((GAP, '(C) across corners', f'{part.C:g}', '-' if span(1) is None else f'{span(1):.3f}', '', src,
                          'printed in parentheses as a reference; the collar is a regular hexagon of the printed B'))
    else:
        want = [(0.0, 1.0), (0.0, -1.0)] + ([(1.0, 0.0), (-1.0, 0.0)] if part.four else [])
        rows.eq('wrench flats: sides', sorted(want), sorted(along), src, other_faces(faces, want))
        if part.shape == 'standard':
            area = chord(part.H, part.W) * part.flats
        else:
            c = RULES['step_collar']
            area = chord(part.H, part.W) * c + chord(part.V, part.W) * (part.flats - c)
        for key in want:
            got = along.get(key, [None, None])
            rows.num(f'W/2 flat {key}', part.W / 2, got[0], TOL, src)
            rows.num(f'flat {key} length x chord', area, got[1], .01, src, 'mm2')
    total = volume(part, bore, f, g)
    rows.num('volume', total, body.get('volume_mm3'), total * 1e-6, 'derived from the printed values',
             'with the bore and undercut as read; cosmetic threads')
    stud, hole = part.thread['designation'], f'M{part.M}'
    wanted = [('stud thread ' + stud, stud, far + g, end), ('tapped hole ' + hole, hole, x0, x0 + depth(part))]
    rows.eq('two threads and no other', 2, len(threads), src)
    for name, designation, low_x, high_x in wanted:
        found = [t for t in threads if t.get('designation') == designation and abs(abs(t['axis'][0]) - 1) < 1e-9
                 and abs(thread_span(t)[0] - low_x) < .01]
        rows.eq(name, 1, len(found), src)
        rows.num(name + ': length', high_x - low_x, thread_span(found[0])[1] - thread_span(found[0])[0] if found else None, .01, src)
    rows.rows.append((GAP, 'D g6 limits', f'{part.D_upper:+g} / {part.D_lower:+g}', '-', '', src, 'the model has the nominal diameter'))
    rows.rows.append((GAP, 'tap drill bore and its flat bottom', 'not printed', '-', '', src, 'appearance, approximate; never checked'))
    rows.rows.append((GAP, 'thread helix, drill point, chamfers, reliefs, undercut radius, center holes', 'not printed', '-', '',
                      src, 'not modeled'))
    return rows


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}},
                {'command': 'model.threads', 'params': {}}]
    measured, found, threads = run_measure(design, commands, out, 'cantilever-shaft')
    faces = found['faces'] if isinstance(found, dict) else found[0]['faces']
    return evaluate(part, measured, faces, threads['threads'])
