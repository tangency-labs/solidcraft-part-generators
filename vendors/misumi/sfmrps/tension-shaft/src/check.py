"""Spec check of an inserted shaft for tension against the printed 2019 US values, read from data/ (never from the design tables).

The axis is X, x = 0 is the near end face and (Y) = L + 2F the far one. Each end has two flats across Y, W apart and F long; between the
steps, over L, the shaft is round. The tapped holes of the pull type run through along Z, parallel to the flats, T from each end face.
Lengths are the places of flat faces the printed extension lines touch. The part is its own mirror image in all three planes, so no side
can be swapped.
"""
from math import acos, cos, pi, sin, sqrt

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import CHAMFER

TOL = .002


def disk(d):
    return pi * d ** 2 / 4


def chord(d, w):
    return sqrt(d * d - w * w)


def section(d, w):
    """Area of a circle of diameter d between two flats w apart."""
    r, a = d / 2, w / 2
    return disk(d) - 2 * (r * r * acos(a / r) - a * sqrt(r * r - a * a))


def crossing(bore, d):
    """Volume a hole of diameter `bore` through the axis of a round bar of diameter d removes."""
    r, big, n = bore / 2, d / 2, 400
    angles = (-pi / 2 + pi * i / n for i in range(n))
    return 4 * r * r * sum(cos(a) ** 2 * sqrt(big * big - (r * sin(a)) ** 2) for a in angles) * pi / n


def volume(part, bore):
    c, n = CHAMFER, 200
    at = [section(part.D - 2 * c + 2 * c * i / n, part.W - 2 * c + 2 * c * i / n) for i in range(n + 1)]
    end = (at[0] + at[-1] + 4 * sum(at[1:-1:2]) + 2 * sum(at[2:-1:2])) * c / n / 3
    return disk(part.D) * part.L + 2 * (section(part.D, part.W) * (part.F - c) + end) - (2 * crossing(bore, part.D) if bore else 0)


def planes(part):
    """{(sign of the normal along X, x): area} of every flat face across the axis."""
    end = section(part.D - 2 * CHAMFER, part.W - 2 * CHAMFER)
    step = disk(part.D) - section(part.D, part.W)
    return {(-1, 0): end, (-1, part.F): step, (1, part.F + part.L): step, (1, part.total): end}


def flat_faces(faces):
    """The planes by direction: {(sign, x): area} across the axis, [(normal, centroid, area)] along it, and the same for the sloped ones."""
    across, along, sloped = {}, [], []
    for f in faces:
        n, c = f.get('plane_normal'), f.get('centroid')
        if f.get('surface_type', 'plane') != 'plane' or not n or not c:
            continue
        if abs(n[0]) > .999999:
            sign = 1 if n[0] > 0 else -1
            at = next((x for s, x in across if s == sign and abs(x - c[0]) < TOL), c[0])
            across[sign, at] = across.get((sign, at), 0) + f['area']
        else:
            (along if abs(n[0]) < 1e-6 else sloped).append((n, c, f['area']))
    return across, along, sloped


def check_flats(part, along, rows, src):
    """Two flats at each end, W apart, from the chamfer to F."""
    rows.eq('flats: four, and no other plane along the axis', 4, len(along), src)
    long = part.F - CHAMFER
    for end, middle in (('near', CHAMFER + long / 2), ('far', part.total - CHAMFER - long / 2)):
        for side in (1, -1):
            found = [(n, c, a) for n, c, a in along if n[1] * side > .999999 and abs(c[0] - middle) < TOL]
            name = f"{end} flat looking {'+' if side > 0 else '-'}Y"
            rows.eq(f'{name}, centered between the chamfer and F', 1, len(found), src)
            n, c, a = found[0] if found else (None, [None] * 3, None)
            rows.num(f'{name}: W/2', part.W / 2, None if c[1] is None else side * c[1], TOL, src)
            rows.num(f'{name}: (F - C) x chord', long * chord(part.D, part.W), a, .01, src, 'mm2')


def check_chamfers(part, sloped, rows, src):
    """C0.5 runs round the whole end, so each flat has its sloped plane at the end face."""
    rows.eq('chamfer planes along the flats', 4, len(sloped), src)
    good = 0
    for n, c, _ in sloped:
        from_end = c[0] if n[0] < 0 else part.total - c[0]
        good += abs(abs(n[0]) - sqrt(.5)) < 1e-5 and abs(abs(n[1]) - sqrt(.5)) < 1e-5 and c[1] * n[1] > 0 \
            and abs(abs(c[1]) - from_end - (part.W / 2 - CHAMFER)) < TOL
    rows.eq('chamfer planes that are C0.5 at 45 degrees', 4, good, src)


