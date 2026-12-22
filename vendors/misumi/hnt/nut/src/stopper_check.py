"""Spec checks of the HNST stoppers and the SHNTE stopper-integrated nuts. Printed numbers come from the part's own data row,
never from the design's tables. Faces are measured as the separation along their normal (hnta_check.plane_gap), through the
entry module (src/check.py) so that the inserted body is found under its renamed name."""
from runtime.check import Rows, hole_cylinders
from . import shnte
from .hnta_check import plane_gap


def _bbox(measurement):
    bodies = measurement.get('bodies', [])
    bounds = bodies[0].get('bbox', {}) if bodies else {}
    lo, hi = bounds.get('min'), bounds.get('max')
    ok = bool(bodies) and all(b.get('closed') for b in bodies)
    return bodies, (lo, hi), ok


def _face(part, point):
    return {'type': 'face', 'body': part.code, 'point': point}


def hnst_probes(part):
    """Pairs of inner wall faces of the opening: X faces (axis 0) and Y faces (axis 1), at mid thickness."""
    s = {k: float(part.spec[k]) for k in ('open_length', 'open_width', 'thickness')}
    z = s['thickness']/2
    return s, [([-s['open_length']/2, 0, z], [s['open_length']/2, 0, z]),
               ([0, -s['open_width']/2, z], [0, s['open_width']/2, z])]


def evaluate_hnst(part, measurement, gaps):
    rows = Rows()
    s = {k: float(part.spec[k]) for k in ('frame_length', 'frame_width', 'open_length', 'open_width', 'thickness')}
    src = part.spec['source']+' 2019 US p.'+part.spec['page']
    bodies, (lo, hi), ok = _bbox(measurement)
    rows.eq('one closed stopper', 1, len(bodies) if ok else 0, src)
    for axis, key, printed in ((0, 'frame length', 'frame_length'), (1, 'frame width', 'frame_width'), (2, 'thickness', 'thickness')):
        rows.num(key, s[printed], hi[axis]-lo[axis] if lo and hi else None, .005, src)
    for key, actual in zip(('opening length', 'opening width'), gaps):
        rows.num(key, s['open_length' if 'length' in key else 'open_width'], actual, .005, src)
    rows.gap('outer corner rounds, clip tabs and the bowed side (drawn-only, not dimensioned)', 0, bodies[0].get('volume_mm3') if bodies else None, src,
             'The page labels five sizes only. Corner rounds are drawn-only (data/hnst-outline.csv); tabs, notches and the bow of the side view are not modeled. No mass is printed.')
    return rows


def check_hnst(part, design, out):
    from . import check as entry
    _, pairs = hnst_probes(part)
    commands = [{'command': 'inspect.measure', 'params': {}}]
    for a, b in pairs:
        commands.append({'command': 'inspect.measure', 'params': {'items': [_face(part, a), _face(part, b)]}})
    result = entry.run_measure(design, commands, out, part.design_name)
    return evaluate_hnst(part, result[0], [plane_gap(r, axis) for r, axis in zip(result[1:], (0, 1))])


def shnte_probes(part):
    s = {k: float(part.spec[k]) for k in ('length', 'width', 'neck', 'thickness', 'shoulder', 'frame_length', 'frame_width')}
    mid_neck = (s['shoulder']+s['thickness'])/2
    return s, [([0, 1, mid_neck], [s['length'], 1, mid_neck]),                                   # nut length: neck end faces
               ([1, -s['neck']/2, mid_neck], [1, s['neck']/2, mid_neck]),                        # neck
               ([1, 0, 0], [1, (s['neck']+s['width'])/4, s['shoulder']])]                        # shoulder: back to shoulder plane


def evaluate_shnte(part, measurement, faces, gaps):
    rows = Rows()
    s = {k: float(part.spec[k]) for k in ('length', 'width', 'neck', 'thickness', 'shoulder', 'frame_length', 'frame_width')}
    src = part.spec['source']+' 2019 US p.'+part.spec['page']
    bodies, (lo, hi), ok = _bbox(measurement)
    rows.eq('one closed nut', 1, len(bodies) if ok else 0, src)
    for axis, key, printed in ((0, 'stopper length', 'frame_length'), (1, 'stopper width', 'frame_width'), (2, 'thickness', 'thickness')):
        rows.num(key, s[printed], hi[axis]-lo[axis] if lo and hi else None, .005, src)
    for key, actual in zip(('length', 'neck', 'shoulder'), gaps):
        rows.num(key, s[key], actual, .005, src)
    holes = [h for h in hole_cylinders(faces) if abs(h['axis'][2]) > .999]
    hole = holes[0] if len(holes) == 1 else None
    rows.num('nominal thread hole M'+str(part.m), part.m, 2*hole['radius'] if hole else None, .005, src)
    for axis, expected in [(0, s['length']/2), (1, 0)]:
        rows.num('hole center '+str(axis), expected, hole['origin'][axis] if hole else None, .005, src+'; centered in drawing')
    back = shnte.OUTLINE[(part.size, 'back_round')]
    rounds = [h for h in hole_cylinders(faces) if abs(h['axis'][0]) > .999 and h['origin'][2] < s['thickness']/2]        # the two lower long edges
    for side, sign in (('left', -1), ('right', 1)):
        got = [h['radius'] for h in rounds if sign*h['origin'][1] > 0]
        rows.num('back round, '+side, back, got[0] if len(got) == 1 else None, .005, src, 'measured from the drawing, not printed (data/shnte-outline.csv)')
    volume = bodies[0].get('volume_mm3') if bodies else None
    rows.gap('nut width '+format(s['width'], 'g')+' (fused into the stopper)', s['width'], volume, src,
             'The printed width is the plateau the stopper surrounds; the stopper fuses to it, so no face of that width is left to measure. No tuned value.')
    rows.gap('stopper thickness and side outline (drawn-only)', 0, volume, src,
             'The page prints no stopper thickness; it is drawn from crest_z to the printed shoulder (data/shnte-outline.csv). Flank and rounds are drawn-only; no drawing-match claim. No mass is printed.')
    return rows


def check_shnte(part, design, out):
    from . import check as entry
    _, pairs = shnte_probes(part)
    commands = [{'command': 'inspect.measure', 'params': {}}, {'command': 'model.faces', 'params': {'body': part.code}}]
    for a, b in pairs:
        commands.append({'command': 'inspect.measure', 'params': {'items': [_face(part, a), _face(part, b)]}})
    result = entry.run_measure(design, commands, out, part.design_name)
    faces = result[1]['faces'] if isinstance(result[1], dict) else result[1][0]['faces']
    return evaluate_shnte(part, result[0], faces, [plane_gap(r, axis) for r, axis in zip(result[2:], (0, 1, 2))])


def check(part, design, out):
    return check_hnst(part, design, out) if part.kind == 'hnst' else check_shnte(part, design, out)
