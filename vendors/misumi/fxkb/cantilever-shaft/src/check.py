"""Spec check of an inserted cantilever shaft against the printed 2019 US values, read from data/ (never from the design tables).

The axis is X, x = 0 is the face of the hexagon on the mount side. The pilot P and its thread run to -X, the hexagon, the boss of the stepped
type and the shaft to +X. Every length is the place of a flat face that the printed extension lines touch, and every diameter comes from the
area of such a face:
  thread end -(N + G); hexagon 0 and Y, or Y - 3 with the boss from there to Y;
  end face Y + F, hole bottom MA x 2 before it.
The hexagon has two faces across Z and four at 60 degrees to them.
"""
from math import pi, sqrt

from runtime.check import GAP, Rows, run_measure

TOL = .002


def disk(d):
    return pi * d ** 2 / 4


def hexagon(b):
    return sqrt(3) / 2 * b ** 2


def planes(part, bore=0):
    """{(sign of the normal along X, x): total area} of every flat face across the axis. `bore` is the area of the end hole, which the part
    tells because the page prints no tap drill."""
    out = {}

    def add(sign, x, area):
        if area > 1e-6:
            key = (sign, round(x, 4))
            out[key] = out.get(key, 0) + area

    add(-1, part.start, disk(part.P))
    add(-1, 0, hexagon(part.B) - disk(part.P))
    if part.stepped:
        add(1, part.hexagon, hexagon(part.B) - disk(part.V))
    add(1, part.Y, (disk(part.V) if part.stepped else hexagon(part.B)) - disk(part.D))
    add(1, part.end - 2 * part.MA, bore)
    add(1, part.end, disk(part.D) - bore)
    return out


def volume(part, bore):
    total = disk(part.P) * (part.G + part.N) + hexagon(part.B) * part.hexagon
    if part.stepped:
        total += disk(part.V) * (part.Y - part.hexagon)
    return total + disk(part.D) * part.F - bore * 2 * part.MA


def flat_faces(faces):
    """The measured {(sign, x): area}, and {outward (y, z) normal: [distance from the axis, area]} of the faces along the axis."""
    across, along = {}, {}
    for f in faces:
        n, c = f.get('plane_normal'), f.get('centroid')
        if f.get('surface_type', 'plane') != 'plane' or not n or not c:
            continue
        if abs(n[0]) > .999999:
            sign = 1 if n[0] > 0 else -1
            at = next((x for s, x in across if s == sign and abs(x - c[0]) < TOL), round(c[0], 4))
            across[sign, at] = across.get((sign, at), 0) + f['area']
        elif abs(n[0]) < 1e-6:
            key = (round(n[1], 3) + 0.0, round(n[2], 3) + 0.0)
            distance = n[1] * c[1] + n[2] * c[2]
            row = along.setdefault(key, [distance, 0])
            if abs(row[0] - distance) > TOL:
                row[0] = float('nan')
            row[1] += f['area']
    return across, along


def area_at(across, sign, x):
    return next((a for (s, at), a in across.items() if s == sign and abs(at - x) < TOL), None)


def thread_span(thread):
    return sorted(thread['axis_point'][0] + thread['axis'][0] * thread[k] for k in ('start', 'end'))


def wanted_threads(part):
    """(name, designation, low x, high x) of every printed thread."""
    out = [(f'mount thread M{part.M}', f'M{part.M}', part.start, -part.G)]
    out.append((f'tapped hole M{part.MA} in the end face', f'M{part.MA}', part.end - 2 * part.MA, part.end))
    return out


def check_hexagon(part, along, low, high, rows, src):
    half = round(sqrt(3) / 2, 3)
    want = [(0.0, 1.0), (0.0, -1.0), (half, .5), (half, -.5), (-half, .5), (-half, -.5)]
    rows.eq('hexagon: two faces across Z, four at 60 degrees', sorted(want), sorted(along), src)
    for key in want:
        got = along.get(key, [None, None])
        rows.num(f'B/2 face {key}', part.B / 2, got[0], TOL, src)
        rows.num(f'length x side of face {key}', part.hexagon * part.B / sqrt(3), got[1], .01, src, 'mm2')
    rows.rows.append((GAP, '(C) across corners', f'{part.C:g}', '-' if low[1] is None else f'{high[1] - low[1]:.3f}', '', src,
                      'printed in parentheses as a reference; the collar is a regular hexagon of the printed B'))


def evaluate(part, measurement, faces, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get('bbox', {}).get(k) or [None] * 3 for k in ('min', 'max'))
    rows.num('mount thread end face', part.start, low[0], TOL, src, 'x = 0 is the face of the hexagon on the mount side')
    rows.num('end face', part.end, high[0], TOL, src, 'Y + F')
    for i in (1, 2):
        rows.num('axis ' + 'XYZ'[i], 0, None if low[i] is None else (low[i] + high[i]) / 2, TOL, 'recipe convention')

    across, along = flat_faces(faces)
    bore, used = 0.0, None
    # The flat bottom of the end hole has the area of its bore; where another printed face lies in the same plane, that area is taken off.
    used = (1, round(part.end - 2 * part.MA, 4))
    bore = max(0.0, (area_at(across, *used) or 0.0) - planes(part).get(used, 0.0))
    rows.true(f'the tapped hole of the end face ends MA x 2 = {2 * part.MA:g} deep', area_at(across, *used) is not None, src)
    rows.true(f'end hole: a bore smaller than M{part.MA}', 0 < bore < disk(part.MA), src, 'the page prints no tap drill')
    expected = planes(part, bore)
    for (sign, x), area in sorted(expected.items(), key=lambda item: item[0][1]):
        if (sign, x) != used:
            rows.num(f'face at x = {x:g} looking {"+" if sign > 0 else "-"}X', area, area_at(across, sign, x), max(.01, area * 1e-5), src, 'mm2')
    rows.eq('no other faces across the axis', len(expected), len(across), src)
    check_hexagon(part, along, low, high, rows, src)
    total = volume(part, bore)
    rows.num('volume', total, body.get('volume_mm3'), total * 1e-6, 'derived from the printed values', 'with the bore as read')

    wanted = wanted_threads(part)
    rows.eq('threads, and no other', len(wanted), len(threads), src)
    for name, designation, low_x, high_x in wanted:
        found = [t for t in threads if t.get('designation') == designation and abs(abs(t['axis'][0]) - 1) < 1e-9
                 and abs(thread_span(t)[0] - low_x) < .01]
        rows.eq(name, 1, len(found), src)
        rows.num(name + ': length', high_x - low_x, thread_span(found[0])[1] - thread_span(found[0])[0] if found else None, .01, src)
    rows.rows.append((GAP, 'D g6 limits', f'{part.D_upper:+g} / {part.D_lower:+g}', '-', '', src, 'the model has the nominal diameter'))
    rows.rows.append((GAP, 'tap drill bore and its flat bottom', 'not printed', '-', '', src, 'appearance, approximate; never checked'))
    rows.rows.append((GAP, 'thread helix, chamfers, reliefs, center holes', 'not printed', '-', '', src, 'not modeled'))
    return rows


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}},
                {'command': 'model.threads', 'params': {}}]
    measured, found, threads = run_measure(design, commands, out, 'cantilever-shaft')
    faces = found['faces'] if isinstance(found, dict) else found[0]['faces']
    return evaluate(part, measured, faces, threads['threads'])
