"""Independent page 376 compact sleeve checks; no design tables are read."""
import math
from runtime.check import Rows, run_measure, hole_cylinders

def dimension(rows, part, name, key, actual):
    nominal = float(part.spec[key])
    minus = float(part.spec.get(key + '_minus') or 0)
    rows.num(name, nominal-minus/2, actual, minus/2+1e-9 if minus else .005, 'S3 p.376',
             f'Printed nominal {nominal:g}; deviations -{minus:g}/+0 mm')

def sleeve_volume(spec):
    outside, bore, length, width, root, chamfer = (float(spec[k]) for k in
        ('outer_d', 'shaft_d', 'length', 'groove_w', 'groove_d', 'end_c'))
    volume = math.pi/4*(outside**2-bore**2)*length
    volume -= math.pi/4*(outside**2-root**2)*2*width
    # Two triangular corners revolved about X (Pappus's centroid theorem).
    return volume - 2*math.pi*chamfer**2*(outside/2-chamfer/3)

def check(part, design, out):
    commands = [{'command':'inspect.measure','params':{}},
                {'command':'model.faces','params':{'body':part.code}},
                {'command':'model.edges','params':{'body':part.code}}]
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
        # Select inside the chamfered end rim, not the former sharp corner.
        end_probe = (float(part.spec['shaft_d'])/2 +
                     float(part.spec['outer_d'])/2-float(part.spec['end_c']))/2
        # An end-annulus point outside the bore selects the first end face.
        # Width and spacing alone do not locate the pair along the sleeve.
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': part.code, 'point': [0, end_probe, 0]},
            {'type': 'face', 'body': part.code, 'point': [first-width, radial, 0]}]}})
    result = run_measure(design, commands, out, part.design_name)
    measurement, faces = result[:2]
    faces = faces['faces'] if isinstance(faces, dict) else faces[0]['faces']
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, 'S3 p.376')
    body = bodies[0] if bodies else {}
    bounds = body.get('bbox', {})
    lo, hi = bounds.get('min'), bounds.get('max')
    # Length alone permits an otherwise correct sleeve translated along X.
    # The proof section and face probes require the first end at X=0.
    rows.num('first end axial datum', 0, lo[0] if lo else None,
             .005, 'S3 p.376', 'Recipe datum for the catalog length and groove probes')
    # An envelope can have the right diameter while its center is displaced
    # from the shaft datum. Check both transverse centers independently of
    # the cylindrical-face selection used to measure the bore.
    for axis, label in ((1, 'Y'), (2, 'Z')):
        center = (lo[axis] + hi[axis])/2 if lo and hi else None
        rows.num('outside center ' + label, 0, center, .005, 'S3 p.376',
                 'Nominal sleeve datum; physical eccentricity remains a declared GAP.')
    rows.num('simplified sleeve volume', sleeve_volume(part.spec),
             body.get('volume_mm3'), .002, 'S3 p.376',
             'Exact annular sleeve less two retaining grooves and outer end chamfers; excludes '
             'seals and rolling elements. Geometry consistency only; not a mass check.')
    for axis, key in ((0,'length'),(1,'outer_d'),(2,'outer_d')):
        dimension(rows, part, key+str(axis), key, hi[axis]-lo[axis] if lo and hi else None)
    # The helper groups cylindrical surfaces, including the outside of the sleeve.
    # Select the innermost coaxial wall without using the expected shaft diameter.
    # Test each cylinder's axis at both end planes. An X component near one
    # alone admits a tilted bore (up to 2.56 degrees at the old .999 cutoff).
    # The .005 mm allowance is a numerical datum check for this nominal recipe,
    # not a claim to certify the catalog's physical bearing eccentricity.
    length = float(part.spec['length'])
    def on_sleeve_axis(cylinder):
        axis, origin = cylinder['axis'], cylinder['origin']
        if abs(axis[0]) < 1e-12:
            return False
        for end in (0, length):
            travel = (end-origin[0])/axis[0]
            offset = math.hypot(origin[1]+travel*axis[1],
                                origin[2]+travel*axis[2])
            if offset > .005:
                return False
        return True

    cylinders = [h for h in hole_cylinders(faces) if on_sleeve_axis(h)]
    radii = sorted(h['radius'] for h in cylinders)
    bore = 2*radii[0] if len(radii) >= 2 else None
    dimension(rows, part, 'shaft bore', 'shaft_d', bore)
    if float(part.spec['groove_w']):
        # Root diameter is the intermediate coaxial cylinder, independent of
        # the expected root value.
        root_d = 2*radii[1] if len(radii) == 3 else None
        rows.num('groove_d', float(part.spec['groove_d']), root_d, .005, 'S3 p.376')
        distances = [r.get('distance_mm') for r in result[3:]]
        for index, (name, key) in enumerate((('groove_w first', 'groove_w'),
                                             ('groove_w last', 'groove_w'),
                                             ('groove_span', 'groove_span'))):
            dimension(rows, part, name, key,
                      distances[index] if index < len(distances) else None)
        expected_land = (float(part.spec['length']) - float(part.spec['groove_span']))/2 - float(part.spec['groove_w'])
        rows.num('groove_first_end_land', expected_land,
                 distances[3] if len(distances) > 3 else None, .005, 'S3 p.376',
                 'Nominal layout consistency: centered groove pair gives (L-B)/2-W; '
                 'derived from printed dimensions, not an additional catalog tolerance.')
    for key, reason in (
        ('end_c', 'End chamfer seam measurement pending; no radius is substituted.'),
        ('mass_g', 'No cited density; rolling elements and seals omitted.'),
        ('dynamic_n', 'Requires physical testing.'),
        ('static_n', 'Requires physical testing.'),
        ('static_moment_nm', 'Requires physical testing.'),
        ('eccentricity_max', 'Physical bearing accuracy requires testing.'),
        ('ball_rows', 'Rolling elements omitted.')):
        if part.spec.get(key):
            rows.rows.append(('GAP', key, part.spec[key], '-', '', 'S3 p.376',
                              'DECLARED GAP: ' + reason))
    return rows
