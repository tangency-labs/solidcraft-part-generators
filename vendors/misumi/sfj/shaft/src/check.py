"""Measure the inserted stock independently of the design tables."""
from math import pi, acos, sqrt
from runtime.check import Rows, run_measure
from .shaft import TYPES, FLATS, DEPTHS, STEP, THREADS, read

STEP_TOLERANCES = {r["key"]: r for r in read("step-tolerances.csv")}


def declared_gap(rows, name, spec, got, src, why):
    """An unsupported catalog check stays a GAP even without a measurement.

    Required geometry is checked separately by num/eq rows. The shared Rows.gap
    treats missing measurements as failures, which is unsuitable for omissions.
    """
    rows.rows.append(('GAP', name, f'{spec:.4g}', '-' if got is None else f'{got:.4f}',
                      '', src, 'DECLARED GAP: ' + why))



def precision_length(rows, expected, actual, src):
    """Check nominal geometry separately from the printed manufacturing limits."""
    band = .03 if expected < 200 else .05 if expected < 500 else .1
    rows.num('L (LKC)', expected, actual, band, src)
    rows.num('L nominal geometry', expected, actual, .002, src,
             'LKC changes the manufacturing tolerance, not the ordered nominal length.')
    for label, deviation in (('lower', -band), ('upper', band)):
        declared_gap(rows, 'L LKC ' + label + ' limit', expected + deviation,
                     actual, src,
                     'Nominal geometry does not verify a manufactured length tolerance.')


def segment_area(radius, chord):
    """Area of the circular segment beyond a chord at `chord` from the axis."""
    return radius**2 * acos(chord/radius) - chord*sqrt(radius**2-chord**2)


def along_shaft(threads):
    """Threads with start and end as X positions on the shaft.

    SolidCraft gives both along the thread's axis, counted from its axis point,
    which lies where the pilot's cylinder starts, outside the shaft. A thread
    that is not parallel to the shaft has no such position and is left out.
    """
    placed = []
    for thread in threads:
        axis, at = thread['axis'], thread['axis_point']
        if abs(abs(axis[0])-1) > 1e-9:
            continue
        ends = sorted(at[0] + axis[0]*thread[key] for key in ('start', 'end'))
        placed.append(dict(thread, start=ends[0], end=ends[1]))
    return placed


def flats(faces):
    """(middle X, side) of each flat cut along the shaft: side +1 when it was cut from above (+Z), -1 from below."""
    return sorted((f['centroid'][0], 1 if f['plane_normal'][2] > 0 else -1) for f in faces
                  if f.get('plane_normal') and f.get('centroid') and abs(f['plane_normal'][2]) > 1-1e-6)


def flat_places(rows, name, expected, found, side, src):
    """Where the flats lie as drawn: from the left end, and on which side. `found` is flats(), or None when the reply has no face planes."""
    if found is None:
        rows.rows.append(('GAP', name + ' flats, seen as drawn', side, '-', '', src, 'DECLARED GAP: face planes unavailable'))
        return
    for index, middle in enumerate(expected):
        rows.num(f'{name} flat {index+1}, seen as drawn: middle from the left end', middle,
                 found[index][0] if len(found) == len(expected) else None, .002, src,
                 'A flat at the wrong end, or one more or less than drawn, fails.')
    rows.eq(name + ' flats, seen as drawn: cut from', side,
            ' and '.join(word for word, sign in (('above', 1), ('below', -1)) if any(s == sign for _, s in found)), src)


