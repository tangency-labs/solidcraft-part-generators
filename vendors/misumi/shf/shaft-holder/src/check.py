"""Check measured geometry against data/, independently of design tables."""
from runtime.check import Rows, run_measure, hole_cylinders


def slit_floors(faces, bore, base):
    """Heights above datum A of the upward faces below the bore center, within the bore's width: floors cut into the
    bottom of the bore. The foot tops lie farther out. None when the reply has no upward plane at all (not even the top)."""
    upward = [f['centroid'] for f in faces if f.get('plane_normal') and f.get('centroid')
              and f['plane_normal'][2] > .999]
    if not upward or bore is None:
        return None
    y, z = bore['origin'][1:]
    return sorted(c[2]-base for c in upward if c[2] < z and abs(c[1]-y) < bore['radius'])


def farthest(faces, radius, station, along, expected):
    """The middle (`along`: 1 = Y, 2 = Z) of the round faces of this radius at this station, the one farthest from where it belongs.

    A hole on the wrong side, or a second one on the other side of the part, is therefore never hidden by a right one."""
    middles = [f['centroid'][along] for f in faces if f.get('cylinder') and f.get('centroid')
               and abs(f['cylinder']['radius']-radius) < .005 and abs(f['cylinder']['axis'][along]) > .999
               and abs(f['cylinder']['origin'][0]-station) < .005]
    return max(middles, key=lambda y: abs(y-expected), default=None)


