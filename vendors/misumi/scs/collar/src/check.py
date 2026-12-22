"""Independent p.332, p.334 and p.337 catalog requirements.

Observations are measured lengths in mm, keyed by printed label. This module
never reads recipe parameters or design tables. SolidCraft measurement
adapters cover the envelope, bore and identifiable cylinder patterns;
planar probes measure slit walls, relief ends, steps and screw seats.
"""
from runtime.check import GAP, Rows, run_measure
from .catalog import _rows, slit_selection


def _length_row(rows, label, low, high, observations, source):
    """An unavailable or ambiguous modeled-feature probe fails."""
    basis = ('Derived from printed P and centered mounting pattern; bounds '
             if label.startswith('mounting offset ') else
             'Printed d2 is the width of a seat open to the outside; bounds '
             if label.startswith('d2 seat ') else
             'Signed: below the bore axis as drawn, a screw above it is negative. Printed bounds '
             if label == 'X' else 'Printed bounds ')
    note = basis + str(low) + ' to ' + str(high) + ' mm'
    actual = observations.get(label)
    rows.num(label, (low + high) / 2, actual,
             (high - low) / 2 + 1e-7, source,
             note + ('; missing or ambiguous measurement' if actual is None else ''))


def add_modeled_bounds(spec, bounds, common, family):
    bore = float(spec['D'])
    if common:
        key = 'chamfer_small' if bore <= 25 else ('chamfer_medium' if bore <= 60 and 'chamfer_medium' in common else 'chamfer_large')
        c = common[key]
    else:
        c = next(float(r['value']) for r in _rows(family + '-common')
                 if r['key'] == 'chamfer' and _applies_to_bore(r['applies'], bore))
    for station in chamfer_stations(family):
        for leg in ('radial', 'axial'):
            bounds['chamfer ' + station + ' ' + leg] = (c, c)
    for station in ((' negative', ' positive') if family == 'split-standard' else ('',)):
        bounds['M clamp thread' + station] = (float(spec['M'][1:]),) * 2


def chamfer_stations(family):
    stations = ['outer bottom', 'outer top', 'bore bottom', 'bore top']
    if family == 'split-standard':
        return [s + ' ' + side for s in stations for side in ('negative', 'positive')]
    return stations


def requirements(code):
    """Return printed bounds, not an assumed nominal manufacturing tolerance."""
    spec = slit_selection(code)
    common = {r['key']: float(r['value']) for r in _rows('slit-standard-common')}
    bounds = {}
    for label in ('D', 'B', 'D1', 'd', 'R', 'W', 'X', 'Y', 'Z'):
        values = [float(v) for v in spec[label].split(':')]
        low, high = min(values), max(values)
        if label == 'D':
            low += common['bore_lower_deviation']
            high += common['bore_upper_deviation']
        elif label in ('B', 'D1'):
            tolerance = common['width_tolerance' if label == 'B' else 'outer_diameter_tolerance']
            low -= tolerance
            high += tolerance
        bounds[label] = (low, high)
    bounds['screw axial position'] = (float(spec['B']) * common['screw_axial_position'],) * 2
    bounds['counterbore diameter'] = (float(spec['R']) * common['counterbore_diameter'],) * 2
    add_modeled_bounds(spec, bounds, common, "slit")
    return spec, bounds, common


