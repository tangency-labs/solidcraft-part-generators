"""Measure a 6 series leaf spring, short or lock nut against its printed drawing. The flanks are scaled and are
never counted as checked."""
from runtime.check import Rows, hole_cylinders
from .hnt6 import LOCK
from .hnta_check import plane_gap

PRINTED = ('length', 'width', 'neck', 'thickness', 'shoulder')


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
    for key, actual in zip(('neck width across the neck sides', 'shoulder from the tip face'), distances):
        rows.num(key, s[key.split()[0]], actual, .005, src)
    lock = part.size in LOCK
    holes = sorted((h for h in hole_cylinders(faces) if abs(h['axis'][2]) > .999), key=lambda h: h['origin'][0])
    rows.eq('number of holes along Z', 2 if lock else 1, len(holes), src)
    complete = len(holes) == (2 if lock else 1) and lo and hi
    thread = holes[-1] if complete else None
    rows.num('nominal thread hole M'+str(part.m), part.m, 2*thread['radius'] if thread else None, .005, src)
    x = thread['origin'][0] if thread else None
    if lock:
        # Signed, from each end: the set screw hole is toward X = 0, so the mirror image fails.
        screw = holes[0] if complete else None
        far, at = float(part.spec['hole_far']), float(part.spec['screw_x'])
        rows.num('set screw hole M4', float(part.spec['screw_d']), 2*screw['radius'] if screw else None, .005, src)
        rows.num('X = 0 end to the set screw axis', at, screw['origin'][0]-lo[0] if screw else None, .005, src)
        rows.num('thread axis to the far end', far, hi[0]-x if thread else None, .005, src)
        rows.num('set screw axis on the nut center plane (Y)', 0, screw['origin'][1] if screw else None, .005,
                 src+'; centered in drawing')
    else:
        rows.num('X = 0 end to the thread axis', s['length']/2, x-lo[0] if thread else None, .005,
                 src+'; on the drawn center line')
    rows.num('thread axis on the nut center plane (Y)', 0, thread['origin'][1] if thread else None, .005,
             src+'; centered in drawing')

    # A nut turned over has the same bounding box, so the faces are told apart by where they look.
    def facing(z, up):
        return [f for f in faces if f.get('plane_normal') and f['plane_normal'][2]*up > .999999
                and abs(f['centroid'][2]-z) <= .005]
    rows.eq('tip face at Z = 0 looks away from the neck', True, bool(facing(0, -1)), src)
    rows.eq('neck face at Z = thickness looks toward +Z', True, bool(facing(s['thickness'], 1)), src)
    rows.eq('shoulder faces look toward the neck, one each side', 2,
            len({f['centroid'][1] > 0 for f in facing(s['shoulder'], 1)}), src)
    volume = bodies[0].get('volume_mm3') if bodies else None
    depth = (' The set screw hole depth is not printed and never checked: it is modeled through the nut, as the application '
             'section draws the screw coming out of the tip face.') if lock else ''
    rows.gap('side outline, never checked (volume shown, not an outline measurement)', 0, volume, src,
             'The tip face width and the flank height are scaled from the drawing: never checked. Corner rounds, the leaf '
             'spring, thread helices and the loose set screw are not modeled. No drawing-match claim.' + depth)
    return rows


def check(part, design, out):
    s = {k: float(part.spec[k]) for k in PRINTED}
    # Picked at X = 1, clear of both holes (nearest edge 1.5 mm from the end).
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
