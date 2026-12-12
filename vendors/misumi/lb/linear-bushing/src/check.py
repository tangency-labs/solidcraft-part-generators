"""Independent envelope and bore checks; omitted details are explicit gaps."""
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
    holes = [h for h in hole_cylinders(faces) if abs(h['axis'][0]) > .999]
    rows.num('shaft bore', float(part.spec['shaft_d']), 2*holes[0]['radius'] if len(holes)==1 else None, .005, 'S1 p.375')
    for key in ('groove_span','groove_w','groove_d','end_r','mass_g'):
        rows.gap(key, float(part.spec[key]), body.get('volume_mm3'), 'S1 p.375',
                 'Draft envelope only: grooves, end rounds, balls and retainer not modelled; no sourced density for a mass comparison.')
    return rows