def evaluate(code, observations):
    """Check printed bounds; missing or ambiguous modeled dimensions fail.

    Numerical comparison allowance is 1e-7 mm, not a catalog tolerance.
    Manufacturing annotations and omitted accessories remain explicit GAPs.
    """
    spec, bounds, common = requirements(code)
    source = spec['source'] + ' ' + spec['page']
    rows = Rows()
    for label, (low, high) in bounds.items():
        _length_row(rows, label, low, high, observations, source)
    rows.rows.append((GAP, 'perpendicularity', str(common['perpendicularity']),
                      '-', '', source,
                      'DECLARED GAP: Datum-based perpendicularity measurement is not implemented.'))
    # Accessory quantities and surface finish are independent printed requirements.
    # Their absence must stay visible even when every length is measurable.
    evidence = {r['key']: r for r in _rows('slit-standard-common')}
    for key, label, reason in (
        ('screw_count', 'included clamp screw count', 'Included screws are not modeled.'),
        ('surface_roughness', 'surface roughness, marked faces',
         'Surface roughness measurement is not implemented.'),
        ('general_surface_roughness', 'surface roughness, unmarked faces',
         'Surface roughness measurement is not implemented.'),
    ):
        row = evidence[key]
        rows.rows.append((GAP, label, row['value'] + ' ' + row['unit'], '-', '',
                          row['source'] + ' ' + row['page'], 'DECLARED GAP: ' + reason))
    return rows


def mounting_requirements(code, family):
    """Independent p.334/p.337 limits for cylinder and envelope measurements.

    This selects source evidence independently of the family recipes.
    A caller must explicitly choose the family; selection never falls back
    after an availability or source-conflict refusal.
    """
    from .catalog import split_selection, counterbored_selection
    selectors = {'split-standard': split_selection, 'counterbored': counterbored_selection}
    if family not in selectors:
        raise ValueError('requirements family must be split-standard or counterbored')
    spec = selectors[family](code)
    common = {r['key']: float(r['value']) for r in _rows(family + '-common')}
    labels = ['D', 'B', 'D1', 'd', 'R', 'W', 'X', 'Y']
    if family == 'counterbored':
        labels += (['Z'] if spec['holes'] == '2' else []) + ['P', 'd1', 'd2', 't']
    bounds = {}
    for label in labels:
        values = [float(v) for v in spec[label].split(':')]
        low, high = min(values), max(values)
        if label == 'D':
            low += common['bore_lower_deviation']
            high += common['bore_upper_deviation']
        elif label in ('B', 'D1'):
            tolerance = common['width_tolerance' if label == 'B' else 'outer_diameter_tolerance']
            low -= tolerance
            high += tolerance
        bounds[label] = (low, high)
    if family == 'counterbored':
        # Derived from P and the centered mounting pattern in the cited view.
        bounds['mounting offset left'] = (float(spec['P']) / 2,) * 2
        bounds['mounting offset right'] = bounds['mounting offset left']
        for label in ('d1', 'd2', 't'):
            interval = bounds.pop(label)
            for side in ('left', 'right'):
                bounds[label + ' ' + side] = interval
    bounds['screw axial position'] = (float(spec['B']) * common['screw_axial_position'],) * 2
    factor = common['counterbore_diameter' if family == 'split-standard'
                    else 'screw_counterbore_diameter']
    bounds['counterbore diameter'] = (float(spec['R']) * factor,) * 2
    if family == 'counterbored' and spec['holes'] == '3':
        for label in ('d1', 'd2', 't'):
            bounds[label + ' top'] = bounds[label + ' left']
    if family == 'counterbored':
        # p.337 draws every screw seat as a U: d2 is the distance between its
        # straight walls, and the seat keeps that width out through D1.
        for side in ('left', 'right') + (('top',) if spec['holes'] == '3' else ()):
            for label in ('d2 seat walls ', 'd2 seat mouth '):
                bounds[label + side] = bounds['d2 ' + side]
    if family == 'counterbored' and spec['holes'] == '3':
        bounds['third hole offset'] = (float(spec['P']) * common['third_hole_offset'],) * 2
    if family == 'split-standard':
        for label in ('d', 'R', 'X', 'Y', 'screw axial position', 'counterbore diameter'):
            interval = bounds.pop(label)
            for station in ('negative', 'positive'):
                bounds[label + ' ' + station] = interval
    add_modeled_bounds(spec, bounds, common, family)
    return spec, bounds, common