def evaluate(part, measurement, faces, planar=None):
    if part.part_type.startswith("SHWT"):
        from .side_check import evaluate as side_evaluate
        return side_evaluate(part, measurement, faces, planar)
    rows = Rows()
    part.selection_rows(rows)
    double = part.part_type.endswith('N') and int(part.size) >= 30
    stations = [float(part.spec['T'])/4, 3*float(part.spec['T'])/4] if double else [float(part.spec['T'])/2]
    s = {k: float(v) for k, v in part.spec.items()
         if k in ('D', 'L', 'top_extra', 'T', 'S', 'W', 'L1', 'mount_d',
                  'E', 'screw_d', 'd2', 'd1', 'counter_depth', 'slit')}
    source = 'S307 2019 US p.307 slit support table'
    # Nominal CAD cannot establish manufacturing variation or surface finish.
    # Keep the printed callouts visible as runtime declarations rather than
    # silently treating the nominal diameter rows as tolerance verification.
    callouts = [
        ('shaft fit', 'H7; may become H8 after slit machining'),
        ('shaft center height tolerance', '+/-0.02 mm'),
        ('shaft parallelism to A', '0.02 mm'),
        ('end face perpendicularity to A', '0.05/100 mm'),
        ('surface roughness', '1.6 / 6.3 / 25'),
    ]
    if part.part_type.endswith('K'):
        callouts.append(('dowel fit', 'H7'))
    for name, value in callouts:
        rows.rows.append(('GAP', name, value, '-', '', source,
                          'DECLARED GAP: manufacturing callout; nominal geometry only'))
    bodies = measurement.get('bodies', [])
    rows.eq('one closed support', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    if not bodies:
        return rows
    bounds = bodies[0]['bbox']; lo, hi = bounds['min'], bounds['max']
    for name, expected, actual in [('T',s['T'],hi[0]-lo[0]),('L',s['L'],hi[1]-lo[1]),
                                   ('H1',part.height+s['top_extra'],hi[2]-lo[2])]:
        rows.num(name,expected,actual,.005,source)
    holes = hole_cylinders(faces)
    shaft = [h for h in holes if abs(h['axis'][0])>.999]
    bore = shaft[0] if len(shaft)==1 else None
    rows.num('D',s['D'],2*bore['radius'] if bore else None,.005,source)
    rows.num('H',part.height,bore['origin'][2]-lo[2] if bore else None,.02,source)
    rows.num('H1-H', s['top_extra'], hi[2]-bore['origin'][2] if bore else None,
             .005, source)
    # The recipe's origin is the underside datum A, on the extrusion start.
    # An offset body must not pass envelope checks merely because its size fits.
    for label, actual in [('extrusion start', lo[0]), ('datum A', lo[2]),
                          ('foot center', (lo[1]+hi[1])/2)]:
        rows.num(label, 0, actual, .005, source)
    rows.num('shaft center L/2', 0, bore['origin'][1] if bore else None, .005, source)
    mounts = [h for h in holes if abs(h['axis'][2])>.999]
    if part.part_type.endswith('K'):
        dowels = [h for h in mounts if abs(h['origin'][1]) < .005]
        dowel = dowels[0] if len(dowels) == 1 else None
        rows.eq('dowel hole count', 1, len(dowels), source)
        rows.num('Q', float(part.spec['dowel_d']), 2*dowel['radius'] if dowel else None, .005, source)
        rows.num('dowel center T/2', s['T']/2, dowel['origin'][0] if dowel else None, .005, source)
        rows.num('dowel center L/2', 0, dowel['origin'][1] if dowel else None, .005, source)
        mounts = [h for h in mounts if h not in dowels]
        if planar is None:
            rows.rows.append(('GAP', 'dowel depth', part.spec['dowel_depth'], '-', '', source,
                              'DECLARED GAP: planar probe results unavailable'))
        else:
            rows.num('dowel depth', float(part.spec['dowel_depth']), planar.get('dowel depth'), .005, source)
    rows.eq('mounting hole count', 2*len(stations), len(mounts), source)
    for station, x in enumerate(stations):
        prefix = '' if station == 0 else 'second station '
        group = sorted([h for h in mounts if abs(h['origin'][0]-x)<.005],
                       key=lambda h:h['origin'][1])
        for i in range(2):
            h = group[i] if len(group) == 2 else None
            rows.num(prefix+'mount d '+str(i), s['mount_d'], 2*h['radius'] if h else None, .005, source)
            rows.num(prefix+'mount center T/2 '+str(i), x, h['origin'][0] if h else None, .005, source)
            rows.num(prefix+'mount center '+str(i), (-1 if i==0 else 1)*s['L1']/2, h['origin'][1] if h else None, .005, source)
        rows.num(prefix+'L1', s['L1'], group[1]['origin'][1]-group[0]['origin'][1] if len(group)==2 else None, .005, source)
    clamps = [h for h in holes if abs(h['axis'][1]) > .999]
    rows.eq('clamp cylindrical surfaces', 3*len(stations), len(clamps), source)
    for station, x in enumerate(stations):
        prefix = '' if station == 0 else 'second station '
        for key in ('d2', 'd1', 'screw_d'):
            candidates = [h for h in clamps if abs(2*h['radius']-s[key]) < .005 and abs(h['origin'][0]-x)<.005]
            cylinder = candidates[0] if len(candidates) == 1 else None
            rows.num(prefix+key, s[key], 2*cylinder['radius'] if cylinder else None, .005, source)
            rows.num(prefix+key+' center T/2', x, cylinder['origin'][0] if cylinder else None, .005, source)
            rows.num(prefix+key+' E', s['E'], cylinder['origin'][2]-part.height if cylinder else None, .005, source)
        # Page 307 draws the screw head's counterbore on the right and the tapped jaw on the left. The support is the same front to back,
        # so "right" is +Y for a viewer at the X = T end. Half a slit, jaw or depth is the middle of each hole.
        right = (s['W']-s['counter_depth'])/2
        rows.num(prefix+'d1 counterbore, seen from the X = T end: right of center', right,
                 farthest(faces, s['d1']/2, x, 1, right), .05, source, 'negative: the counterbore is on the left')
        deep = float(part.spec['tap_depth']) if part.spec['tap_mode'] == 'blind' else (s['W']-s['slit'])/2
        left = -(s['slit']+deep)/2
        rows.num(prefix+'tapped jaw, seen from the X = T end: left of center', left,
                 farthest(faces, s['screw_d']/2, x, 1, left), .05, source, 'positive: the tapped jaw is on the right')
    # A nominal major-diameter envelope does not claim a thread helix or
    # tapping drill diameter. Check the printed axial extent independently.
    if part.spec['tap_mode'] == 'blind':
        if planar is None:
            rows.rows.append(('GAP', 'tapped jaw depth', part.spec['tap_depth'],
                              '-', '', source, 'DECLARED GAP: planar probe results unavailable'))
        else:
            rows.num('tapped jaw depth', float(part.spec['tap_depth']),
                     planar.get('tapped jaw depth'), .005, source)
    else:
        rows.rows.append(('GAP', 'tapped jaw through', 'Through', '-', '', source,
                          'DECLARED GAP: cylindrical face extent not measured'))
    rows.rows.append(('GAP', 'thread helix', 'M'+part.spec['screw_d'], '-', '', source,
                      'DECLARED GAP: nominal major-diameter envelope only; helix and minor diameter not modeled'))
    for key in ('S', 'W', 'slit', 'counter_depth'):
        if planar is None:
            rows.rows.append(('GAP', key, str(s[key]), '-', '', source,
                              'DECLARED GAP: planar probe results unavailable'))
        else:
            rows.num(key, s[key], planar.get(key), .005, source)
    if double:
        second = [('second station counter_depth', s['counter_depth'])]
        if part.spec['tap_mode'] == 'blind':
            second.append(('second station tapped jaw depth', float(part.spec['tap_depth'])))
        for key, expected in second:
            if planar is None:
                rows.rows.append(('GAP', key, str(expected), '-', '', source,
                                  'DECLARED GAP: planar probe results unavailable'))
            else:
                rows.num(key, expected, planar.get(key), .005, source)
    # Page 307: the slit opens the bore at the top only. D3 and D4 alone have a slit that continues below the bore.
    floors = 1 if part.size in ('3', '4') else 0
    if planar is None:
        rows.rows.append(('GAP', 'slit floors below the bore', str(floors), '-', '', source,
                          'DECLARED GAP: face planes unavailable'))
    else:
        found = slit_floors(faces, bore, lo[2])
        rows.eq('slit floors below the bore', floors, None if found is None else len(found), source,
                'a notch in the bottom of the bore, at height ' + ', '.join('%.3f' % z for z in found)
                if found and not floors else '')
    if part.size in ('3','4'):
        if planar is None:
            rows.rows.append(('GAP','slit extension','4','-','',source,
                              'DECLARED GAP: planar probe results unavailable'))
        else:
            rows.num('slit extension', 4, planar.get('slit extension'), .005, source)
    return rows


def check(part, design, out):
    if part.part_type.startswith("SHWT"):
        from .side_check import check as side_check
        return side_check(part, design, out, measure=run_measure)
    s = {key: float(part.spec[key]) for key in ('D', 'L', 'W', 'S', 'T', 'top_extra', 'slit', 'L1', 'mount_d', 'E', 'd1', 'd2', 'counter_depth')}
    # Probe flat interiors, away from mounting holes, bore and profile corners.
    x = s['T']/4
    jaw_z = part.height+(s['D']/2+s['E']-s['d1']/2)/2
    clamp_x = s['T']/4 if part.part_type.endswith('N') and int(part.size)>=30 else s['T']/2
    pairs = [
        ([x, (s['W']+s['L1']-s['mount_d'])/4, 0],
         [x, (s['W']+s['L1']-s['mount_d'])/4, s['S']]),
        ([x, -s['W']/2, jaw_z],
         [x, s['W']/2, jaw_z]),
        ([x, -s['slit']/2, jaw_z],
         [x, s['slit']/2, jaw_z]),
        # Outer jaw plane versus the annular counterbore shoulder. The
        # shoulder point is halfway between the two printed radii.
        ([clamp_x, s['W']/2,
          part.height+s['E']+(s['top_extra']-s['E']+s['d1']/2)/2],
         [clamp_x, s['W']/2-s['counter_depth'],
          part.height+s['E']+(s['d1']+s['d2'])/4]),
    ]
    keys = ['S', 'W', 'slit', 'counter_depth']
    if part.size in ('3', '4'):
        # The cut floor is a real face below the bore. Measure from the
        # underside datum, then subtract its height from H-D/2.
        floor_z = part.height-s['D']/2-4
        pairs.append(([x, 0, 0], [x, 0, floor_z]))
        keys.append('slit extension')
    if part.spec['tap_mode'] == 'blind':
        # Compare the slit wall with the flat end of the nominal thread
        # envelope. Both points are on real faces, away from their edges.
        pairs.append(([clamp_x, -s['slit']/2,
                       part.height+(s['E']+s['top_extra'])/2],
                      [clamp_x, -s['slit']/2-float(part.spec['tap_depth']),
                       part.height+s['E']]))
        keys.append('tapped jaw depth')
    if part.part_type.endswith('N') and int(part.size) >= 30:
        # The second shoulder and blind end are distinct faces. Reuse the
        # first station's interior points, translated by the printed T/2.
        second_x = 3*s['T']/4
        second_pairs = [(3, 'second station counter_depth')]
        if part.spec['tap_mode'] == 'blind':
            second_pairs.append((keys.index('tapped jaw depth'), 'second station tapped jaw depth'))
        for index, key in second_pairs:
            a, b = pairs[index]
            pairs.append(([second_x, *a[1:]], [second_x, *b[1:]]))
            keys.append(key)
    if part.part_type.endswith('K'):
        # Probe underside away from the dowel and mounting holes, then the
        # blind floor at the printed T/2 and L/2 center.
        pairs.append(([s['T']/4, 0, 0], [s['T']/2, 0, float(part.spec['dowel_depth'])]))
        keys.append('dowel depth')
    commands = [{'command':'inspect.measure','params':{}},
                {'command':'model.faces','params':{'body':part.code}}]
    for a, b in pairs:
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': part.code, 'point': a},
            {'type': 'face', 'body': part.code, 'point': b}]}})
    result = run_measure(design, commands, out, 'shaft-support')
    faces = result[1]['faces'] if isinstance(result[1],dict) else result[1][0]['faces']
    planar = {key: result[i+2].get('distance_mm')
              for i, key in enumerate(keys)}
    if 'slit extension' in planar and planar['slit extension'] is not None:
        planar['slit extension'] = part.height-s['D']/2-planar['slit extension']
    return evaluate(part,result[0],faces,planar)