def evaluate_tapped(part, measurement, faces=(), threads=(), walls=(), flat_width=None, sc_distance=None, flat_area=None,
                    steps=None, opposite_flat_area=None):
    """Rows of a tapped shaft. `walls` are the measured wall areas of the pilot bores, left end first."""
    pages = {'T': '204', 'C': '206', 'W': '208', 'Z': '210', 'PG': '248', 'PH': '252'}
    src = f'S1{pages[part.family]} p.{pages[part.family]}'
    stepped = bool(part.step_f)
    origin = -part.step_f
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed shaft', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    body = bodies[0] if bodies else {}
    bounds = body.get('bbox', {})
    lo, hi = bounds.get('min', [None]*3), bounds.get('max', [None]*3)
    spans = [None if a is None or b is None else b-a for a, b in zip(lo, hi)]
    diameter = float(part.size)
    tolerance = TYPES[part.base_type]['tolerance']
    spec = part.spec
    rows.num('Y diameter', diameter, spans[1], .002, src, 'Nominal model')
    flat_at_end = part.wrench and part.flat_at == 0 and float(FLATS[part.size]['flat_length']) >= part.length
    rows.num('Z diameter', float(FLATS[part.size]['width']) if flat_at_end else diameter, spans[2], .002, src)
    z_min = -float(FLATS[part.size]['width'])/2 if flat_at_end else -diameter/2
    for axis, expected in enumerate((origin, -diameter/2, z_min)):
        rows.num('stock datum ' + 'XYZ'[axis], expected, lo[axis], .002, 'Recipe convention: D portion starts at X=0, axis on Y=Z=0')
    steps = steps or {}
    length = steps.get('L') if stepped else spans[0]
    if stepped:
        rows.num('(Y) overall length', part.total, spans[0], .002, src,
                 'Derived nominal envelope F + L + T; LKC changes manufacturing tolerance only.')
        rows.num('F step length', part.step_f, steps.get('F'), .002, src)
        if part.step_t:
            rows.num('T step length', part.step_t, steps.get('T'), .002, src)
        # Probe each exterior step wall separately. A nearest-radius search over
        # all faces can let one correct end hide an incorrect second end.
        step_diameter = steps.get('P left')
        for end in ('left', 'right') if part.step_t else ('left',):
            rows.num('P ' + end + ' step diameter', part.step_p, steps.get('P ' + end), .002, src,
                     'Exterior cylindrical face area divided by pi times the independently measured step length.')
        declared_gap(rows, 'P g6 tolerance', part.step_p, step_diameter, src,
                     'The drawing specifies P g6; nominal geometry does not verify a manufacturing tolerance.')
        declared_gap(rows, 'R step relief maximum', float(STEP[part.family + part.size]['r_max']), 0 if bodies else None, src,
                 'Only an upper bound is printed; the step corner is modeled sharp.')
        limits = STEP_TOLERANCES[part.family]
        for label in ('concentricity', 'perpendicularity'):
            rows.rows.append(('GAP', 'step ' + label + ' tolerance', limits[label], '-', '',
                              limits['source'] + ' p.' + limits['page'] + ' standard type drawing',
                              'DECLARED GAP: Manufacturing tolerance is not modeled; nominal geometry '
                              'does not verify it. LKC changes length tolerance only; '
                              'precision V types are outside scope.'))
        volume_steps = pi * part.step_p**2 * (part.step_f + part.step_t) / 4
    else:
        volume_steps = 0
    if part.precision:
        precision_length(rows, part.length, length, src)
    else:
        rows.num('L nominal geometry', part.length, length, .002, src)
        declared_gap(rows, 'general L tolerance', part.length, length, src + ' referring to p.198',
                 'General tolerance page is outside the supplied source set.')
    for label in ('lower', 'upper'):
        deviation = float(spec[tolerance + '_' + label])
        declared_gap(rows, f'D {tolerance} {label} limit', diameter + deviation, spans[1], src,
                 'Nominal diameter only; manufactured diameter tolerance is not modeled.')
    declared_gap(rows, 'end chamfer C maximum', float(spec['c_max']), 0 if bodies else None, src,
             'Chamfer geometry is not modeled; only an upper bound is printed.')
    volume = pi * diameter**2 * part.length / 4 + volume_steps
    ends = ('left M', 'right N')
    count, threads = len(threads), along_shaft(threads)
    cylinders = [f['cylinder'] for f in faces if f.get('cylinder')]
    for index, thread in enumerate(part.threads):
        end = ends[index]
        hole, depth, thread_depth = part.pilot(thread)
        volume -= pi * hole**2 * depth / 4
        # Locate the pilot by its axial start, never its expected diameter.
        # Cutter convention: left pilot starts 1 mm outside the end; right
        # pilot starts depth mm inside the end. When depth equals T, the
        # right exterior step shares that start. The innermost coaxial wall
        # is the bore; compare its measured radius without filtering by the
        # expected diameter. A missing bore then measures the exterior and fails.
        start = origin - 1 if index == 0 else part.length + part.step_t - depth
        candidates = [c for c in cylinders if c.get('origin') is not None
                      and abs(c['origin'][0] - start) < .002
                      and abs(c['origin'][1]) < .002 and abs(c['origin'][2]) < .002]
        nearest = 2*min(c['radius'] for c in candidates) if candidates else None
        rows.num(f'{end}{thread} pilot bore diameter (tap drill)', hole, nearest, .002,
                 f"{THREADS[thread]['source']} p.{THREADS[thread]['page']} coarse pitch",
                 'Derived: nominal diameter minus pitch, as a drill size; the pilot diameter is not printed.')
        area = walls[index] if index < len(walls) else None
        declared_gap(rows, f'{end}{thread} pilot bore depth and point', depth, None if area is None else area/(pi*hole), src,
                 'Depth is not dimensioned; drill point is modeled flat. Appearance only.')
        found = [t for t in threads if t.get('designation') == f'M{thread}'
                 and (t['start'] < origin + .01 if index == 0 else t['end'] > part.length + part.step_t - .01)]
        if thread == '2.6':
            declared_gap(rows, f'{end}{thread} thread', 2.6, len(found), src,
                     'M2.6 is not an ISO 261 preferred size; the pilot bore is modeled without a thread feature.')
            continue
        rows.eq(f'{end}{thread} thread present', 1, len(found), src)
        got = found[0]['end'] - found[0]['start'] if found else None
        rows.num(f'{end}{thread} effective thread length M x 2', thread_depth, got, .01, src)
        endpoint = 'start' if index == 0 else 'end'
        expected = origin if index == 0 else part.length + part.step_t
        rows.num(f'{end}{thread} thread at end face', expected,
                 found[0][endpoint] if found else None, .01, src,
                 'The effective thread starts at the tapped end face shown in the drawing.')
    expected_threads = sum(1 for t in part.threads if t != '2.6')
    rows.eq('thread feature count', expected_threads, count, src)
    if part.wrench:
        flat = FLATS[part.size]
        width, axial = float(flat['width']), float(flat['flat_length'])
        volume -= 2 * segment_area(diameter/2, width/2) * axial
        rows.num('SC wrench width W', width, flat_width, .002, src + ' wrench flats table')
        area = 2 * sqrt((diameter/2)**2 - (width/2)**2) * axial
        rows.num('SC axial length l1 (flat face area)', area, flat_area, area*1e-4, src + ' wrench flats table',
                 'Area of one flat = chord x l1.')
        chord_width = 2 * sqrt((diameter/2)**2 - (width/2)**2)
        rows.num('SC axial length l1', axial, None if flat_area is None else flat_area/chord_width,
                 .002, src + ' wrench flats table', 'Measured flat face area divided by chord width.')
        for side, measured_area in (('positive Z', flat_area), ('negative Z', opposite_flat_area)):
            rows.num('SC ' + side + ' individual axial length l1', axial,
                     None if measured_area is None else measured_area/chord_width,
                     .002, src + ' wrench flats table',
                     'Each flat face area divided by chord width; W measured separately.')
        planes = flats(faces) if any('plane_normal' in f for f in faces) else None
        flat_places(rows, 'SC', [part.flat_at + axial/2]*2, planes, 'above and below', src + ' wrench flats')
        if part.flat_at:
            rows.num('SC axial position', part.flat_at, sc_distance, .002, src)
        else:
            declared_gap(rows, 'SC axial position', 0, sc_distance if sc_distance is not None else 0, src,
                     'SC=0 leaves no shoulder to measure from; the volume and face area rows still apply.')
    rows.num('nominal tapped shaft volume', volume, body.get('volume_mm3'), volume*1e-6, 'Derived from the printed D, L, W, l1',
             'Numerical integration allowance 1 ppm; chamfers omitted, thread cosmetic.')
    return rows