def evaluate_mounting(code, family, observations):
    """Evaluate supplied observations, never claim an inserted model passed.

    Clamp threads use nominal major-diameter cylinders; chamfer legs are independent.
    Included screws are accessories, not assumed modeled body geometry.
    """
    spec, bounds, common = mounting_requirements(code, family)
    source = spec['source'] + ' ' + spec['page']
    rows = Rows()
    for label, (low, high) in bounds.items():
        _length_row(rows, label, low, high, observations, source)
    if family == 'counterbored' and spec['holes'] == '3':
        rows.rows.append((GAP, 'Z', '-', '-', '', source,
                          'DECLARED GAP: The drawing dimensions Z only on the 2-Hole Type.'))
    evidence = {r['key']: r for r in _rows(family + '-common')}
    for key, label, reason in (
        ('screw_count', 'included clamp screw count', 'Included screws are not modeled.'),
        ('surface_roughness', 'surface roughness, marked faces',
         'Surface roughness measurement is not implemented.'),
        ('general_surface_roughness', 'surface roughness, unmarked faces',
         'Surface roughness measurement is not implemented.'),
    ):
        row = evidence[key]
        rows.rows.append((GAP, label, row['value'] + ' ' + row['unit'], '-', '',
                          row['source'] + ' ' + row['page'], 'DECLARED GAP: ' + reason))
    return rows


def remaining_requirements(code, family):
    """Independent printed lengths for p.338 and p.347.

    Both shoulder lengths remain source requirements; only the selected width
    is an overall envelope measurement. No recipe table supplies these bounds.
    """
    from .catalog import through_selection, shoulder_selection
    selectors = {'through-holes': through_selection,
                 'shoulder': shoulder_selection}
    if family not in selectors:
        raise ValueError('requirements family must be through-holes or shoulder')
    spec = selectors[family](code)
    labels = ['D', 'B', 'D1', 'd', 'R', 'W', 'X', 'Y', 'Z']
    common = {r['key']: float(r['value']) for r in _rows(family + '-common')
              if r['key'] in ('bore_lower_deviation', 'bore_upper_deviation',
                              'outer_diameter_tolerance', 'width_tolerance',
                              'shoulder_lower_deviation', 'shoulder_upper_deviation')}
    lower, upper = common['bore_lower_deviation'], common['bore_upper_deviation']
    labels += ['S', 'P'] if family == 'through-holes' else ['Ds', 'b']
    if family == 'shoulder':
        # B and B1 describe alternative types, not two faces on one part.
        spec = dict(spec, B=spec['width'])
    bounds = {}
    for label in labels:
        values = [float(v) for v in spec[label].split(':')]
        lo, hi = min(values), max(values)
        if label == 'D':
            lo, hi = lo + lower, hi + upper
        elif label == 'Ds':
            lo += common['shoulder_lower_deviation']
            hi += common['shoulder_upper_deviation']
        elif label == 'D1' or label in ('B', 'b'):
            tolerance = common['outer_diameter_tolerance' if label == 'D1' else 'width_tolerance']
            lo, hi = lo - tolerance, hi + tolerance
        bounds[label] = (lo, hi)
    if family == 'through-holes' and 'through' in spec['mounting']:
        interval = bounds.pop('S')
        bounds['S left'] = interval
        bounds['S right'] = interval
        # Derived from P and the centered mounting pattern in the cited view.
        bounds['mounting offset left'] = (float(spec['P']) / 2,) * 2
        bounds['mounting offset right'] = bounds['mounting offset left']
    bounds['counterbore diameter'] = (2 * float(spec['R']),) * 2
    bounds['screw axial position'] = (float(spec['b' if family == 'shoulder' else 'B']) / 2,) * 2
    add_modeled_bounds(spec, bounds, {}, family)
    return spec, bounds


def _applies_to_bore(applies, bore):
    """Select printed inclusive D ranges without substituting another size."""
    if applies.startswith('D') and ':' in applies:
        low, high = applies.split(':')
        return float(low[1:]) <= bore <= float(high[1:])
    return True


