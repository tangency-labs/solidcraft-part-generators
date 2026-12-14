"""Independent page 374 short-sleeve measurements; no design tables."""
from runtime.check import Rows, run_measure, hole_cylinders


def check(part, design, out):
    from .check import end_round_radii
    result = run_measure(design, [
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
                 hi[axis]-lo[axis] if lo and hi else None, minus/2+1e-9, source,
                 'Printed unilateral tolerance; nominal recipe geometry.')
    faces = result[1]
    faces = faces['faces'] if isinstance(faces, dict) else faces[0]['faces']
    length = float(spec['length'])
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
    rows.num('shaft bore', float(spec['shaft_d'])-minus/2, bore, minus/2+1e-9, source)
    radii = end_round_radii(result[2], length, (hi[1]-lo[1])/2 if lo and hi else None)
    for label, radius in zip(('first', 'last'), radii):
        if radius is None:
            rows.rows.append(('GAP', 'end_r '+label, spec['end_r'], '-', '', source,
                              'DECLARED GAP: Native meridian seam edge unavailable.'))
        else:
            rows.num('end_r '+label, float(spec['end_r']), radius, .005, source)
    # The toroidal groove has no cylindrical root face. Do not substitute a
    # configuration value for a native measurement of R or f.
    for key, reason in (
            ('printed_r', 'Center groove arc measurement not implemented.'),
            ('printed_f', 'Center groove radial depth measurement not implemented.'),
            ('mass_g', 'No cited density; rolling elements and seals omitted.'),
            ('eccentricity_max', 'Physical accuracy requires testing.'),
            ('ball_rows', 'Rolling elements omitted.'),
            ('dynamic_n', 'Load rating requires physical testing.'),
            ('static_n', 'Load rating requires physical testing.')):
        rows.rows.append(('GAP', key, spec[key], '-', '', source, 'DECLARED GAP: '+reason))
    return rows
