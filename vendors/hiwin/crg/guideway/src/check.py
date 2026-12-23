"""Measure an inserted rail, block or assembly against the catalog tables.

Every value is read from the model's body bounds and faces. The catalog
tables give only the expected side of each row. A missing body or face fails
its rows; a label the model does not represent is a declared GAP.
"""
from runtime.check import GAP, Rows, run_measure, hole_cylinders
from .guideway import (BLOCKS, CENTER_HOLES, CORNERS, LEFT_STEPS, RAILS, INSTALLATION, PROTECTION_LENGTHS,
                       PROTECTION_THICKNESS)

TOL = .005


def declared_gap(rows, name, expected, source, reason):
    """A label with no measurement stays visible and is never a pass."""
    rows.rows.append((GAP, name, f'{float(expected):.4g}', '-', '', source,
                      'DECLARED GAP: ' + reason))


def cite(row):
    return f"{row['source']}, G99TE24-2410 (2024), printed p.{row['page']}"


def body_names(part):
    """Bodies the inserted part must have, and nothing else."""
    names = []
    if part.kind != 'block':
        names.append('Rail')
        if part.cover:
            names.append('Cover strip')
    if part.kind != 'rail':
        for i in range(1, part.count + 1):
            names += [f'Block {i}', f'Block {i} front cap', f'Block {i} rear cap', f'Block {i} nipple']
            names += [f'Block {i} {end} end seal (appearance outline, approximate)'
                      for end in ('front', 'rear')]
            for kind, options in (('second seal', ('DD', 'KK')), ('scraper', ('ZZ', 'KK'))):
                if part.protection in options:
                    names += [f'Block {i} {end} {kind} (appearance outline, approximate)'
                              for end in ('front', 'rear')]
            names += [f'Block {i} {end} maximum projection (appearance, approximate)'
                      for end in ('front', 'rear')]
    return names


def face_names(part):
    """Bodies whose faces carry printed dimensions."""
    names = ['Rail'] if part.kind != 'block' else []
    if part.kind != 'rail':
        for i in range(1, part.count + 1):
            names += [f'Block {i}', f'Block {i} front cap']
    return names


def span(box, axis):
    return box['max'][axis] - box['min'][axis] if box else None


def along(faces, axis):
    """Cylinders (one per axis line and radius) parallel to a global axis."""
    return [c for c in hole_cylinders(faces) if abs(c['axis'][axis]) > .999999]


def levels(faces, direction=None):
    """(z, x, y) of every horizontal planar face."""
    found = []
    for face in faces:
        normal, center = face.get('plane_normal'), face.get('centroid')
        if (normal and center and abs(normal[2]) > .999999
                and (direction is None or normal[2]*direction > .999999)):
            found.append((center[2], center[0], center[1]))
    return found


DRAWN = '; measured from the drawing, not a printed dimension'


def left_slopes(part, body, faces):
    """The sloped faces of the left step: facing +Y and down, out at the side wall and above the bottom chamfers."""
    if not body:
        return []
    spec = BLOCKS[part.model]
    center = (body['min'][1] + body['max'][1])/2
    floor = (float(spec['H1']) + float(spec['H']) - float(spec['T']))/2
    return [(f['plane_normal'], f['centroid']) for f in faces
            if f.get('plane_normal') and f.get('centroid') and f['plane_normal'][1] > .1 and f['plane_normal'][2] < -.1
            and f['centroid'][1] - center > .6*float(RAILS[part.size]['WR']) and f['centroid'][2] > floor]