def evaluate_remaining(code, family, observations):
    """Missing modeled observations fail; manufacturing annotations remain GAPs."""
    spec, bounds = remaining_requirements(code, family)
    source = spec['source'] + ' ' + spec['page']
    rows = Rows()
    for label, (lo, hi) in bounds.items():
        _length_row(rows, label, lo, hi, observations, source)
    gaps = []
    common_rows = _rows(family + '-common')
    labels = {
              'perpendicularity_to_A': 'perpendicularity to A',
              'surface_roughness': 'surface roughness, marked faces',
              'general_surface_roughness': 'surface roughness, unmarked faces',
              'included_screws': 'included screws',
              'mounting_holes': 'mounting hole count'}
    for evidence in common_rows:
        if evidence['key'] not in labels:
            continue
        if not _applies_to_bore(evidence['applies'], float(spec['D'])):
            continue
        gaps.append((labels[evidence['key']],
                     evidence['value'] + ' ' + evidence['unit'],
                     evidence['source'] + ' ' + evidence['page']))
    if family == 'through-holes' and 'tapped' in spec['mounting']:
        gaps.append(('M1 mounting thread', spec['M1'], source))
    for label, expected, citation in gaps:
        if label == 'M clamp thread' and label in observations:
            rows.num(label, float(expected[1:]), observations[label], 1e-7, citation,
                     'Nominal major diameter; no helix')
        else:
            rows.rows.append((GAP, label, expected, '-', '', citation,
                              'DECLARED GAP: Feature or measurement adapter is not implemented.'))
    return rows