def check_tapped(part, design, out):
    diameter = float(part.size)
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}},
                {'command': 'model.threads', 'params': {}}]
    def face(point):
        return {'type': 'face', 'body': part.code, 'point': point}
    items = []
    for index, thread in enumerate(part.threads):
        hole, depth, _ = part.pilot(thread)
        x = -part.step_f + depth/2 if index == 0 else part.length + part.step_t - depth/2
        items.append(face([x, hole/2, 0]))
    commands += [{'command': 'inspect.measure', 'params': {'items': [item]}} for item in items]
    extra = []
    if part.wrench:
        flat = FLATS[part.size]
        width, axial = float(flat['width']), float(flat['flat_length'])
        x = part.flat_at + axial/2
        extra.append('width')
        commands.append({'command': 'inspect.measure', 'params': {'items': [face([x, 0, -width/2]), face([x, 0, width/2])]}})
        extra.append('area')
        commands.append({'command': 'inspect.measure', 'params': {'items': [face([x, 0, width/2])]}})
        extra.append('opposite area')
        commands.append({'command': 'inspect.measure', 'params': {'items': [face([x, 0, -width/2])]}})
        if part.flat_at:
            hole = part.pilot(part.threads[0])[0]
            extra.append('position')
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                face([0, ((part.step_p if part.step_f else hole) + diameter)/4, 0]),
                face([part.flat_at, 0, (width + diameter)/4])]}})
    if part.step_f:
        hole, step = part.pilot(part.threads[0])[0], part.step_p
        ring = (step + diameter)/4
        end_left = face([-part.step_f, (hole + step)/4, 0])
        shoulder = face([0, ring, 0])
        extra.append('F')
        commands.append({'command': 'inspect.measure', 'params': {'items': [end_left, shoulder]}})
        if part.step_t:
            right = face([part.length, ring, 0])
            extra.append('T')
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                face([part.length + part.step_t, (hole + step)/4, 0]), right]}})
        else:
            right = face([part.length, diameter/4, 0])
        extra.append('L')
        commands.append({'command': 'inspect.measure', 'params': {'items': [shoulder, right]}})
        for label, x in [('P left', -part.step_f/2)] + (
                [('P right', part.length + part.step_t/2)] if part.step_t else []):
            extra.append(label)
            commands.append({'command': 'inspect.measure', 'params': {'items': [face([x, step/2, 0])]}})
    result = run_measure(design, commands, out, 'shaft-tapped')
    faces = result[1]['faces'] if isinstance(result[1], dict) else result[1][0]['faces']
    count = len(part.threads)
    walls = [r['items'][0].get('area_mm2') for r in result[3:3+count]]
    values = dict(zip(extra, result[3+count:]))
    width = values.get('width', {}).get('distance_mm')
    area = values['area']['items'][0].get('area_mm2') if 'area' in values else None
    opposite_area = values['opposite area']['items'][0].get('area_mm2') if 'opposite area' in values else None
    distance = values.get('position', {}).get('distance_mm')
    steps = {k: values[k].get('distance_mm') for k in ('F', 'T', 'L') if k in values}
    for label, axial in (('P left', 'F'), ('P right', 'T')):
        if label in values:
            items = values[label].get('items', [])
            wall_area = items[0].get('area_mm2') if items else None
            length = steps.get(axial)
            steps[label] = wall_area/(pi*length) if wall_area is not None and length else None
    return evaluate_tapped(part, result[0], faces, result[2]['threads'], walls, width, distance, area, steps, opposite_area)