def side_rows(rows, tag, part, body, faces):
    """Both side walls below T, and both bottom chamfers, each on its drawn side.

    Left and right are as seen from the grease nipple end. The nipple is at
    -X, so the viewer's left is +Y and the right is -Y.

    A plane parallel to the block's length has one Y, so the centroid of a
    side face is its position. The channel walls lie inside 0.6 WR.
    """
    spec, ratio = BLOCKS[part.model], CORNERS[part.model[:4]]
    source = cite(ratio) + ', end view' + DRAWN
    width, height, low = float(spec['W']), float(spec['H']), float(spec['H1'])
    inset = float(ratio['side_inset_ratio'])*width
    center = (body['min'][1] + body['max'][1])/2 if body else None
    planes = [(f['plane_normal'], f['centroid']) for f in faces
              if body and f.get('plane_normal') and f.get('centroid')
              and abs(f['centroid'][1] - center) > .6*float(RAILS[part.size]['WR'])
              and f['centroid'][2] < body['max'][2] - TOL]
    level = height - float(spec['T'])

    def wall(side):
        """Y of the walls on one side (+1 left, -1 right) from the center plane, and whether each reaches below T."""
        return [(side*(c[1] - center), c[2] < level) for n, c in planes if side*n[1] > .999999]

    def worst(found, wanted):
        """The farthest wall, or nothing when no wall reaches below T."""
        if not any(below for _, below in found):
            return None
        return max((y for y, _ in found), key=lambda y: abs(y - wanted))

    right = width/2 - float(ratio['right_inset_ratio'])*width
    rows.num(tag + 'right side wall from the center plane, seen from the nipple end (-Y)', right,
             worst(wall(-1), right), TOL, source)
    lower = [found for found in wall(1) if found[1]]
    rows.num(tag + 'left side wall inset below T, seen from the nipple end (+Y)', inset,
             sub(width/2, worst(lower, width/2 - inset)), TOL, source)
    # The step itself is a small slope from the full-width wall down to the set-in one; a square step has no such face.
    step = LEFT_STEPS[part.model[:4]]
    top = height - (float(spec['T']) if step['top'] == 'T' else float(step['top'])*height)
    slope = [(side_y, z) for side_y, z in ((width/2, top), (width/2 - inset, top - float(step['height_ratio'])*height))]
    errors = [max(abs(n[1]*(y + center - c[1]) + n[2]*(z - c[2])) for y, z in slope)
              for n, c in left_slopes(part, body, faces)]
    rows.num(tag + 'left step slope, distance from the drawn line (+Y)', 0, min(errors, default=None), TOL,
             cite(step) + ', end view' + DRAWN)
    across, up = float(ratio['wing_y_ratio'])*width, float(ratio['wing_z_ratio'])*height
    for name, side, reach in (('left (+Y)', 1, width/2 - inset), ('right (-Y)', -1, right)):
        # The drawn chamfer line, from the underside to the wall on this side.
        foot = width/2 - across
        ends = [(side*foot, low), (side*reach, low + up*(reach - foot)/across)]
        errors = [max(abs(n[1]*(y + center - c[1]) + n[2]*(z - c[2])) for y, z in ends)
                  for n, c in planes if side*n[1] > .1 and n[2] < -.1 and c[2] < (low + level)/2]
        rows.num(tag + name + ' bottom chamfer, distance from the drawn line', 0,
                 max(errors, default=None), TOL, source)


def blind_center_rows(rows, tag, model, body, faces, axes, radius):
    """Center-row threads of a size the end view is not drawn for: blind, to a depth scaled from that view."""
    hole = CENTER_HOLES[model]
    source = cite(hole) + ', end view drawn for size 35; scaled, not a printed dimension'
    top = body['max'][2] if body else None
    floors = [[z for z, x, y in levels(faces, 1)
               if body and body['min'][2] + TOL < z < top - TOL and radius
               and (x - o[0])**2 + (y - o[1])**2 < radius**2] for o in axes]
    depth = float(hole['thread_depth'])
    rows.eq(tag + 'center holes with a floor', 2, sum(bool(z) for z in floors), source)
    rows.num(tag + 'center thread depth', depth,
             max((top - z for found in floors for z in found), key=lambda d: abs(d - depth), default=None),
             TOL, source)


def center_hole_rows(rows, tag, model, body, faces, axes):
    """Center-row thread and the wider pocket below it, where the drawing shows them.

    The depth is read from the flat ceiling of the pocket. A curved wall has
    no exact centroid, and a drilled floor left in the hole means no pocket.
    """
    hole = CENTER_HOLES[model]
    source = cite(hole) + ', end view' + DRAWN
    radius, top = float(hole['pocket_diameter'])/2, body['max'][2] if body else None

    def flats(direction):
        return [[z for z, x, y in levels(faces, direction)
                 if body and body['min'][2] + TOL < z < top - TOL
                 and (x - o[0])**2 + (y - o[1])**2 < radius**2] for o in axes]

    ceilings, depth = flats(-1), float(hole['thread_depth'])
    rows.eq(tag + 'center holes with a pocket', 2, sum(bool(z) for z in ceilings), source)
    rows.eq(tag + 'center holes with a floor above the channel', 0, sum(bool(z) for z in flats(1)), source)
    rows.num(tag + 'center thread depth', depth,
             max((top - z for found in ceilings for z in found), key=lambda d: abs(d - depth), default=None),
             TOL, source)
    pockets = [2*max((c['radius'] for c in along(faces, 2)
                      if abs(c['origin'][0] - o[0]) < TOL and abs(c['origin'][1] - o[1]) < TOL), default=0)
               for o in axes]
    rows.num(tag + 'center pocket diameter', 2*radius,
             max(pockets, key=lambda d: abs(d - 2*radius), default=None), TOL, source)