def cylinder_observations(faces, family):
    """Measure uniquely identifiable cylinder patterns, without nominal filtering.

    Axis lines identify the clamp and mounting features in the recipe frame.
    Surface origins along a cylinder axis are arbitrary, so they cannot supply
    counterbore depth or Y. Ambiguous patterns remain unobserved and fail.
    """
    from runtime.check import hole_cylinders
    cylinders = hole_cylinders(faces)
    observations = {}
    def aligned(cylinder, index):
        # A tilted axis has no invariant frame coordinates along its length.
        # Require numerical axis alignment before using origin coordinates.
        axis = cylinder['axis']
        return (abs(abs(axis[index]) - 1) < 1e-9 and
                all(abs(axis[i]) < 1e-9 for i in range(3) if i != index))

    transverse = [c for c in cylinders if aligned(c, 0)]
    if family != 'split-standard' and len(transverse) in (2, 3):
        ordered = sorted(transverse, key=lambda c: c['radius'])
        small, large = ordered[-2:]
        if len(ordered) == 3 and all(
                abs(ordered[0]['origin'][i] - small['origin'][i]) < 1e-6
                for i in (1, 2)):
            observations['M clamp thread'] = 2 * ordered[0]['radius']
        # Both surfaces must share an axis line; otherwise no clamp is identified.
        if (small['radius'] < large['radius'] and
                all(abs(small['origin'][i] - large['origin'][i]) < 1e-6
                    for i in (1, 2))):
            observations.update({'d': 2 * small['radius'], 'R': large['radius'],
                                 'counterbore diameter': 2 * large['radius'],
                                 # p.332 to p.347 draw the clamp screw below the bore axis, on the slit side of the
                                 # view; that is -Y here, so a screw on the relief-slit side measures a negative X.
                                 'X': -small['origin'][1],
                                 'screw axial position': small['origin'][2]})
    if family == 'split-standard':
        # Each station must identify its own coaxial clearance and head seat.
        # Never average opposite stations or select radii near the nominal.
        for station, sign in (('negative', -1), ('positive', 1)):
            group = [c for c in transverse if sign * c['origin'][1] > 1e-6]
            if len(group) not in (2, 3):
                continue
            ordered = sorted(group, key=lambda c: c['radius'])
            small, large = ordered[-2:]
            if len(ordered) == 3 and all(
                    abs(ordered[0]['origin'][i] - small['origin'][i]) < 1e-6
                    for i in (1, 2)):
                observations['M clamp thread ' + station] = 2 * ordered[0]['radius']
            if (small['radius'] >= large['radius'] or
                    any(abs(small['origin'][i] - large['origin'][i]) >= 1e-6
                        for i in (1, 2))):
                continue
            values = {'d': 2 * small['radius'], 'R': large['radius'],
                      'counterbore diameter': 2 * large['radius'],
                      'X': abs(small['origin'][1]),
                      'screw axial position': small['origin'][2]}
            observations.update({label + ' ' + station: value
                                 for label, value in values.items()})
    axial = [c for c in cylinders if aligned(c, 2)]
    centered = [c for c in axial if all(abs(c['origin'][i]) < 1e-6 for i in (0, 1))]
    # model.faces includes the convex outside cylinder as well as the bore.
    # Exactly two centered radii identify the inner and outer walls.
    if (family != 'shoulder' and len(centered) == 2 and
            centered[0]['radius'] != centered[1]['radius']):
        observations['D'] = 2 * min(c['radius'] for c in centered)
        observations['D1'] = 2 * max(c['radius'] for c in centered)
    if family == 'shoulder' and len(centered) == 3:
        radii = sorted(c['radius'] for c in centered)
        if radii[0] < radii[1] < radii[2]:
            observations['D'] = 2 * radii[0]
            observations['Ds'] = 2 * radii[1]
            observations['D1'] = 2 * radii[2]
    if family in ('counterbored', 'through-holes'):
        mounts = [c for c in axial if abs(c['origin'][0]) > 1e-6
                  and abs(c['origin'][1]) < 1e-6]
        left = sorted((c for c in mounts if c['origin'][0] < 0), key=lambda c: c['radius'])
        right = sorted((c for c in mounts if c['origin'][0] > 0), key=lambda c: c['radius'])
        if family == 'through-holes' and len(left) == len(right) == 1:
            observations['S left'] = 2 * left[0]['radius']
            observations['S right'] = 2 * right[0]['radius']
            observations['mounting offset left'] = -left[0]['origin'][0]
            observations['mounting offset right'] = right[0]['origin'][0]
            observations['P'] = right[0]['origin'][0] - left[0]['origin'][0]
        paired = lambda group: (len(group) == 2 and
                                  group[0]['radius'] < group[1]['radius'] and
                                  all(abs(group[0]['origin'][i] - group[1]['origin'][i]) < 1e-6
                                      for i in (0, 1)))
        if family == 'counterbored' and paired(left) and paired(right):
            # Keep each side as an independent observation: never average a mismatch away.
            for side, group in (('left', left), ('right', right)):
                observations['d1 ' + side] = 2 * group[0]['radius']
                observations['d2 ' + side] = 2 * group[1]['radius']
                observations['mounting offset ' + side] = abs(group[0]['origin'][0])
            observations['P'] = right[0]['origin'][0] - left[0]['origin'][0]
    if family == 'counterbored':
        top = sorted((c for c in axial if abs(c['origin'][0]) < 1e-6
                      and c['origin'][1] > 1e-6), key=lambda c: c['radius'])
        if len(top) == 2:
            if (top[0]['radius'] < top[1]['radius'] and
                    all(abs(top[0]['origin'][i] - top[1]['origin'][i]) < 1e-6
                        for i in (0, 1))):
                observations['d1 top'] = 2 * top[0]['radius']
                observations['d2 top'] = 2 * top[1]['radius']
                observations['third hole offset'] = top[0]['origin'][1]
    return observations


