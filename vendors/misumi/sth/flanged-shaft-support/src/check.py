"""Independent catalog specifications and measured SolidCraft cylinders."""
from runtime.check import Rows, run_measure, hole_cylinders
from math import isfinite

# Absolute measurement allowance in mm; does not change printed H7 limits.
BORE_MEASUREMENT_EPSILON = 1e-6

def set_screw_rows(part, faces):
    """Read radial cylinder walls, including their signed physical half rays.

    Axis origins alone cannot distinguish a tap on the opposite side of the
    shaft. Face centroids establish the side; projected axis lines establish
    station and intersection with the shaft axis. Split walls are deduplicated.
    """
    from math import sqrt, degrees, acos
    rows = Rows()
    source = part.spec['source']+' p.'+part.spec['page']
    long = part.type_spec['long_sleeve'] == 'true'
    at = float(part.spec['long_screw_at' if long else 'screw_at'])
    stations = 2 if long and int(part.size.rstrip('M')) >= 16 else 1
    holes = hole_cylinders([f for f in faces if f.get('cylinder') and
                            abs(f['cylinder']['axis'][0]) < .9])
    rows.eq('set-screw tap count', 2*stations, len(holes), source)
    measured = []
    for station in range(stations):
        pair = sorted(holes, key=lambda h: abs(h['origin'][0]-(station+1)*at))[:2]
        # Choose by angular family, not diameter or expected station.
        pair = sorted(pair, key=lambda h: h['axis'][1]*h['axis'][2])
        measured.append(pair)
        for side in range(2):
            h = pair[side] if len(pair) == 2 else None
            label = f'set-screw {station+1}.{side+1}'
            rows.num(label+' diameter M', float(part.spec['thread_d']),
                     2*h['radius'] if h else None, .005, source)
            rows.num(label+' station', (station+1)*at,
                     h['origin'][0] if h else None, .005, source)
            expected = [0, -1/sqrt(2), (1 if side == 0 else -1)/sqrt(2)]
            direction = None
            if h:
                matching = [f for f in faces if f.get('cylinder') and
                            len(hole_cylinders([f, {'cylinder':h}])) == 1]
                centroids = [f['centroid'] for f in matching if 'centroid' in f]
                if centroids:
                    sign = 1 if sum(sum(c[i]*h['axis'][i] for i in (1,2)) for c in centroids) > 0 else -1
                    direction = [sign*v for v in h['axis']]
            for i, coordinate in enumerate('XYZ'):
                rows.num(label+' direction '+coordinate, expected[i],
                         direction[i] if direction else None, 1e-6, source)
            rows.num(label+' radial axis offset', 0,
                     sqrt(sum(h['origin'][i]**2 for i in (1,2))) if h else None,
                     .005, source)
        angle = None
        if len(pair) == 2:
            dot = abs(sum(a*b for a,b in zip(pair[0]['axis'],pair[1]['axis'])))
            angle = degrees(acos(min(1, dot))) if isfinite(dot) else None
        rows.num('set-screw angular separation' if station == 0 else 'second set-screw angular separation',
                 90, angle, .0001, source)
    first = measured[0][0] if len(measured[0]) == 2 else None
    rows.num('set-screw axial station '+('l1' if long else 'l'), at,
             first['origin'][0] if first else None, .005, source)
    rows.num('set-screw thread M', float(part.spec['thread_d']),
             2*first['radius'] if first else None, .005, source)
    if stations == 2:
        second = measured[1][0] if len(measured[1]) == 2 else None
        rows.num('second set-screw axial station', 2*at,
                 second['origin'][0] if second else None, .005, source,
                 'Two successive l1 intervals end on the tap axes in the side view.')
        rows.num('set-screw axial station spacing l1', at,
                 second['origin'][0]-first['origin'][0] if first and second else None,
                 .005, source)
    return rows

