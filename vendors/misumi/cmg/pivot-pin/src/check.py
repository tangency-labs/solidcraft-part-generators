"""Spec check of an inserted precision pivot pin against the printed 2019 US values, read from data/ (never from the design tables).

The axis is X, x = 0 is one end face and L1 = L + 2N + d the other. The two holes d run through along Z, their axes N from the end faces, so
L is what is left between their near walls.
The pin is its own mirror image, so no side can be swapped.
"""
from math import cos, pi, sin, sqrt

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .002


def disk(d):
    return pi * d ** 2 / 4


def crossing(bore, d):
    """Volume a hole of diameter `bore` through the axis of a round bar of diameter d removes."""
    r, big, n = bore / 2, d / 2, 400
    angles = (-pi / 2 + pi * i / n for i in range(n))
    return 4 * r * r * sum(cos(a) ** 2 * sqrt(max(0, big * big - (r * sin(a)) ** 2)) for a in angles) * pi / n


def volume(part):
    return disk(part.D) * part.total - 2 * crossing(part.d, part.D)


def planes(part):
    """[(what, sign of the normal along X, x, area)] of every flat face across the axis."""
    return [('near end face', -1, 0, disk(part.D)), ('far end face, L1', 1, part.total, disk(part.D))]


def check_holes(part, faces, rows, src):
    found = [c for c in hole_cylinders(faces) if abs(c['axis'][0]) < .5]
    rows.eq('two holes, and no other', 2, len(found), src)
    for name, x in (('near', part.N), ('far', part.total - part.N)):
        here = [c for c in found if abs(c['origin'][0] - x) < TOL]
        rows.eq(f'{name} hole: axis N = {part.N:g} from the end face', 1, len(here), src)
        rows.true(f'{name} hole: along Z, through the pin axis', here and abs(here[0]['axis'][2]) > .999999 and abs(here[0]['origin'][1]) < TOL, src)
        rows.num(f'{name} hole: d', part.d, 2 * here[0]['radius'] if here else None, TOL, src)


def evaluate(part, measurement, faces, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get('bbox', {}).get(k) or [None] * 3 for k in ('min', 'max'))
    rows.num('near end', 0, low[0], TOL, 'recipe convention', 'x = 0')
    rows.num('far end', part.total, high[0], TOL, src, 'L1 = L + 2N + d')
    for i in (1, 2):
        rows.num('D/2 to -' + 'XYZ'[i], -part.D / 2, low[i], TOL, src)
        rows.num('D/2 to +' + 'XYZ'[i], part.D / 2, high[i], TOL, src)

    flat = [f for f in faces if f.get('surface_type', 'plane') == 'plane' and f.get('plane_normal') and f.get('centroid')]
    expected = planes(part)
    rows.eq('flat faces, all across the axis, and no other', len(expected), len(flat), src)
    for name, sign, x, area in expected:
        got = [f for f in flat if f['plane_normal'][0] * sign > .999999 and abs(f['centroid'][0] - x) < TOL]
        rows.num(f'{name}: area', area, sum(f['area'] for f in got) if got else None, max(.005, area * 1e-5), src, 'mm2')
    check_holes(part, faces, rows, src)
    total = volume(part)
    rows.num('volume', total, body.get('volume_mm3'), total * 1e-5, 'derived from the printed values')
    rows.eq('threads', 0, len(threads), src)
    rows.rows.append((GAP, 'D g6 limits', f'{part.D_upper:+g} / {part.D_lower:+g}', '-', '', src, 'the model has the nominal diameter'))
    rows.rows.append((GAP, 'end chamfers', 'C0.5 or less', '-', '', src, 'no size printed, left out'))
    rows.rows.append((GAP, 'identification grooves, center holes', 'no size printed', '-', '', src, 'left out'))
    return rows


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}},
                {'command': 'model.threads', 'params': {}}]
    measured, found, threads = run_measure(design, commands, out, 'pivot-pin')
    faces = found['faces'] if isinstance(found, dict) else found[0]['faces']
    return evaluate(part, measured, faces, threads['threads'])
