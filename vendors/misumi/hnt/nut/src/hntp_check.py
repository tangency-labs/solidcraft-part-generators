"""Measure an HNTP part against its printed row. The flanks are scaled from the drawing and are never counted as checked."""
from runtime.check import Rows, hole_cylinders
from .hnta_check import plane_gap

PRINTED = ('length', 'width', 'neck', 'thickness', 'shoulder', 'hole_x')


def evaluate(part, measurement, faces, distances):
    rows = Rows()
    s = {k: float(part.spec[k]) for k in PRINTED}
    src = part.spec['source']+' 2019 US p.'+part.spec['page']
    bodies = measurement.get('bodies', [])
    rows.eq('one closed nut', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    bounds = bodies[0].get('bbox', {}) if bodies else {}
    lo, hi = bounds.get('min'), bounds.get('max')
    for axis, key in enumerate(('length', 'width', 'thickness')):
        rows.num(key, s[key], hi[axis]-lo[axis] if lo and hi else None, .005, src)
    for key, actual in zip(('neck', 'shoulder'), distances):
        rows.num(key+(' A across the neck sides' if key == 'neck' else ' E from the tip face to the shoulder'), s[key], actual, .005, src)
    holes = [h for h in hole_cylinders(faces) if abs(h['axis'][2]) > .999]
    hole = holes[0] if len(holes) == 1 else None
    rows.num('nominal thread hole M'+str(part.m), part.m, 2*hole['radius'] if hole else None, .005, src)
    # Signed, from each end: the mirror image (L1 from the other end) fails both rows.
    x = hole['origin'][0] if hole else None
    rows.num('L1 from the X = 0 end to the thread axis', s['hole_x'], x-lo[0] if x is not None and lo else None, .005, src)
    rows.num('thread axis to the far end (L - L1)', s['length']-s['hole_x'], hi[0]-x if x is not None and hi else None, .005, src)
    rows.num('thread axis on the nut center plane (Y)', 0, hole['origin'][1] if hole else None, .005, src+'; centered in drawing')
    # A part turned over has the same bounding box, so the faces are told apart by where they look: the tip face (ball side)
    # at Z = 0 looks away from the neck, both shoulders at Z = E and the neck face at Z = T look toward it.
    def facing(z, up):
        return [f for f in faces if f.get('plane_normal') and f['plane_normal'][2]*up > .999999
                and abs(f['centroid'][2]-z) <= .005]
    rows.eq('tip face at Z = 0 looks away from the neck', True, bool(facing(0, -1)), src)
    rows.eq('neck face at Z = T looks toward +Z', True, bool(facing(s['thickness'], 1)), src)
    rows.eq('shoulder faces at Z = E look toward the neck, one each side', 2,
            len({f['centroid'][1] > 0 for f in facing(s['shoulder'], 1)}), src)
    volume = bodies[0].get('volume_mm3') if bodies else None
    rows.gap('side outline, never checked (volume shown, not an outline measurement)', 0, volume, src,
             'The tip face width and the flank height are scaled from the drawing: never checked. Small drawn detents, ball, spring '
             'and their recess are not modeled. No drawing-match claim.')
    return rows


def check(part, design, out):
    s = {k: float(part.spec[k]) for k in PRINTED}
    # Picked at X = 1, clear of the thread hole (nearest edge at L1 - M/2 = 2 mm or more).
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
    result = entry.run_measure(design, commands, out, part.design_name)
    faces = result[1]['faces'] if isinstance(result[1], dict) else result[1][0]['faces']
    return evaluate(part, result[0], faces, [plane_gap(r, axis) for r, axis in zip(result[2:], (1, 2))])