def sub(a, b):
    return None if a is None or b is None else a - b


def rail_rows(rows, part, boxes, faces):
    spec = RAILS[part.size]
    source = cite(spec)
    box = boxes.get('Rail')
    rows.num('rail length', part.length, span(box, 0), TOL, 'S173/S174, printed pp.173-174')
    rows.num('WR', float(spec['WR']), span(box, 1), TOL, source)
    rows.num('HR', float(spec['HR']), span(box, 2), TOL, source)
    rows.num('rail base datum', 0, box['min'][2] if box else None, TOL, source)
    if part.cover:
        strip = boxes.get('Cover strip')
        rows.num('HC', float(spec['HC']),
                 sub(strip['max'][2] if strip else None, box['min'][2] if box else None), TOL,
                 source + '; with cover strip')
    pitch, end = float(spec['P']), float(spec['E'])
    count = round((part.length - 2*end)/pitch) + 1
    rail_faces = faces.get('Rail', [])
    # Count all distinct cylindrical surfaces before selecting diameter groups.
    # Otherwise an extra intermediate-radius or tilted bore is ignored.
    rows.eq('rail cylindrical surface count', 2*count,
            len(hole_cylinders(rail_faces)), source)
    cylinders = along(rail_faces, 2)
    for label, key, pick in (('D', 'D', max), ('d', 'd', min)):
        radius = pick((c['radius'] for c in cylinders), default=None)
        holes = sorted((c['origin'] for c in cylinders if abs(c['radius'] - radius) < TOL),
                       key=lambda o: o[0]) if radius is not None else []
        rows.eq(f'rail {label} hole count', count, len(holes), source)
        rows.num(label, float(spec[key]), None if radius is None else 2*radius, TOL, source)
        first = sub(holes[0][0], box['min'][0]) if holes and box else None
        last = sub(box['max'][0], holes[-1][0]) if holes and box else None
        rows.num(f'E first ({label})', end, first, TOL, source)
        rows.num(f'E last ({label})', end, last, TOL, source)
        steps = [b[0] - a[0] for a, b in zip(holes, holes[1:])]
        worst = max(steps, key=lambda s: abs(s - pitch)) if steps else None
        rows.num(f'P ({label}, worst step)', pitch, worst, TOL, source)
        offset = max((abs(o[1]) for o in holes), default=None)
        rows.num(f'rail holes on the center line ({label})', 0, offset, TOL, source)
    top = box['max'][2] if box else None
    bores = along(rail_faces, 2)
    floors = []
    floor_count = 0
    # A counterbore floor can be split into several planar patches. Count
    # axis lines with floors, not patches, and retain every depth for checking.
    for bore in bores:
        if abs(bore['radius'] - max(c['radius'] for c in bores)) > TOL:
            continue
        x0, y0, _ = bore['origin']
        patches = [z for z, x, y in levels(rail_faces, direction=1)
                   if top is not None and box['min'][2] + TOL < z < top - TOL
                   and (x-x0)**2 + (y-y0)**2 < bore['radius']**2]
        floor_count += bool(patches)
        floors.extend(patches)
    worst = max(floors, key=lambda z: abs(top - z - float(spec['h']))) if floors else None
    rows.eq('counterbore floors', count, floor_count, source)
    rows.num('h', float(spec['h']), sub(top, worst), TOL, source)
    declared_gap(rows, 'rail mass kg/m', spec['rail_kg_m'], source,
                 'the catalog states no density; the section profile is drawn-only')


