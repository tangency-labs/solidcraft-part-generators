"""Spec check of an inserted precision pivot pin against the printed 2019 US values, read from data/ (never from the design tables).

The axis is X, x = 0 is one end face and L + 2N the other. Each groove (root d, width m) lies inside N, with its inner wall N from the end
face; L is the length between the two inner walls.
The pin is its own mirror image, so no side can be swapped.
"""
from math import pi

from runtime.check import GAP, Rows, run_measure

TOL = .002


def disk(d):
    return pi * d ** 2 / 4


def volume(part):
    return disk(part.D) * (part.total - 2 * part.m) + disk(part.d) * 2 * part.m


def planes(part):
    """[(what, sign of the normal along X, x, area)] of every flat face across the axis."""
    wall, inner = disk(part.D) - disk(part.d), part.N + part.L
    return [('near end face', -1, 0, disk(part.D)), ('near groove: outer wall, N - m', 1, part.N - part.m, wall),
            ('near groove: inner wall, N', -1, part.N, wall), ('far groove: inner wall, N + L', 1, inner, wall),
            ('far groove: outer wall, m further', -1, inner + part.m, wall), ('far end face, L + 2N', 1, part.total, disk(part.D))]


def evaluate(part, measurement, faces, threads=()):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    low, high = (body.get('bbox', {}).get(k) or [None] * 3 for k in ('min', 'max'))
    rows.num('near end', 0, low[0], TOL, 'recipe convention', 'x = 0')
    rows.num('far end', part.total, high[0], TOL, src, 'L + 2N')
    for i in (1, 2):
        rows.num('D/2 to -' + 'XYZ'[i], -part.D / 2, low[i], TOL, src)
        rows.num('D/2 to +' + 'XYZ'[i], part.D / 2, high[i], TOL, src)

    flat = [f for f in faces if f.get('surface_type', 'plane') == 'plane' and f.get('plane_normal') and f.get('centroid')]
    expected = planes(part)
    rows.eq('flat faces, all across the axis, and no other', len(expected), len(flat), src)
    for name, sign, x, area in expected:
        got = [f for f in flat if f['plane_normal'][0] * sign > .999999 and abs(f['centroid'][0] - x) < TOL]
        rows.num(f'{name}: area', area, sum(f['area'] for f in got) if got else None, max(.005, area * 1e-5), src, 'mm2')
    total = volume(part)
    rows.num('volume', total, body.get('volume_mm3'), total * 1e-5, 'derived from the printed values')
    rows.eq('threads', 0, len(threads), src)
    rows.rows.append((GAP, 'D g6 limits', f'{part.D_upper:+g} / {part.D_lower:+g}', '-', '', src, 'the model has the nominal diameter'))
    rows.rows.append((GAP, 'd limits', f'{part.d_upper:+g} / {part.d_lower:+g}', '-', '', src, 'the model has the nominal diameter'))
    rows.rows.append((GAP, 'm limits', f'{part.m_upper:+g} / 0', '-', '', src, 'the model has the nominal width'))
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
