"""Independent envelope, bore and groove-root checks; remaining gaps are explicit."""
import math
from runtime.check import Rows, run_measure, hole_cylinders
def check(part, design, out):
    commands = [{'command':'inspect.measure','params':{}},
                {'command':'model.faces','params':{'body':part.code}}]
    result = run_measure(design, commands, out, part.design_name)
    measurement, faces = result
    faces = faces['faces'] if isinstance(faces, dict) else faces[0]['faces']
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, 'S1 p.375')
    body = bodies[0] if bodies else {}
    bounds = body.get('bbox', {})
    lo, hi = bounds.get('min'), bounds.get('max')
    for axis, key in ((0,'length'),(1,'outer_d'),(2,'outer_d')):
        rows.num(key+str(axis), float(part.spec[key]), hi[axis]-lo[axis] if lo and hi else None, .005, 'S1 p.375')
    # The helper groups cylindrical surfaces, including the outside of the sleeve.
    # Select the innermost coaxial wall without using the expected shaft diameter.
    cylinders = [h for h in hole_cylinders(faces)
                 if abs(h['axis'][0]) > .999
                 and math.hypot(h['origin'][1], h['origin'][2]) < .005]
    radii = sorted(h['radius'] for h in cylinders)
    bore = 2*radii[0] if len(radii) >= 2 else None
    rows.num('shaft bore', float(part.spec['shaft_d']), bore, .005, 'S1 p.375')
    if float(part.spec['groove_w']):
        # Root diameter is the intermediate coaxial cylinder, independent of
        # the expected root value. Width and spacing still need axial sections.
        root_d = 2*radii[1] if len(radii) == 3 else None
        rows.num('groove_d', float(part.spec['groove_d']), root_d, .005, 'S1 p.375')
    for key in ('groove_span','groove_w','end_r','mass_g'):
        if key.startswith('groove_') and float(part.spec['groove_w']) == 0:
            continue  # Catalog dash: absent, not a printed zero dimension.
        # No independent measurement exists for these dimensions. Rows.gap treats
        # None as a failed measurement, so record an explicit declaration rather
        # than substituting volume (mm3) for a length (mm) or mass (g).
        rows.rows.append(('GAP', key, f"{float(part.spec[key]):.4g}", '-', '',
                          'S1 p.375', 'DECLARED GAP: axial groove measurement or end round unavailable; mass has no sourced density.'))
    return rows