def planar_observations(faces, family):
    """Read plane distances in the insertion frame, without recipe values.

    Coplanar face fragments count as one plane. Cylinder origins cannot measure
    these distances: a surface origin may move freely along its axis.
    """
    from runtime.check import uniq
    planes = [f for f in faces if f.get('plane_normal') and f.get('centroid')]

    def aligned(face, axis):
        n = face['plane_normal']
        return (abs(abs(n[axis]) - 1) < 1e-9 and
                all(abs(n[i]) < 1e-9 for i in range(3) if i != axis))

    def coordinates(axis, predicate=lambda f: True):
        return uniq([f['centroid'][axis] for f in planes
                     if aligned(f, axis) and predicate(f)], tol=1e-7)

    observations = {}
    # The walls of an open third-hole seat are X planes too, beyond the slit.
    three = (family == 'counterbored' and
             'd1 top' in cylinder_observations(faces, family))
    # Slit walls have opposite X offsets. The screw seat is farther right.
    xs = coordinates(0, lambda f: not (three and in_seat_region('top', f['centroid'])))
    negative = [x for x in xs if x < -1e-7]
    positive = [x for x in xs if x > 1e-7]
    if family == 'counterbored':
        # p.337, seen from the screw seats (z = 0) with the slit down: the clamp screw goes in from the right, and that is -X here.
        # Y is signed, so a mirrored collar measures a negative Y.
        if len(negative) + len(positive) == 3 and negative and positive:
            observations['W'] = positive[0] - negative[-1]
            observations['Y'] = -(negative[0] if len(negative) == 2 else positive[1])
    elif len(negative) == 1 and positive:
        observations['W'] = positive[0] - negative[0]
        if len(positive) == 2:
            observations['Y'] = positive[1]
    if family == 'split-standard':
        for station, sign in (('negative', -1), ('positive', 1)):
            seats = coordinates(0, lambda f: sign * f['centroid'][1] > 1e-7
                                and f['centroid'][0] > 1e-7)
            if len(seats) == 2:
                observations['Y ' + station] = seats[1]
        observations.pop('Y', None)
    if family != 'split-standard':
        # The walls of the open left and right seats are Y planes as well.
        ys = coordinates(1, lambda f: family != 'counterbored' or not any(
            in_seat_region(side, f['centroid']) for side in ('left', 'right')))
        if len(ys) == 1 and ys[0] > 0:
            observations['Z'] = ys[0]
    zs = coordinates(2)
    if family == 'shoulder' and len(zs) == 3:
        # The shoulder projects beyond the body; b ends at the step plane.
        observations['b'] = zs[1] - zs[0]
    if family == 'counterbored':
        levels = coordinates(2)
        for side, sign in (('left', -1), ('right', 1)):
            seats = coordinates(2, lambda f: sign * f['centroid'][0] > 1e-7
                                and abs(f['centroid'][1]) < abs(f['centroid'][0]))
            seats = [z for z in seats if levels[0]+1e-7 < z < levels[-1]-1e-7]
            if len(seats) == 1:
                observations['t ' + side] = seats[0]
        top = coordinates(2, lambda f: abs(f['centroid'][0]) < f['centroid'][1]
                          and f['centroid'][1] > 1e-7)
        top = [z for z in top if levels[0]+1e-7 < z < levels[-1]-1e-7]
        if len(top) == 1:
            observations['t top'] = top[0]
    return observations


def in_seat_region(side, point):
    """Whether a point lies in the quarter of the collar that holds this seat."""
    x, y = point[:2]
    if side == 'top':
        return y > abs(x) + 1e-7
    return (-x if side == 'left' else x) > abs(y) + 1e-7


