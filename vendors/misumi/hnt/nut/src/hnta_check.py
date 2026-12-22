"""Measure printed requirements independently of the design tables."""
from runtime.check import Rows, hole_cylinders
from .hnta import SIZES

SPEC = {s: {k: float(r[k]) for k in ('length', 'width', 'neck', 'thickness', 'shoulder')}
        for s, r in SIZES.items()}


def evaluate(part, measurement, faces, distances):
    rows = Rows()
    # The printed row of the part itself (HNTA, or HNTASN8 whose T differs), never a size-keyed table of another design.
    s = {k: float(part.spec[k]) for k in ('length', 'width', 'neck', 'thickness', 'shoulder')}
    src = part.spec['source']+' 2019 US p.'+part.spec['page']
    bodies = measurement.get('bodies', [])
    rows.eq('one closed nut', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    bounds = bodies[0].get('bbox', {}) if bodies else {}
    lo, hi = bounds.get('min'), bounds.get('max')
    for axis, key in enumerate(('length', 'width', 'thickness')):
        rows.num(key, s[key], hi[axis]-lo[axis] if lo and hi else None, .005, src)
    for key, actual in zip(('neck', 'shoulder'), distances):
        rows.num(key, s[key], actual, .005, src)
    rows.num('neck above the wings, seen from the end: height of the wing tops', s['shoulder'],
             wing_tops(faces, s['thickness'], s['shoulder']), .005, src, 'no upward wing top: the nut is upside down')
    holes = [h for h in hole_cylinders(faces) if abs(h['axis'][2]) > .999]
    hole = holes[0] if len(holes) == 1 else None
    rows.num('nominal thread hole M'+str(part.m), part.m, 2*hole['radius'] if hole else None, .005, src)
    for axis, expected in [(0, s['length']/2), (1, 0)]:
        rows.num('hole center '+str(axis), expected, hole['origin'][axis] if hole else None, .005, src+'; centered in drawing')
    # Absence of a published mass is a note, never a numerical pass or invented spec.
    volume = bodies[0].get('volume_mm3') if bodies else None
    rows.gap('side outline (volume shown, not an outline measurement)', 0, volume, src, 'Side artwork conflicts with printed dimensions. Drawn-only rounds and flanks require review; no tuned values or drawing-match claim.')
    return rows


def wing_tops(faces, thickness, shoulder):
    """Height of the upward faces below the top of the neck, the one farthest from `shoulder`. None when none looks up: the neck is below."""
    heights = [f['centroid'][2] for f in faces if f.get('plane_normal') and f.get('centroid')
               and f['plane_normal'][2] > .999 and f['centroid'][2] < thickness-.005]
    return max(heights, key=lambda z: abs(z-shoulder), default=None)


def plane_gap(reply, axis):
    """The separation of two parallel planar faces along their normal (`axis`: 1 = Y, 2 = Z).

    inspect.measure reports the faces' minimum distance; that is the printed dimension only when the faces overlap seen
    along the normal. HNTA's bottom flat (|y| <= bottom_half) and its shoulders (|y| >= neck/2) do not, so the minimum
    is a diagonal. Any other pair of faces (not planar, not parallel) gives None, which fails the row."""
    if not isinstance(reply, dict) or reply.get('delta') is None:
        return None
    items = reply.get('items', [])
    if len(items) != 2 or not all(i.get('planar') for i in items) or abs(abs(reply.get('angle_deg', 0)) - 180) > 1e-6:
        return None
    return abs(reply['delta'][axis])


def check(part, design, out):
    s = {k: float(part.spec[k]) for k in ('length', 'width', 'neck', 'thickness', 'shoulder')}
    # Pick at X=1, away from the central hole and rounded ends of each face.
    pairs = [([1, -s['neck']/2, (s['shoulder']+s['thickness'])/2],
              [1, s['neck']/2, (s['shoulder']+s['thickness'])/2]),
             ([1, 0, 0], [1, (s['neck']+s['width'])/4, s['shoulder']])]
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}}]
    for a, b in pairs:
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': part.code, 'point': a},
            {'type': 'face', 'body': part.code, 'point': b}]}})
    # Measure through the entry module (src/check.py): runtime.model.spec_check renames the body there.
    from . import check as entry
    result = entry.run_measure(design, commands, out, getattr(part, 'design_name', 'hnta-nut'))
    faces = result[1]['faces'] if isinstance(result[1], dict) else result[1][0]['faces']
    return evaluate(part, result[0], faces, [plane_gap(r, axis) for r, axis in zip(result[2:], (1, 2))])
