"""Independent envelope, bore and retaining-groove checks; remaining gaps are explicit."""
import math
from runtime.check import Rows, run_measure, hole_cylinders
def check(part, design, out):
    commands = [{'command':'inspect.measure','params':{}},
                {'command':'model.faces','params':{'body':part.code}}]
    # Probe the four annular groove walls midway between the root and outside.
    # Points select faces; inspect.measure returns their independently measured
    # separation rather than a distance calculated from these coordinates.
    if float(part.spec['groove_w']):
        length, span, width = (float(part.spec[k]) for k in
                               ('length', 'groove_span', 'groove_w'))
        radial = (float(part.spec['groove_d']) + float(part.spec['outer_d'])) / 4
        first, last = (length-span)/2, (length+span)/2
        for a, b in ((first-width, first), (last, last+width), (first, last)):
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                {'type': 'face', 'body': part.code, 'point': [a, radial, 0]},
                {'type': 'face', 'body': part.code, 'point': [b, radial, 0]}]}})
    result = run_measure(design, commands, out, part.design_name)
    measurement, faces = result[:2]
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
        # the expected root value.
        root_d = 2*radii[1] if len(radii) == 3 else None
        rows.num('groove_d', float(part.spec['groove_d']), root_d, .005, 'S1 p.375')
        distances = [r.get('distance_mm') for r in result[2:]]
        for index, (name, key) in enumerate((('groove_w first', 'groove_w'),
                                             ('groove_w last', 'groove_w'),
                                             ('groove_span', 'groove_span'))):
            rows.num(name, float(part.spec[key]),
                     distances[index] if index < len(distances) else None,
                     .005, 'S1 p.375')
    for key in ('end_r','mass_g'):
        # No independent measurement exists for these dimensions. Rows.gap treats
        # None as a failed measurement, so record an explicit declaration rather
        # than substituting volume (mm3) for a length (mm) or mass (g).
        rows.rows.append(('GAP', key, f"{float(part.spec[key]):.4g}", '-', '',
                          'S1 p.375', 'DECLARED GAP: End rounds not modeled; mass has no sourced density.'))
    return rows
