"""Independent page 374 short-sleeve measurements; no design tables."""
import math
from runtime.check import Rows, run_measure, hole_cylinders
from .bushing import read

SHORT_MATERIALS = {row["key"]: row for row in read("short_materials")}


def groove_dimensions(reply, outside_radius):
    """Measure a symmetric concave meridian seam, without expected R or f.

    Only circular arcs in a single radial half-plane qualify. Native arc
    length must agree with the three sampled points. Missing or ambiguous
    seams leave a declared measurement GAP.
    """
    candidates = []
    if outside_radius is None:
        return None
    for edge in reply.get('edges', []):
        points = [edge.get(k) for k in ('start', 'mid', 'end')]
        if any(p is None for p in points):
            continue
        a, m, b = points
        radial = [math.hypot(p[1], p[2]) for p in points]
        if min(radial) <= 0:
            continue
        directions = [(p[1]/r, p[2]/r) for p, r in zip(points, radial)]
        if any(math.dist(directions[0], d) > 1e-7 for d in directions[1:]):
            continue
        half = abs(b[0]-a[0])/2
        sag = (radial[0]+radial[2])/2-radial[1]
        if half < 1e-7 or sag < 1e-7 or sag >= half:
            continue
        if abs(radial[0]-radial[2]) > 1e-6 or abs(m[0]-(a[0]+b[0])/2) > 1e-6:
            continue
        radius = (half*half+sag*sag)/(2*sag)
        angle = 4*math.atan2(sag, half)
        if abs(edge.get('length', -1)-radius*angle) > 1e-6:
            continue
        if abs(radial[0]-outside_radius) > 1e-6:
            continue
        candidates.append((radius, outside_radius-radial[1], m[0]))
    if not candidates:
        return None
    if any(math.dist(candidates[0], c) > 1e-6 for c in candidates[1:]):
        return None
    return candidates[0]


def check(part, design, out, measure=None):
    from .check import end_round_radii
    result = (measure or run_measure)(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': part.code}},
        {'command': 'model.edges', 'params': {'body': part.code}},
    ], out, part.design_name)
    rows = Rows()
    source = 'S2 p.374'
    spec = part.spec
    bodies = result[0].get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    bounds = bodies[0].get('bbox', {}) if bodies else {}
    lo, hi = bounds.get('min'), bounds.get('max')
    rows.num('first end axial datum', 0, lo[0] if lo else None, .005, source)
    for axis in (1, 2):
        rows.num('outside center ' + str(axis), 0,
                 (lo[axis]+hi[axis])/2 if lo and hi else None, .005, source)
    for axis, key in ((0, 'length'), (1, 'outer_d'), (2, 'outer_d')):
        nominal, minus = float(spec[key]), float(spec[key+'_minus'])
        rows.num(key+str(axis), nominal-minus/2,
                 hi[axis]-lo[axis] if lo and hi else None, minus/2, source,
                 'Printed unilateral tolerance; recipe uses the band midpoint.')
    faces = result[1]
    faces = faces['faces'] if isinstance(faces, dict) else faces[0]['faces']
    length = hi[0]-lo[0] if lo and hi else 0
    cylinders = []
    for cylinder in hole_cylinders(faces):
        axis, origin = cylinder['axis'], cylinder['origin']
        if abs(axis[0]) < 1e-12:
            continue
        if all(sum((origin[i]+(end-origin[0])/axis[0]*axis[i])**2
                   for i in (1, 2)) <= .005**2 for end in (0, length)):
            cylinders.append(cylinder['radius'])
    bore = 2*min(cylinders) if len(cylinders) >= 2 else None
    minus = float(spec['shaft_d_minus'])
    rows.num('shaft bore', float(spec['shaft_d'])-minus/2, bore, minus/2, source)
    radii = end_round_radii(result[2], length, (hi[1]-lo[1])/2 if lo and hi else None)
    for label, radius in zip(('first', 'last'), radii):
        if radius is None:
            rows.rows.append(('GAP', 'end_r '+label, spec['end_r'], '-', '', source,
                              'DECLARED GAP: Native meridian seam edge unavailable.'))
        else:
            rows.num('end_r '+label, float(spec['end_r']), radius, .005, source)
    groove = groove_dimensions(result[2], (hi[1]-lo[1])/2 if lo and hi else None)
    for index, key in enumerate(('printed_r', 'printed_f')):
        if groove is None:
            rows.rows.append(('GAP', key, spec[key], '-', '', source,
                              'DECLARED GAP: Native concave meridian seam unavailable or ambiguous.'))
        else:
            rows.num(key, float(spec[key]), groove[index], .005, source,
                     'Independent native circular seam measurement; no expected radius or depth used.')
    if groove is not None:
        rows.num('groove axial center', length/2, groove[2], .005, source,
                 'Centered groove layout in the page 374 drawing.')
    for key, reason in (
            ('mass_g', 'No cited density; rolling elements and seals omitted.'),
            ('eccentricity_max', 'Physical accuracy requires testing.'),
            ('ball_rows', 'Rolling elements omitted.'),
            ('dynamic_n', 'Load rating requires physical testing.'),
            ('static_n', 'Load rating requires physical testing.')):
        rows.rows.append(('GAP', key, spec[key], '-', '', source, 'DECLARED GAP: '+reason))
    for key, value in SHORT_MATERIALS[part.part_type].items():
        if key not in ('key', 'source', 'page', 'status'):
            rows.rows.append(('GAP', key, value, '-', '', source,
                              'DECLARED GAP: Material certification and operating limits '
                              'require physical evidence; not inferred from nominal geometry.'))
    return rows