def evaluate(part, measurement, faces, flange_thickness=None, square_width=None):
    r = Rows()
    s = part.spec
    source = 'S296 p.296' if part.thick else 'S294 p.294'
    bodies = measurement.get('bodies', [])
    r.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    box = bodies[0].get('bbox', {}) if bodies else {}
    lo, hi = box.get('min', [None]*3), box.get('max', [None]*3)
    long = part.type_spec['long_sleeve'] == 'true'
    for axis, name, expected in [(0,'length',float(s['long_length' if long else 'length'])), (1,'flange diameter Y',float(s['flange_d'])), (2,'flange diameter Z',float(s['flange_d']))]:
        actual = None if lo[axis] is None else hi[axis]-lo[axis]
        r.num(name, expected, actual, .005, source)
    # H is centered on the shaft axis in the printed front view. Spans alone
    # admit a translated flange with the right size but the wrong shaft fit.
    half_flange = float(s['flange_d'])/2
    for axis, label in ((1, 'Y'), (2, 'Z')):
        r.num('flange '+label+' minimum from shaft axis', -half_flange,
              lo[axis], .005, source,
              'Derived -H/2 from the printed centered flange envelope.')
        r.num('flange '+label+' maximum from shaft axis', half_flange,
              hi[axis], .005, source,
              'Derived H/2 from the printed centered flange envelope.')
    r.num('flange thickness T', float(s['flange_t']), flange_thickness, .005, source)
    # Locate the mounting face as well as checking the envelope size.
    r.num('mounting face X', 0, lo[0], .005, source)
    # Cylinder axes are normalized by hole_cylinders. A dot-product cutoff
    # of .999 admitted visibly tilted bores (about 2.56 degrees). Require
    # the transverse components to vanish within numerical precision.
    holes = [h for h in hole_cylinders(faces)
             if abs(h['axis'][1]) <= 1e-6 and abs(h['axis'][2]) <= 1e-6]
    central = [h for h in holes if abs(h['origin'][1])+abs(h['origin'][2]) < .005]
    central.sort(key=lambda h: h['radius'])
    expected_cylinders = 3
    bore = central[0] if len(central) == expected_cylinders else None
    sleeve = central[1] if len(central) == 3 else None
    flange = central[2] if len(central) == 3 else None
    # An envelope alone does not establish a circular flange. Check the
    # coaxial outer wall independently of the two bounding-box spans.
    r.num('flange cylindrical diameter H', float(s['flange_d']),
          2*flange['radius'] if flange else None, .005, source)
    sleeve_d = 2* sleeve['radius'] if sleeve else None
    wall = sleeve['radius']-bore['radius'] if sleeve and bore else None
    r.num('sleeve diameter D1', float(s['sleeve_d']), sleeve_d, .005, source)
    r.num('sleeve wall N', float(s['wall']), wall, .005, source)
    nominal = float(part.size.rstrip('M'))
    upper = nominal + float(s['bore_tol'])
    actual = 2*bore['radius'] if bore else None
    r.rows.append((actual is not None and isfinite(actual) and nominal - BORE_MEASUREMENT_EPSILON <= actual <= upper + BORE_MEASUREMENT_EPSILON,
                   'H7 bore nominal', f'{nominal:g}', '-' if actual is None else f'{actual:.4f}',
                   '+%s/0' % s['bore_tol'], source,
                   f'Printed H7 limits: {nominal:g} to {upper:g} mm, inclusive; measurement allowance {BORE_MEASUREMENT_EPSILON:g} mm.'))
    mounting = [h for h in holes if h not in central]
    r.eq('mounting hole count', 4, len(mounting), source)
    for i, (y,z) in enumerate([(1,0),(-1,0),(0,1),(0,-1)]):
        pitch = float(s['pitch'])
        found = [h for h in mounting if abs(h['origin'][1]-y*pitch/2)<.005 and abs(h['origin'][2]-z*pitch/2)<.005]
        if not part.thick or s['hole_d']:
            r.num('mounting hole '+str(i+1),part.mounting_d,2*found[0]['radius'] if len(found)==1 else None,.005,source)
        else:
            r.rows.append(('GAP', 'mounting hole '+str(i+1), '-', '-', '', source,
                           'Drawn 4-d1 holes (appearance, approximate): d1 is blank for thick sizes 10, 12, and 13.'))
    # Identify stations by direction, independently of the expected P radius.
    # Diameter matching above must not hide a misplaced center behind an
    # absent-diameter result. Each station also lies on a printed centerline.
    for index, (axis, sign) in enumerate(((1, 1), (1, -1), (2, 1), (2, -1)), 1):
        other = 3-axis
        candidates = [h for h in mounting
                      if all(isfinite(v) for v in h['origin'])
                      and sign*h['origin'][axis] > abs(h['origin'][other])]
        center = candidates[0]['origin'] if len(candidates) == 1 else None
        for coordinate, label in ((axis, 'radial'), (other, 'centerline')):
            expected = sign*float(s['pitch'])/2 if coordinate == axis else 0
            r.num(f'mounting hole {index} {label} coordinate', expected,
                  center[coordinate] if center else None, .005, source,
                  'Signed P/2 from printed opposing-hole pitch and shaft axis; '
                  'orthogonal coordinate is the printed pattern centerline.')
    for axis, label in ((1, 'mounting pitch Y P'), (2, 'mounting pitch Z P')):
        positions = [h['origin'][axis] for h in mounting]
        actual = max(positions)-min(positions) if len(positions) == 4 else None
        r.num(label, float(s['pitch']), actual, .005, source)
    if part.part_type.endswith('T'):
        r.rows.append(('GAP', 'mounting thread M1 detail', str(part.mounting_d), '-', '', source,
                       'DECLARED GAP: nominal mounting cylinders only; thread helices not modeled.'))
    if part.square:
        r.num('square flange width K', float(s['square_width']), square_width, .005, source)
    r.rows.extend(set_screw_rows(part, faces).rows)
    # These manufacturing requirements cannot be inferred from ideal CAD faces.
    for label, expected, reason in (
        ('bore surface roughness', '1.6', 'Surface texture is not represented by the solid.'),
        ('mounting face surface roughness', '1.6', 'Surface texture is not represented by the solid.'),
        ('general surface roughness', '6.3', 'Surface texture is not represented by the solid.'),
        ('bore perpendicularity diameter', '0.02', 'Manufacturing tolerance zone is not measured by the nominal model.'),
    ):
        r.rows.append(('GAP', label, expected, '-', '', source,
                       'DECLARED GAP: '+reason))
    # Catalog material and finish are ordering requirements, not properties
    # that can be established from nominal B-rep faces or reader metadata.
    for key in ('material', 'surface'):
        r.rows.append(('GAP', 'support '+key, part.type_spec[key], '-', '',
                       part.type_spec['source']+' p.'+part.type_spec['page'],
                       'DECLARED GAP: catalog ordering requirement; nominal geometry '
                       'does not verify material composition or surface treatment.'))
    if part.screws is not None:
        for key in ('thread_d', 'length', 'count', 'material', 'surface'):
            r.rows.append(('GAP', 'MB supplied screw '+key, str(part.screws[key]), '-', '',
                           'S297 p.297' if part.thick else 'S295 p.295', 'DECLARED GAP: supplied accessory is metadata only; screws not modeled.'))
    return r