def evaluate(part, measurement, flat_width=None, flat_depth=None, second_depth=None, positions=None, flat_areas=(), *, places=None):
    """`places` is flats() of the measured faces, None when they were not asked for."""
    positions = positions or {}
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed shaft', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, 'S202 p.202')
    body = bodies[0] if bodies else {}
    bounds = body.get('bbox', {})
    lo, hi = bounds.get('min', [None]*3), bounds.get('max', [None]*3)
    spans = [None if a is None or b is None else b-a for a,b in zip(lo,hi)]
    spec = part.spec
    tolerance = TYPES[part.part_type]['tolerance']
    lower, upper = [float(spec[tolerance+'_'+s]) for s in ('lower','upper')]
    diameter = float(part.size)
    for label, actual in zip(('Y diameter', 'Z diameter'), spans[1:]):
        # Nominal geometry is a modeling convention; the manufactured tolerance
        # is retained independently rather than shifting the model to its midpoint.
        expected = diameter
        if label == 'Z diameter' and part.flat_length == part.length and part.flat_start == 0:
            expected -= float(DEPTHS[part.size]['depth'])
        rows.num(label, expected, actual, .002, 'S202 p.202',
                 f'Manufactured {tolerance} bounds {lower:g} to {upper:g} mm; nominal model')
    # These are derived checks of the declared cylindrical stock, not printed
    # volume or mass claims. No density is assumed.
    volume = pi * diameter**2 * part.length / 4
    if part.flat_at is not None:
        flat = FLATS[part.size]
        width, axial = float(flat['width']), float(flat['flat_length'])
        radius, half = diameter/2, width/2
        # Exact circular segment removed on each side by the two planar cuts.
        segment = radius**2 * acos(half/radius) - half*sqrt(radius**2-half**2)
        volume -= 2*segment*axial
        rows.num('SC wrench width W', width, flat_width, .002, 'S203 p.203 wrench flats table')
        actual_volume = body.get('volume_mm3')
        inferred = None if actual_volume is None else (pi*radius**2*part.length-actual_volume)/(2*segment)
        rows.num('SC axial length l1 (from removed volume)', axial, inferred, .002,
                 f"{flat['source']} p.{flat['page']} wrench flats table", 'Two circular segments; W separately measured between planar faces.')
        chord_width = 2 * sqrt(radius**2-half**2)
        for index, side in enumerate(('negative Z', 'positive Z')):
            area = flat_areas[index] if index < len(flat_areas) else None
            rows.num('SC ' + side + ' individual axial length l1', axial,
                     None if area is None else area/chord_width, .002,
                     f"{flat['source']} p.{flat['page']} wrench flats table",
                     'Each flat face area divided by chord width; W measured separately.')
        position(rows, 'SC axial position', part.flat_at, positions.get('SC'))
        flat_places(rows, 'SC', [part.flat_at + axial/2]*2, places, 'above and below', 'S203 p.203 SC alteration')
    if part.flat_length is not None:
        radius = diameter/2
        depth = float(DEPTHS[part.size]['depth'])
        chord = radius-depth
        segment = radius**2*acos(chord/radius)-chord*sqrt(radius**2-chord**2)
        count = 2 if part.flat_end is not None else 1
        volume -= count*segment*part.flat_length
        prefix = 'WFC' if part.flat_end is not None else 'FC'
        flat_depth_row(rows, prefix + ' depth h', depth, flat_depth)
        measured_volume = body.get('volume_mm3')
        inferred = None if measured_volume is None else (pi*radius**2*part.length-measured_volume)/(count*segment)
        length_label = 'WFC mean axial length (from total removed volume)' if count == 2 else 'FC axial length (from removed volume)'
        rows.num(length_label, part.flat_length, inferred, .002,
                 'S203 p.203', 'Removed volume divided by the segment area from printed D and h; depth measurement is a separate row.')
        chord_width = 2 * sqrt(radius**2-chord**2)
        if part.flat_end is None:
            area = flat_areas[0] if flat_areas else None
            rows.num('FC individual axial length', part.flat_length,
                     None if area is None else area/chord_width, .002,
                     'S203 p.203 FC alteration',
                     'Flat face area divided by chord width; depth separately measured.')
        if part.flat_end is not None:
            for index, location in enumerate(('left', 'right')):
                area = flat_areas[index] if index < len(flat_areas) else None
                actual_length = None if area is None else area/chord_width
                rows.num('WFC ' + location + ' individual length', part.flat_length,
                         actual_length, .002, 'S203 p.203 WFC alteration',
                         'Flat face area divided by chord width; depth separately measured.')
            flat_depth_row(rows, 'WFC second depth h', depth, second_depth)
            position(rows, 'WFC position E', part.flat_end, positions.get('E'))
            rows.rows.append(('GAP', 'WFC relative orientation', 'random', '-', '',
                              'S203 p.203', 'DECLARED GAP: coplanar depiction is appearance only.'))
        position(rows, prefix + ' position A', part.flat_start, positions.get('A'))
        middles = [part.flat_start + part.flat_length/2]
        if part.flat_end is not None:
            middles.append(part.length - part.flat_end - part.flat_length/2)
        flat_places(rows, prefix, middles, places, 'above', f'S203 p.203 {prefix} alteration')
    rows.num('nominal shaft volume' , volume, body.get('volume_mm3'),
             volume * 1e-6, 'Derived from D and L, S202 p.202',
             'Numerical integration allowance 1 ppm; end chamfers explicitly omitted.')
    for axis, expected in enumerate((0, -diameter/2, -diameter/2)):
        rows.num('stock datum ' + 'XYZ'[axis], expected, lo[axis], .002,
                 'Recipe convention: start face X=0, center Y=Z=0')
    # A nominal model does not demonstrate a manufactured tolerance interval.
    # Preserve both printed limits as omissions rather than reporting a pass.
    for label, deviation in (('lower', lower), ('upper', upper)):
        declared_gap(rows, 'D ' + tolerance + ' ' + label + ' limit', diameter + deviation,
                 spans[1], 'S202 p.202',
                 'Nominal diameter only; manufactured diameter tolerance is not modeled.')
    if part.precision:
        precision_length(rows, part.length, spans[0], 'S203 p.203')
    else:
        rows.num('L nominal geometry', part.length, spans[0], .002, 'S202 p.202')
        declared_gap(rows, 'general L tolerance', part.length, spans[0], 'S202 p.202 referring to p.198',
                 'General tolerance page is outside the supplied source set.')
    # C is a maximum, not a unique dimension. The omission is explicit.
    declared_gap(rows, 'end chamfer C maximum', float(spec['c_max']), 0 if bodies else None, 'S202 p.202',
             'Chamfer geometry is not modeled; only an upper bound is printed.')
    return rows


