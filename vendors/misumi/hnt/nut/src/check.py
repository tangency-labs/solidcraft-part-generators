"""Measure printed requirements independently of the design tables."""
from runtime.check import Rows, run_measure, hole_cylinders
from .nut import SIZES
from .hnta_check import plane_gap

SPEC = {s: {k: float(r[k]) for k in ('length', 'width', 'neck', 'thickness', 'shoulder')}
        for s, r in SIZES.items()}


def evaluate(part, measurement, faces, distances):
    rows = Rows()
    s = SPEC[part.size]
    src = part.spec['source']+' 2019 US p.'+part.spec['page']
    bodies = measurement.get('bodies', [])
    rows.eq('one closed nut', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    bounds = bodies[0].get('bbox', {}) if bodies else {}
    lo, hi = bounds.get('min'), bounds.get('max')
    for axis, key in enumerate(('length', 'width', 'thickness')):
        rows.num(key, s[key], hi[axis]-lo[axis] if lo and hi else None, .005, src)
    for key, actual in zip(('neck', 'shoulder'), distances):
        rows.num(key, s[key], actual, .005, src)
    holes = [h for h in hole_cylinders(faces) if abs(h['axis'][2]) > .999]
    hole = holes[0] if len(holes) == 1 else None
    rows.num('nominal thread hole M'+str(part.m), part.m, 2*hole['radius'] if hole else None, .005, src)
    for axis, expected in [(0, s['length']/2), (1, 0)]:
        rows.num('hole center '+str(axis), expected, hole['origin'][axis] if hole else None, .005, src+'; centered in drawing')
    # Absence of a published mass is a note, never a numerical pass or invented spec.
    volume = bodies[0].get('volume_mm3') if bodies else None
    rows.gap('side outline (volume shown, not an outline measurement)', 0, volume, src, 'Side artwork conflicts with printed dimensions. Drawn-only rounds and flanks require review; no tuned values or drawing-match claim.')
    return rows


def check(part, design, out):
    kind = getattr(part, 'kind', None)
    if kind == 'hntu':
        from .hntu_check import check as spring_check
        return spring_check(part, design, out)
    if kind == 'hnt6':
        from .hnt6_check import check as six_check
        return six_check(part, design, out)
    if kind == 'hntp':
        from .hntp_check import check as post_check
        return post_check(part, design, out)
    if kind in ('hnst', 'shnte'):
        from .stopper_check import check as stopper_check
        return stopper_check(part, design, out)
    if kind == 'hntasn':
        from .hnta_check import check as hnta_check
        return hnta_check(part, design, out)
    if part.part_type.startswith(('HNTA', 'PACK-HNTA')):
        from .hnta_check import check as hnta_check
        return hnta_check(part, design, out)
    s = SPEC[part.size]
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
    result = run_measure(design, commands, out, 'hnt-nut')
    faces = result[1]['faces'] if isinstance(result[1], dict) else result[1][0]['faces']
    return evaluate(part, result[0], faces, [plane_gap(r, axis) for r, axis in zip(result[2:], (1, 2))])