def thickness_probe(part):
    """Opposite planar flange faces, midway between sleeve and flange rim.

    The diagonal avoids the four mounting holes on the coordinate axes.
    This is a face-distance measurement, not a subtraction of table values.
    """
    s = part.spec
    from math import sqrt
    diagonal = (float(s['sleeve_d']) + float(s['flange_d'])) / (4*sqrt(2))
    if part.square:
        diagonal = (float(s['sleeve_d']) + float(s['square_width'])) / (4*sqrt(2))
    return {'command': 'inspect.measure', 'params': {'items': [
        {'type': 'face', 'body': part.code, 'point': [x, diagonal, diagonal]}
        for x in (0, float(s['flange_t']))]}}


def square_probe(part, direction=1):
    """Measure opposing diagonal flats directly; printed width K is normal to them."""
    from math import sqrt
    if direction not in (-1, 1):
        raise ValueError("square flat direction must be -1 or 1")
    q = float(part.spec['square_width'])/(2*sqrt(2))
    return {'command': 'inspect.measure', 'params': {'items': [
        {'type': 'face', 'body': part.code,
         'point': [float(part.spec['flange_t'])/2, sign*q, direction*sign*q]}
        for sign in (-1, 1)]}}



def sleeve_end_probe(part):
    """Measure L/L1 on the annular sleeve end, independently of body bounds.

    The radial midpoint is strictly between the bore and sleeve walls. Both
    selected faces are normal to X; the mounting face is the datum at X=0.
    """
    nominal = float(part.size.rstrip('M'))
    radius = (nominal + float(part.spec['sleeve_d']))/4
    key = 'long_length' if part.type_spec['long_sleeve'] == 'true' else 'length'
    return {'command': 'inspect.measure', 'params': {'items': [
        {'type': 'face', 'body': part.code, 'point': [x, radius, 0]}
        for x in (0, float(part.spec[key]))]}}