def block_rows(rows, part, index, boxes, faces):
    spec = BLOCKS[part.model]
    source = cite(spec)
    flange = part.model[3] == 'W'
    tag = f'block {index} ' if part.kind == 'assembly' else ''
    body = boxes.get(f'Block {index}')
    front = boxes.get(f'Block {index} front cap')
    rear = boxes.get(f'Block {index} rear cap')
    nipple = boxes.get(f'Block {index} nipple')
    length = PROTECTION_LENGTHS['CRG' + part.size + part.model[-2], part.protection]
    front_seal = boxes.get(f'Block {index} front end seal (appearance outline, approximate)')
    rear_seal = boxes.get(f'Block {index} rear end seal (appearance outline, approximate)')
    outer_kind = 'scraper' if part.protection in ('ZZ', 'KK') else 'second seal' if part.protection == 'DD' else 'end seal'
    outer_front = boxes.get(f'Block {index} front {outer_kind} (appearance outline, approximate)')
    outer_rear = boxes.get(f'Block {index} rear {outer_kind} (appearance outline, approximate)')
    overall = sub(outer_rear['max'][0] if outer_rear else None,
                  outer_front['min'][0] if outer_front else None)
    rows.num(tag + 'L', float(length['L']), overall, TOL,
             f"{cite(length)}, table 2-10-17 ({part.protection})")
    for end, cap_box, seal_box, cap_side, seal_side in (
            ('front', front, front_seal, 'min', 'max'),
            ('rear', rear, rear_seal, 'max', 'min')):
        rows.num(tag + end + ' cap meets end seal', 0,
                 sub(cap_box[cap_side][0] if cap_box else None,
                     seal_box[seal_side][0] if seal_box else None), TOL, source)
    rows.num(tag + 'L1', float(spec['L1']), span(body, 0), TOL, source)
    rows.num(tag + 'W', float(spec['W']), span(body, 1), TOL, source)
    low = body['min'] if body else None
    high = body['max'] if body else None
    rows.num(tag + 'H', float(spec['H']), high[2] if high else None, TOL, source)
    rows.num(tag + 'H1', float(spec['H1']), low[2] if low else None, TOL, source)
    rows.num(tag + 'block on the rail center plane', 0,
             (low[1] + high[1])/2 if body else None, TOL, source)
    rows.num(tag + 'installation clearance H1', float(INSTALLATION[part.size]['H1']),
             low[2] if low else None, TOL, 'S182, G99TE24-2410 (2024), printed p.182')
    if part.kind == 'assembly':
        rail = boxes.get('Rail')
        rows.num(tag + 'N', float(spec['N']),
                 sub(rail['min'][1] if rail else None, low[1] if low else None), TOL, source)

    block_faces = faces.get(f'Block {index}', [])
    pocketed = bool(CENTER_HOLES.get(part.model, {}).get('pocket_diameter'))
    rows.eq(tag + 'block cylindrical surface count', (12 if pocketed else 10) if flange else 6,
            len(hole_cylinders(block_faces)), source)
    cylinders = along(block_faces, 2)
    radius = min((c['radius'] for c in cylinders), default=None)
    holes = [c['origin'] for c in cylinders if abs(c['radius'] - radius) < TOL] if cylinders else []
    holes.sort(key=lambda o: (round(o[0], 3), o[1]))
    outer = [o for o in holes if abs(o[1]) > TOL]
    mid = [o for o in holes if abs(o[1]) <= TOL]
    rows.eq(tag + 'six mounting holes', 6, len(holes), source)
    rows.num(tag + 'mounting nominal M', float(spec['nominal_M']),
             None if radius is None else 2*radius, TOL, source)

    def extent(points, axis):
        return max(p[axis] for p in points) - min(p[axis] for p in points) if points else None

    rows.num(tag + 'B', float(spec['B']), extent(outer, 1), TOL, source)
    rows.num(tag + 'C', float(spec['C']), extent(outer, 0), TOL, source)
    if flange:
        rows.num(tag + 'C1', float(spec['C1']), extent(mid, 0), TOL, source)
    else:
        rows.num(tag + 'center row pitch C', float(spec['C']), extent(mid, 0), TOL, source)
    middle = sub(outer_front['min'][0] if outer_front else None, -float(length['L'])/2)
    for label, points in (('outer', outer), ('center row', mid)):
        offset = (min(p[0] for p in points) + max(p[0] for p in points))/2 if points else None
        rows.num(tag + label + ' holes centered in L', 0, sub(offset, middle), TOL, source)
    # Extents alone cannot establish a rectangular mounting pattern: one
    # corner can move while the opposite corners retain both printed spans.
    # Compare every measured axis with the positions implied by B, C and C1.
    if body:
        center_x = (low[0] + high[0])/2
        center_y = (low[1] + high[1])/2
        b, c = float(spec['B'])/2, float(spec['C'])/2
        c_mid = float(spec['C1'] if flange else spec['C'])/2
        expected = [(center_x + x, center_y + y)
                    for x in (-c, c) for y in (-b, b)]
        expected += [(center_x + x, center_y) for x in (-c_mid, c_mid)]
        # Require a distinct measured axis for each position. Missing,
        # duplicated and displaced holes all fail, even with six cylinders.
        remaining = list(holes)
        for number, (x, y) in enumerate(expected, 1):
            nearest = min(remaining, key=lambda o: (o[0] - x)**2 + (o[1] - y)**2,
                          default=None)
            error = None
            if nearest is not None:
                remaining.remove(nearest)
                error = max(abs(nearest[0] - x), abs(nearest[1] - y))
            rows.num(tag + f'mounting hole {number} axis position', 0, error, TOL, source)

    edge = None
    if outer and body:
        edge = max((min(o[1] - low[1], high[1] - o[1]) for o in outer),
                   key=lambda v: abs(v - float(spec['B1'])))
    rows.num(tag + 'B1', float(spec['B1']), edge, TOL, source)

    flat = levels(faces.get(f'Block {index}', []))

    def on_hole(x, y):
        return any((x-o[0])**2 + (y-o[1])**2 < radius**2 for o in holes)

    # T belongs to the narrow shoulders at the outer sides. T1 belongs
    # to the bolt-access slots under the outer mounting axes. Separating
    # these regions avoids using the block bottom or an unrelated shelf.
    undersides = [(z, x, y) for z, x, y in
                  levels(faces.get(f'Block {index}', []), -1)
                  if body and low[2] + TOL < z < high[2] - TOL
                  and abs(y) > .6*float(RAILS[part.size]['WR'])]
    outer_y = max((abs(y) for z, x, y in undersides), default=None)
    shoulders = [z for z, x, y in undersides if abs(abs(y)-outer_y) < TOL]
    top = high[2] if high else None
    worst = max(shoulders, key=lambda z: abs(top-z-float(spec['T'])), default=None)
    if part.model.startswith('CRGL'):
        declared_gap(rows, tag + 'T', spec['T'], source,
                     'p.184 draws the right side flush and the left step at another height, so no edge of the block lies at T')
    else:
        # T ends where the full-width left wall does: the upper edge of the step's slope, at W/2.
        edge = [z - n[1]*((body['min'][1] + body['max'][1])/2 + float(spec['W'])/2 - y)/n[2]
                for n, (_, y, z) in left_slopes(part, body, block_faces)]
        if edge:
            worst = max(edge, key=lambda z: abs(top-z-float(spec['T'])))
        rows.num(tag + 'T', float(spec['T']), sub(top, worst), TOL, source)
    side_rows(rows, tag, part, body, block_faces)
    if pocketed:
        center_hole_rows(rows, tag, part.model, body, block_faces, mid)
    elif part.model in CENTER_HOLES:
        blind_center_rows(rows, tag, part.model, body, block_faces, mid, radius)
    if flange:
        slots = [z for z, x, y in undersides
                 if (left_slopes(part, body, block_faces) or abs(y) < outer_y - TOL)
                 and any(abs(x-o[0]) < radius and y*o[1] > 0 for o in outer)]
        worst = max(slots, key=lambda z: abs(top-z-float(spec['T1'])), default=None)
        rows.num(tag + 'T1', float(spec['T1']), sub(top, worst), TOL, source)
    else:
        floors = [z for z, x, y in flat if on_hole(x, y) and body
                  and low[2] + TOL < z < top - TOL]
        depth = float(spec['tap_depth'])
        worst = max(floors, key=lambda z: abs(top - z - depth)) if floors else None
        floor_axes = sum(any((x-o[0])**2 + (y-o[1])**2 < radius**2
                                  and low[2] + TOL < z < top - TOL
                                  for z, x, y in flat) for o in holes)
        rows.eq(tag + 'blind hole floors', 6, floor_axes, source)
        rows.num(tag + 'thread depth l', depth, sub(top, worst), TOL, source)

    cap = faces.get(f'Block {index} front cap', [])
    ports = along(cap, 2)
    top_port = ports[0]['origin'] if len(ports) == 1 else None
    rows.num(tag + 'K1', float(spec['K1']),
             sub(min((o[0] for o in outer), default=None), top_port[0] if top_port else None),
             TOL, source)
    sides = along(cap, 1)
    side = sides[0]['origin'] if len(sides) == 1 else None
    rows.num(tag + 'K2', float(spec['K2']),
             sub(low[0] if low else None, side[0] if side else None), TOL, source)
    rows.num(tag + 'H3', float(spec['H3']), sub(top, side[2] if side else None), TOL, source)
    rows.num(tag + 'G', float(spec['G']),
             sub(outer_front['min'][0] if outer_front else None, nipple['min'][0] if nipple else None),
             TOL, source)
    axis = (nipple['min'][2] + nipple['max'][2])/2 if nipple else None
    rows.num(tag + 'H2', float(spec['H2']), sub(top, axis), TOL, source)

    # Printed layer thicknesses and overall L imply contiguous protection
    # layers. Thickness alone would accept a detached or overlapping scraper.
    for end in ('front', 'rear'):
        previous = boxes.get(f'Block {index} {end} end seal (appearance outline, approximate)')
        for kind, options in (('second seal', ('DD', 'KK')), ('scraper', ('ZZ', 'KK'))):
            if part.protection not in options:
                continue
            layer = boxes.get(f'Block {index} {end} {kind} (appearance outline, approximate)')
            inner, outer = ('max', 'min') if end == 'front' else ('min', 'max')
            rows.num(tag + end + ' ' + kind + ' meets previous seal', 0,
                     sub(layer[inner][0] if layer else None,
                         previous[outer][0] if previous else None), TOL,
                     'S179, G99TE24-2410 (2024), printed p.179, table 2-10-17')
            previous = layer

    seals = 'S179, G99TE24-2410 (2024), printed p.179'
    projections = [boxes.get(f'Block {index} {end} maximum projection (appearance, approximate)')
                   for end in ('front', 'rear')]
    maximum = sub(projections[1]['max'][0] if projections[1] else None,
                  projections[0]['min'][0] if projections[0] else None)
    rows.num(tag + 'maximum L with screw heads and seal lips',
             float(length['maximum_L']), maximum, TOL, seals)
    for end, seal in (('front', front_seal), ('rear', rear_seal)):
        rows.num(tag + end + ' end seal t1', float(PROTECTION_THICKNESS[part.size]['t1']),
                 span(seal, 0), TOL, seals)
    for kind, label, options in (('second seal', 't1', ('DD', 'KK')), ('scraper', 't2', ('ZZ', 'KK'))):
        if part.protection in options:
            for end in ('front', 'rear'):
                box = boxes.get(f'Block {index} {end} {kind} (appearance outline, approximate)')
                rows.num(tag + end + ' ' + kind + ' ' + label,
                         float(PROTECTION_THICKNESS[part.size][label]), span(box, 0), TOL, seals)
    declared_gap(rows, tag + 'block mass kg', spec['block_kg'], source,
                 'the catalog states no density; rollers and internal passages are omitted')