def area_depth(diameter, length, area):
    """Infer minor-segment depth from a flat area and the ordered axial length.

    This is dependent on the printed length, not a tangent measurement. The
    independent total-volume row also constrains length/depth combinations.
    Invalid or absent areas cannot establish a depth; area rows still fail.
    """
    if area is None or length <= 0 or area <= 0:
        return None
    chord = area / length
    if chord > diameter:
        return None
    radius = diameter / 2
    return radius - sqrt(radius**2 - (chord/2)**2)


def planar_depth(diameter, start, length, faces):
    """Locate one positive-Z flat without filtering by its expected depth.

    Stock datum rows separately verify the cylinder axis at Y=Z=0. A missing
    or ambiguous plane cannot establish a depth. Selection uses only the
    ordered axial interval and plane orientation, never the expected h.
    """
    candidates = []
    for face in faces:
        normal = face.get('plane_normal')
        center = face.get('centroid')
        if normal is None or center is None:
            continue
        if abs(normal[2] - 1) > 1e-6:
            continue
        if start < center[0] < start + length:
            candidates.append(diameter/2 - center[2])
    return candidates[0] if len(candidates) == 1 else None


def flat_depth_row(rows, name, expected, measured):
    """Do not interpret cylinder/plane minimum distance as a flat depth."""
    if measured is None:
        declared_gap(rows, name, expected, None, 'S203 p.203 set screw flat table',
                     'No unique positive-Z planar face was found in the ordered axial interval. '
                     'The recipe uses printed h; face areas and removed volume are checked separately.')
    else:
        rows.num(name, expected, measured, .002, 'S203 p.203 set screw flat table',
                 'Measured from the planar face centroid to the nominal cylindrical tangent; stock datum checked separately. '
                 'Total removed volume is checked separately.')