def sleeve_end_rows(part, distance):
    """Missing end faces fail; never substitute the body's overall extent."""
    rows = Rows()
    long = part.type_spec['long_sleeve'] == 'true'
    key = 'long_length' if long else 'length'
    source = part.spec['source']+' p.'+part.spec['page']
    rows.num('sleeve end from mounting face '+('L1' if long else 'L'),
             float(part.spec[key]), distance, .005, source)
    return rows



def sleeve_projection_probe(part):
    """Measure the sleeve end from the flange shoulder (derived L-T/L1-T).

    The shoulder point lies outside the sleeve and inside the flange. A
    diagonal ray avoids mounting holes and remains inside square flats.
    """
    from math import sqrt
    s = part.spec
    rim = float(s['square_width'] if part.square else s['flange_d'])
    shoulder_radius = (float(s['sleeve_d']) + rim)/4
    q = shoulder_radius/sqrt(2)
    end_radius = (float(part.size.rstrip('M')) + float(s['sleeve_d']))/4
    key = 'long_length' if part.type_spec['long_sleeve'] == 'true' else 'length'
    return {'command': 'inspect.measure', 'params': {'items': [
        {'type': 'face', 'body': part.code,
         'point': [float(s['flange_t']), q, q]},
        {'type': 'face', 'body': part.code,
         'point': [float(s[key]), end_radius, 0]}]}}


def sleeve_projection_rows(part, distance):
    rows = Rows()
    long = part.type_spec['long_sleeve'] == 'true'
    key = 'long_length' if long else 'length'
    rows.num('sleeve projection '+('L1-T' if long else 'L-T'),
             float(part.spec[key])-float(part.spec['flange_t']), distance, .01,
             part.spec['source']+' p.'+part.spec['page'],
             'Derived from printed length and flange thickness; two 0.005 mm allowances.')
    return rows


def check(part, design, out):
    probes = [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': part.code}},
        thickness_probe(part)]
    if part.square:
        probes.append(square_probe(part))
    probes.append(sleeve_projection_probe(part))
    probes.append(sleeve_end_probe(part))
    if part.square:
        probes.append(square_probe(part, -1))
    result = run_measure(design, probes, out, 'sth-support')
    faces = result[1]['faces'] if isinstance(result[1], dict) else result[1][0]['faces']
    rows = evaluate(part, result[0], faces, result[2].get('distance_mm'),
                    result[3].get('distance_mm') if part.square else None)
    projection_index = 4 if part.square else 3
    rows.rows.extend(sleeve_projection_rows(part, result[projection_index].get('distance_mm')).rows)
    rows.rows.extend(sleeve_end_rows(part, result[projection_index+1].get('distance_mm')).rows)
    if part.square:
        rows.num('square flange width K Y-Z', float(part.spec['square_width']),
                 result[-1].get('distance_mm'), .005,
                 part.spec['source']+' p.'+part.spec['page'],
                 'Opposite flats in the second printed K direction.')
    return rows