def check_holes(part, faces, threads, rows, src):
    """The bore diameter, 0 for push. The page prints M and T; the bore itself is not printed."""
    cross = [c for c in hole_cylinders(faces) if abs(c['axis'][0]) < .5]
    if part.M is None:
        rows.eq('push type: no hole', 0, len(cross), src)
        rows.eq('threads', 0, len(threads), src)
        return 0
    rows.eq('two holes, and no other', 2, len(cross), src)
    size = min((2 * c['radius'] for c in cross), default=None)
    for name, x in (('near', part.T), ('far', part.total - part.T)):
        found = [c for c in cross if abs(c['origin'][0] - x) < TOL]
        rows.eq(f'{name} hole: axis T = {part.T:g} from the end face', 1, len(found), src)
        rows.true(f'{name} hole: along Z, parallel to the flats, through the shaft axis',
                  found and abs(found[0]['axis'][2]) > .999999 and abs(found[0]['origin'][1]) < TOL, src)
        rows.true(f'{name} hole: a bore smaller than M{part.M:g}', found and 0 < 2 * found[0]['radius'] < part.M, src, 'the page prints no tap drill')
    if part.M == 2.6:
        rows.eq('threads', 0, len(threads), 'recipe convention', 'M2.6 has no thread feature')
        rows.rows.append((GAP, 'M2.6 threads', 'M2.6', '-', '', src, 'drawn as plain bores: no thread feature of that size'))
        return size
    rows.eq('threads, and no other', 2, len(threads), src)
    for name, x in (('near', part.T), ('far', part.total - part.T)):
        found = [t for t in threads if t.get('designation') == f'M{part.M:g}' and abs(abs(t['axis'][2]) - 1) < 1e-9 and abs(t['axis_point'][0] - x) < TOL]
        rows.eq(f'{name} thread M{part.M:g}', 1, len(found), src)
        rows.num(f'{name} thread: through D', part.D, abs(found[0]['end'] - found[0]['start']) if found else None, .01, src)
    return size


def evaluate(part, measurement, faces, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get('bbox', {}).get(k) or [None] * 3 for k in ('min', 'max'))
    rows.num('near end face', 0, low[0], TOL, 'recipe convention', 'x = 0')
    rows.num('far end face, (Y) = L + 2F', part.total, high[0], TOL, src)
    for i in (1, 2):
        rows.num('D/2 to -' + 'XYZ'[i], -part.D / 2, low[i], TOL, src)
        rows.num('D/2 to +' + 'XYZ'[i], part.D / 2, high[i], TOL, src)

    across, along, sloped = flat_faces(faces)
    expected = planes(part)
    names = {(-1, 0): 'near end face, inside C0.5', (-1, part.F): 'near step at F', (1, part.F + part.L): 'far step at F + L',
             (1, part.total): 'far end face, inside C0.5'}
    for (sign, x), area in expected.items():
        got = next((a for (s, at), a in across.items() if s == sign and abs(at - x) < TOL), None)
        rows.num(names[sign, x], area, got, max(.01, area * 1e-5), src, 'mm2')
    rows.eq('no other faces across the axis', 4, len(across), src)
    check_flats(part, along, rows, src)
    check_chamfers(part, sloped, rows, src)
    bore = check_holes(part, faces, threads, rows, src)
    total = volume(part, bore or 0)
    rows.num('volume', total, body.get('volume_mm3'), total * 1e-5, 'derived from the printed values', 'with the bores as read' if part.M else '')

    rows.rows.append((GAP, 'D h9 limits', f'{part.D_upper:+g} / {part.D_lower:+g}', '-', '', src, 'the model has the nominal diameter'))
    rows.rows.append((GAP, 'W limits', '+0 / -0.1', '-', '', src, 'the model has the nominal size'))
    if part.M:
        rows.rows.append((GAP, 'tap drill bores', 'not printed', '-', '', src, 'appearance, approximate; never checked'))
    return rows


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}},
                {'command': 'model.threads', 'params': {}}]
    measured, found, threads = run_measure(design, commands, out, 'tension-shaft')
    faces = found['faces'] if isinstance(found, dict) else found[0]['faces']
    return evaluate(part, measured, faces, threads['threads'])