def position(rows, name, spec, got):
    if spec:
        rows.num(name, spec, got, .002, 'S203 p.203')
    else:
        declared_gap(rows, name, 0, 0 if got is None else got, 'S203 p.203',
                 'A cut starting at the end leaves no shoulder to measure from.')


def shoulder_probes(part):
    """(name, two face points) of each end face to cut shoulder distance."""
    diameter = float(part.size)
    probes = []
    if part.flat_at:
        width = float(FLATS[part.size]['width'])
        probes.append(('SC', [0, 0, 0], [part.flat_at, 0, (width + diameter)/4]))
    if part.flat_length is not None:
        z = diameter/2 - float(DEPTHS[part.size]['depth'])/2
        if part.flat_start:
            probes.append(('A', [0, 0, 0], [part.flat_start, 0, z]))
        if part.flat_end:
            probes.append(('E', [part.length, 0, 0], [part.length - part.flat_end, 0, z]))
    return probes


def check(part, design, out):
    if part.family:
        return check_tapped(part, design, out)
    commands = [{'command': 'inspect.measure', 'params': {}}]
    if part.flat_at is not None:
        flat = FLATS[part.size]
        x = part.flat_at + float(flat['flat_length'])/2
        half = float(flat['width'])/2
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': part.code, 'point': [x, 0, z]}
            for z in (-half, half)]}})
    probes = shoulder_probes(part)
    for _, *points in probes:
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': part.code, 'point': p} for p in points]}})
    area_count = 0
    if part.flat_length is not None:
        z = float(part.size)/2 - float(DEPTHS[part.size]['depth'])
        centers = [part.flat_start + part.flat_length/2]
        if part.flat_end is not None:
            centers.append(part.length - part.flat_end - part.flat_length/2)
        for x in centers:
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                {'type': 'face', 'body': part.code, 'point': [x, 0, z]}]}})
            area_count += 1
    if part.flat_at is not None:
        flat = FLATS[part.size]
        x = part.flat_at + float(flat['flat_length'])/2
        for z in (-float(flat['width'])/2, float(flat['width'])/2):
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                {'type': 'face', 'body': part.code, 'point': [x, 0, z]}]}})
            area_count += 1
    cut = part.flat_length is not None or part.flat_at is not None
    if cut:
        commands.append({'command': 'model.faces', 'params': {'body': part.code}})
    result = run_measure(design, commands, out, 'shaft-stock')
    faces = []
    if cut:
        face_result = result[-1]
        faces = face_result['faces'] if isinstance(face_result, dict) else face_result[0]['faces']
        result = result[:-1]
        commands = commands[:-1]
    probe_start = len(commands) - area_count - len(probes)
    positions = {name: r.get('distance_mm') for (name, *_), r in zip(probes, result[probe_start:probe_start+len(probes)])}
    areas = [r['items'][0].get('area_mm2') for r in result[len(result)-area_count:]] if area_count else []
    width = result[1].get('distance_mm') if len(result) > 1 else None
    # Never use cylinder-to-plane minimum distance as tangent thickness.
    starts = [part.flat_start] if part.flat_length is not None else []
    if part.flat_end is not None:
        starts.append(part.length - part.flat_end - part.flat_length)
    depths = [planar_depth(float(part.size), start, part.flat_length, faces) for start in starts]
    depth = depths[0] if depths else None
    second = depths[1] if len(depths) > 1 else None
    return evaluate(part, result[0], width, depth, second, positions, areas, places=flats(faces) if cut else None)