def seat_observations(faces, edges):
    """Measure that each p.337 screw seat is open to the outside at width d2.

    Walls: the distance between the two parallel planes beside the seat. Mouth:
    the width of the seat floor's boundary on the outside cylinder. A closed
    round counterbore has neither. One that just breaks through the outside
    has a narrower mouth and no walls, so it fails too.
    """
    import math
    from runtime.check import uniq
    levels = planar_observations(faces, 'counterbored')
    outer = cylinder_observations(faces, 'counterbored').get('D1')
    observations = {}
    for side in ('left', 'right', 'top'):
        across = 0 if side == 'top' else 1
        walls = uniq([f['centroid'][across] for f in faces
                      if f.get('plane_normal') and f.get('centroid')
                      and abs(abs(f['plane_normal'][across]) - 1) < 1e-9
                      and in_seat_region(side, f['centroid'])], tol=1e-7)
        if len(walls) == 2:
            observations['d2 seat walls ' + side] = walls[1] - walls[0]
        floor = levels.get('t ' + side)
        if floor is None or outer is None:
            continue
        mouth = []
        for edge in edges:
            points = [edge.get(k) for k in ('start', 'mid', 'end')]
            if all(p and abs(p[2] - floor) < 1e-7
                   and abs(math.hypot(*p[:2]) - outer / 2) < 1e-6
                   and in_seat_region(side, p) for p in points):
                mouth += [p[across] for p in points]
        if mouth:
            observations['d2 seat mouth ' + side] = max(mouth) - min(mouth)
    return observations


def check(part, design, out):
    """Measure the inserted envelope; retain explicit gaps for pending probes."""
    result = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
    ], out, 'scs-collar')
    bodies = result[0].get('bodies', [])
    commands = [ {'command': command, 'params': {'body': body['name']}}
                 for body in bodies for command in ('model.faces', 'model.edges') ]
    geometry = run_measure(design, commands, out, 'scs-collar-geometry') if commands else []
    faces = [face for reply in geometry for face in reply.get('faces', [])]
    edges = [edge for reply in geometry for edge in reply.get('edges', [])]
    observations = {}
    if bodies:
        boxes = [b.get('bbox', {}) for b in bodies]
        if all(b.get('min') and b.get('max') for b in boxes):
            low = [min(b['min'][i] for b in boxes) for i in range(3)]
            high = [max(b['max'][i] for b in boxes) for i in range(3)]
            observations['B'] = high[2] - low[2]
    observations.update(cylinder_observations(faces, part.family))
    observations.update(planar_observations(faces, part.family))
    observations.update(chamfer_observations(edges, faces, part.family))
    if part.family == 'counterbored':
        observations.update(seat_observations(faces, edges))
    rows = (evaluate_remaining(part.code, part.family, observations)
            if part.family in ('through-holes', 'shoulder') else evaluate(part.code, observations) if part.family == 'slit' else
            evaluate_mounting(part.code, part.family, observations))
    rows.eq('inserted closed bodies', 2 if part.family == 'split-standard' else 1,
                  len(bodies) if all(b.get('closed') for b in bodies) else 0,
                  part.spec['source'] + ' ' + part.spec['page'])
    # Slit wall centroids distinguish the clamp side from the third-hole side.
    xs = [f for f in faces if f.get('plane_normal') and f.get('centroid')
          and abs(abs(f['plane_normal'][0]) - 1) < 1e-9]
    w = observations.get('W')
    three = part.family == 'counterbored' and part.spec['holes'] == '3'
    for side, sign in [('clamp', -1)] + ([] if three else [('relief', 1)]):
        walls = {round(f['centroid'][0], 7) for f in xs
                 if sign * f['centroid'][1] > 1e-7 and w is not None
                 and abs(abs(f['centroid'][0]) - w/2) < 1e-7}
        if part.family == 'split-standard' and w is not None:
            walls = {round(p[0], 7) for e in edges for p in (e.get('start'), e.get('mid'), e.get('end'))
                     if p and sign*p[1] > 1e-7 and abs(abs(p[0])-w/2) < 1e-7}
        rows.true('slit walls ' + side + ' side', len(walls) == 2,
                  part.spec['source'] + ' ' + part.spec['page'])
    if three:
        rows.true('no slit walls third-hole side', not any(
            f['centroid'][1] > 1e-7 and w is not None
            and abs(abs(f['centroid'][0])-w/2) < 1e-7 for f in xs),
            part.spec['source'] + ' ' + part.spec['page'])
    return rows