def evaluate(part, measurement, faces):
    """measurement: the inspect.measure reply; faces: {body name: face list}."""
    rows = Rows()
    source = cite(part.spec)
    bodies = measurement.get('bodies', [])
    boxes = {b.get('name'): b.get('bbox') for b in bodies}
    wanted = body_names(part)
    rows.eq('body count', len(wanted), len(bodies), source)
    rows.true('every expected body is present', all(boxes.get(n) for n in wanted), source)
    rows.true('every body is closed', bool(bodies) and all(b.get('closed') is True for b in bodies),
              source)
    if part.kind != 'block':
        rail_rows(rows, part, boxes, faces)
    if part.kind != 'rail':
        for index in range(1, part.count + 1):
            block_rows(rows, part, index, boxes, faces)
    return rows


def check(part, design, out):
    name = 'crg-' + {'assembly': 'set'}.get(part.kind, part.kind)
    measurement = run_measure(design, [{'command': 'inspect.measure', 'params': {}}], out, name)[0]
    present = {b.get('name') for b in measurement.get('bodies', [])}
    queried = [n for n in face_names(part) if n in present]
    faces = {}
    if queried:
        replies = run_measure(design, [{'command': 'model.faces', 'params': {'body': n}}
                                       for n in queried], out, name)
        for body, reply in zip(queried, replies):
            faces[body] = (reply if isinstance(reply, dict) else reply[0])['faces']
    return evaluate(part, measurement, faces)