def chamfer_observations(edges, faces, family):
    """Exact circular boundary samples; no face bounding boxes or recipe values.

    Each ring must have one partner on the end plane and one on the cylinder.
    Duplicated fragments are coalesced; ambiguous radial rings remain missing.
    The nearest axial ring is the end of the cylindrical wall at that end.
    """
    import math
    from runtime.check import uniq
    obs = cylinder_observations(faces, family)
    planes = sorted(set(f['centroid'][2] for f in faces
                        if f.get('plane_normal') and f.get('centroid')
                        and abs(abs(f['plane_normal'][2])-1) < 1e-9))
    if len(planes) < 2:
        return {}
    if family == 'shoulder':
        # The body's cylinder terminates at the step, unlike a counterbore floor.
        outer = obs.get('D1')
        shoulder = obs.get('Ds')
        shoulder_samples = [p[2] for e in edges
                            for p in (e.get('start'), e.get('mid'), e.get('end'))
                            if p and shoulder is not None
                            and abs(math.hypot(*p[:2])-shoulder/2) < 1e-7]
        samples = [p[2] for e in edges for p in [e.get('start'), e.get('mid'), e.get('end')]
                   if p and outer is not None and abs(math.hypot(*p[:2])-outer/2) < 1e-7]
        candidates = [z for z in planes[1:-1] if samples and shoulder_samples
                      and max(samples) < z <= min(shoulder_samples) + 1e-7]
        if len(candidates) != 1:
            return {}
        planes = [planes[0], candidates[0], planes[-1]]
    else:
        planes = [planes[0], planes[-1]]
    rings = []
    for edge in edges:
        points = [edge.get(k) for k in ('start', 'mid', 'end')]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        # A collapsed seam/vertex is not a circular boundary. Full circles
        # have coincident endpoints but a distinct, opposite midpoint.
        if max(math.dist(points[i], points[j]) for i in range(3)
               for j in range(i)) < 1e-7:
            continue
        radii = [math.hypot(p[0], p[1]) for p in points]
        if max(radii)-min(radii) < 1e-7 and max(p[2] for p in points)-min(p[2] for p in points) < 1e-7:
            rings.append((radii[0], points[0][2], sum(p[1] for p in points)))
    result = {}
    for station in chamfer_stations(family):
        name = station.split()
        wall, end = name[:2]
        diameter = obs.get({'outer':'D1', 'bore':'D', 'shoulder':'Ds'}[wall])
        if diameter is None:
            continue
        radius = diameter/2
        z = planes[0] if end == 'bottom' else planes[1] if wall == 'outer' and family == 'shoulder' else planes[-1]
        selected = rings if family != 'split-standard' else [r for r in rings if r[2] * (-1 if name[-1]=='negative' else 1) > 0]
        # The chamfer mouth lies between this wall and its adjacent cylinder,
        # toward material (outward for a bore). Half the gap incorrectly
        # excludes printed chamfers on thin shoulder rims. Exclude the
        # adjacent cylinder itself; multiple mouths still remain ambiguous.
        walls = sorted(obs[k]/2 for k in ('D','Ds','D1') if k in obs)
        neighbors = [r for r in walls if abs(r-radius)>1e-7]
        limit = min(abs(r-radius) for r in neighbors)
        if family != 'shoulder':
            limit /= 2
        radial = uniq([abs(r-radius) for r, h, _ in selected
                       if abs(h-z)<1e-7 and 1e-7 < abs(r-radius) < limit-1e-7
                       and (r > radius if wall == 'bore' else r < radius)], tol=1e-7)
        axial = uniq([abs(h-z) for r,h,_ in selected
                      if abs(r-radius)<1e-7 and 1e-7 < abs(h-z) < (planes[-1]-planes[0])/2], tol=1e-7)
        # Interior cut boundaries can share this cylinder radius (G50's
        # mounting depth does). The end chamfer terminates the wall at its
        # nearest ring, measured from the end plane, independently of C.
        axial = [min(axial)] if axial else []
        for leg, values in (('radial',radial),('axial',axial)):
            if len(values)==1:
                result['chamfer '+station+' '+leg] = values[0]
    return result
