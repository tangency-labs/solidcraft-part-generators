"""Independent QW measurements in XYZ (rail length along Y, rail base Z=0).

Every printed value comes from data/*.csv, never from the design tables. Rows
are measured from body bounds and from the cylinder and plane faces of the
built model. Unmeasured values and masses are declared GAP rows.
"""
from dataclasses import replace

from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .catalogue import BLOCK_PATTERNS, DIMENSIONS, read

TOL = .005
# Drawn, not printed: measured on the vector end views, each value with its own uncertainty.
DETAILS = {(r['model'], r['name']): r for r in read('flange-details.csv')}
# Height above the rail base where the bottom chamfer of the square block's side walls starts (drawn, pp.129).
CHAMFER_FOOT = {r['key']: r for r in read('sections.csv') if r['kind'] == 'block' and r['name'] == 's_p2z'}


def require_supported(part):
    """Special requests have no printed geometry."""
    if part.special_block or part.special_rail:
        raise ValueError('p.120 E is a special request: manufacturer dimensions required')
    if part.kind in ('rail', 'assembly') and part.mounting != 'R':
        raise ValueError('p.120 T bottom-mounted rail: no bottom-hole dimensions are printed')


def gap(rows, name, value, source, reason):
    rows.rows.append((GAP, name, value, '-', '', source, 'DECLARED GAP: ' + reason))


def bounds(body):
    box = (body or {}).get('bbox', {})
    return box.get('min'), box.get('max')


def floor_depths(faces, x, y, radius, top, bottom):
    """Depths below `top` of the horizontal plane faces centered on one hole axis."""
    depths = []
    for face in faces:
        normal, centre = face.get('plane_normal'), face.get('centroid')
        if not normal or not centre or abs(normal[2]) < .999:
            continue
        if abs(centre[0] - x) > radius or abs(centre[1] - y) > radius:
            continue
        if bottom + .01 < centre[2] < top - .01:
            depth = top - centre[2]
            if not any(abs(depth - d) < 1e-3 for d in depths):
                depths.append(depth)
    return sorted(depths)


def flange_depth(faces, point, diameter, top, bottom):
    """Measure the underside of an outer mounting flange at its access pocket.

    The access pocket is wider than the nominal mounting bore. Its ceiling
    can be trimmed asymmetrically by the outside profile, moving its centroid
    outside the nominal bore radius. Use the measured coaxial pocket radius
    to locate the access ceiling. Plane normals describe the supporting
    surface and need not follow the orientation of a trimmed face. The
    ceiling is the deepest horizontal face at this pocket; the shallower
    thread shoulder must not be mistaken for it. A lone shoulder plane
    cannot establish the access ceiling: CI observations at H - T are
    not measurements of T1. A coaxial pocket cylinder can establish its
    ceiling only when explicit face bounds report its upper extent.
    """
    pockets = [c['radius'] for c in hole_cylinders(faces)
               if abs(c['axis'][2]) > .999 and 2 * c['radius'] > diameter + .25
               and abs(c['origin'][0] - point[0]) < TOL
               and abs(c['origin'][1] - point[1]) < TOL]
    if not pockets:
        return None
    depths = floor_depths(faces, point[0], point[1], max(pockets), top, bottom)
    # A shoulder alone cannot establish the flange thickness. Both the
    # thread shoulder and the separate access ceiling must be observed.
    if len(depths) == 2:
        return depths[-1]
    # A trimmed cylindrical face's centroid is not its axial midpoint.
    # Only explicit face bounds establish the pocket's upper extent.
    ceilings = []
    for face in faces:
        cylinder = face.get('cylinder')
        lo, hi = bounds(face)
        if not cylinder:
            continue
        if (abs(cylinder['axis'][2]) < .999
                or 2 * cylinder['radius'] <= diameter + .25
                or abs(cylinder['origin'][0] - point[0]) >= TOL
                or abs(cylinder['origin'][1] - point[1]) >= TOL):
            continue
        if not lo or not hi:
            return None
        if (abs(lo[2] - bottom) <= TOL
                and bottom + .01 < hi[2] < top - .01):
            ceilings.append(hi[2])
        else:
            return None
    # Split faces must agree on their upper extent. Incomplete or conflicting
    # bounds do not justify replacing a missing ceiling with a shoulder.
    if ceilings and max(ceilings) - min(ceilings) <= TOL:
        return top - max(ceilings)
    return None


def with_side_bounds(faces, edges, box):
    """Give each full-width side face the extent of its own edges.

    SolidCraft reports no bounding box for a face, and the centroid of a side
    face moves with the screw holes in it. Straight edges in the side plane
    are exact, so they bound the face from the top chamfer to the step at T.
    """
    if not box:
        return faces
    lo, hi = box['min'], box['max']
    result = []
    for face in faces:
        normal, center = face.get('plane_normal'), face.get('centroid')
        if normal and center and abs(normal[0]) > .999 and min(abs(center[0] - lo[0]), abs(center[0] - hi[0])) < TOL:
            points = [point for edge in edges
                      for point in (edge.get('start'), edge.get('mid'), edge.get('end'))
                      if point and all(abs(q[0] - center[0]) < TOL for q in (edge['start'], edge['mid'], edge['end']))]
            if points:
                face = dict(face, bbox=dict(min=[min(q[i] for q in points) for i in range(3)],
                                            max=[max(q[i] for q in points) for i in range(3)]))
        result.append(face)
    return result


def side_depth(faces, lo, hi, sign):
    """Lower extent of the full-width X-normal side, within the steel body.

    Explicit bounds are necessary: a trimmed face centroid is not its extent.
    A bore floor or a chamfer cannot establish the side step.
    """
    middle = (lo[1] + hi[1]) / 2
    edge = hi[0] if sign > 0 else lo[0]
    zs = []
    for face in faces:
        normal, center = face.get('plane_normal'), face.get('centroid')
        low, high = bounds(face)
        if (normal and center and low and high and abs(normal[0]) > .999
                and abs(center[0] - edge) < TOL
                and low[1] <= middle <= high[1]
                and lo[2] + TOL < low[2] < hi[2] - TOL):
            zs.append(low[2])
    return hi[2] - min(zs) if zs else None


def flange_length(faces, lo, hi):
    """Length of the full-width side faces along the rail, or None unless both sides have one and agree.

    The wide flange belongs to the steel body, so this is L1 and not L.
    """
    spans = []
    for edge in (lo[0], hi[0]):
        ends = [bounds(face) for face in faces
                if face.get('plane_normal') and abs(face['plane_normal'][0]) > .999
                and abs(face['centroid'][0] - edge) < TOL and bounds(face)[0]]
        if not ends:
            return None
        spans.append((min(e[0][1] for e in ends), max(e[1][1] for e in ends)))
    if any(abs(a - b) > TOL for a, b in zip(*spans)):
        return None
    return spans[0][1] - spans[0][0]


def cap_width(faces, middle, length1, sign, rail_width):
    """Distance between the outermost X-normal faces of one end cap (the floors of the screw recesses lie further in)."""
    sides = {-1: set(), 1: set()}
    for face in faces:
        normal, center = face.get('plane_normal'), face.get('centroid')
        if (normal and center and abs(normal[0]) > .999 and abs(center[0]) > rail_width / 2 + 1
                and sign * (center[1] - middle) > length1 / 2):
            sides[1 if center[0] > 0 else -1].add(round(center[0], 4))
    return max(sides[1]) - min(sides[-1]) if sides[1] and sides[-1] else None


def center_hole_rows(rows, part, faces, points, top, bottom):
    """The middle column of a flange block: a short blind thread, then a wider pocket. T1 is the outer holes' depth."""
    if (part.model, 'center_thread') not in DETAILS:
        gap(rows, 'center hole thread depth', '-', 'S130 p.130',
            'not printed, and the shared view is not drawn at this size; modeled as deep as the outer holes')
        return
    for index, point in enumerate(points):
        want = {k: float(DETAILS[part.model, k]['value']) for k in ('center_thread', 'center_pocket_d', 'center_pocket_end')}
        row = DETAILS[part.model, 'center_thread']
        source = f"{row['source']} p.{row['page']}"
        note = f"measured from the drawing, +/- {row['uncertainty']} mm; not a printed dimension"
        depths = floor_depths(faces, point[0], point[1], 1, top, bottom) if point else []
        rows.eq(f'center hole {index+1} floor count', 2, len(depths), source, 'Thread end and pocket floor')
        rows.num(f'center hole {index+1} thread depth', want['center_thread'], depths[0] if len(depths) == 2 else None, TOL, source, note)
        rows.num(f'center hole {index+1} pocket floor depth', want['center_pocket_end'], depths[1] if len(depths) == 2 else None, TOL, source, note)
        wide = sorted(2 * c['radius'] for c in hole_cylinders(faces)
                      if point and abs(c['axis'][2]) > .999 and abs(c['origin'][0] - point[0]) < TOL
                      and abs(c['origin'][1] - point[1]) < TOL)
        rows.num(f'center hole {index+1} pocket diameter', want['center_pocket_d'], wide[-1] if len(wide) == 2 else None, TOL, source, note)


def side_underside(faces, lo, hi, sign):
    """Horizontal underside near the outer edge, excluding mounting axes."""
    width = hi[0] - lo[0]
    zs = []
    for face in faces:
        normal, center = face.get('plane_normal'), face.get('centroid')
        if (normal and center and abs(normal[2]) > .999
                and sign * center[0] > width * .4
                and abs(center[1] - (lo[1]+hi[1])/2) < .1*(hi[1]-lo[1])
                and lo[2] + TOL < center[2] < hi[2] - TOL):
            zs.append(center[2])
    return hi[2] - max(zs) if zs else None


def evaluate_rail(part, measurement, faces):
    require_supported(part)
    if part.kind != 'rail':
        raise ValueError('QW rail evaluation requires a rail')
    spec = {r['label']: r['value'] for r in DIMENSIONS if r['model'] == 'QWH' + part.size + 'CA'}
    source = 'S129 p.129; S128 p.128 Table 2-7-18'
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed rail', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    lo, hi = bounds(bodies[0] if len(bodies) == 1 else None)
    for label, axis, expected in [('WR', 0, float(spec['WR'])), ('rail length', 1, part.length),
                                  ('HR', 2, float(spec['HR']))]:
        rows.num(label, expected, hi[axis] - lo[axis] if lo and hi else None, TOL, source)
    rows.num('rail center X', 0, (hi[0] + lo[0]) / 2 if lo and hi else None, TOL,
             source, 'Assembly datum: rail centered on X=0')
    rows.num('rail base Z', 0, lo[2] if lo else None, TOL, source, 'Assembly datum: rail base Z=0')
    cylinders = [c for c in hole_cylinders(faces) if abs(c['axis'][2]) > .999]
    # The end view labels WB between TWO longitudinal mounting rows; p.128
    # calls the number of bores 2 x n.
    expected = [(x, y) for x in (-float(spec['WB']) / 2, float(spec['WB']) / 2) for y in part.rail_holes()]
    by_position = {}
    for cylinder in cylinders:
        key = tuple(round(v, 5) for v in cylinder['origin'][:2])
        by_position.setdefault(key, []).append(cylinder)
    actual = sorted(by_position.items())
    rows.eq('mounting position count (2 x n)', len(expected), len(actual), source)
    centres = []
    for i, (expected_x, expected_y) in enumerate(expected):
        group = sorted(actual[i][1], key=lambda c: c['radius']) if i < len(actual) else []
        rows.eq(f'coaxial bore surfaces {i+1}', 2, len(group), source)
        for index, label in enumerate(('d', 'D')):
            cylinder = group[index] if len(group) == 2 else None
            rows.num(f'{label} diameter {i+1}', float(spec[label]),
                     2 * cylinder['radius'] if cylinder else None, TOL, source)
            origin = cylinder['origin'] if cylinder else None
            rows.num(f'{label} hole {i+1} center X', expected_x, origin[0] if origin else None, TOL, source)
            rows.num(f'{label} hole {i+1} from end', expected_y,
                     origin[1] - lo[1] if origin and lo else None, TOL, source)
        centre = group[0]['origin'] if len(group) == 2 else None
        centres.append(centre)
        depths = (floor_depths(faces, centre[0], centre[1], float(spec['D']) / 2, hi[2], lo[2])
                  if centre and lo and hi else [])
        rows.num(f'h counterbore {i+1}', float(spec['h']), depths[0] if len(depths) == 1 else None, TOL, source)
    n = len(part.rail_holes())
    for i in range(n):
        left, right = centres[i], centres[n + i]
        rows.num(f'WB {i+1}', float(spec['WB']), right[0] - left[0] if left and right else None, TOL, source)
    end = part.rail_holes()[0]
    for side in range(2):
        for i in range(n - 1):
            first, second = centres[side * n + i:side * n + i + 2]
            rows.num(f'P row {side+1} interval {i+1}', float(spec['P']),
                     second[1] - first[1] if first and second else None, TOL, source)
        first, last = centres[side * n], centres[(side + 1) * n - 1]
        rows.num(f'E row {side+1} start', end, first[1] - lo[1] if first and lo else None, TOL, source)
        rows.num(f'E row {side+1} finish', end, hi[1] - last[1] if last and hi else None, TOL, source)
    gap(rows, 'rail mass kg/m', spec['rail_kg_m'], source, 'no cited material density; mass not calculated')
    rows.rows.extend(support_rows(part).rows)
    return rows


def evaluate_block(part, measurement, faces, nipple=None):
    """One block body (and its grease fitting body) in the rail-base datum."""
    require_supported(part)
    if part.kind != 'block':
        raise ValueError('QW block evaluation requires a block code')
    rows = Rows()
    spec = part.spec
    flange = part.model.startswith('QWW')
    source = 'S130 p.130' if flange else 'S129 p.129'
    bodies = measurement.get('bodies', [])
    rows.eq('one closed block', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    lo, hi = bounds(bodies[0] if len(bodies) == 1 else None)
    ok = bool(lo and hi)
    top = hi[2] if ok else None
    middle = (lo[1] + hi[1]) / 2 if ok else None
    option = next((o for o in part.options if o in ('ZZ', 'DD', 'KK')), 'SS')
    rows.num('W', float(spec['W']), hi[0] - lo[0] if ok else None, TOL, source)
    if option == 'SS':
        rows.num('L', float(spec['L']), hi[1] - lo[1] if ok else None, TOL, source)
    else:
        rows.num('protected block length ' + option, float(part.protection['length']),
                 hi[1] - lo[1] if ok else None, TOL, 'S126 p.126')
        gap(rows, 'L', spec['L'], source, 'base block length obscured by selected protection')
    rows.num('H', float(spec['H']), top, TOL, source)
    rows.num('H1', float(spec['H1']), lo[2] if ok else None, TOL, source)

    # End-cap joint walls: the two inner Y-normal walls of the grooves are L1 apart. On a flange block the
    # groove wall continues in the flange's own end face, so the length of the wide flange is measured instead.
    walls = []
    for face in faces:
        normal, centre = face.get('plane_normal'), face.get('centroid')
        if ok and normal and centre and abs(normal[1]) > .999 and top - .25 < centre[2] < top - .001:
            if not any(abs(centre[1] - y) < 1e-3 for y in walls):
                walls.append(centre[1])
    walls.sort()
    length1 = walls[2] - walls[1] if len(walls) == 4 else None
    if flange:
        length1 = flange_length(faces, lo, hi) if ok else None
    rows.num('L1', float(spec['L1']), length1, TOL, source,
             'Length of the full-width flange' if flange else '')
    if flange:
        row = DETAILS[part.model, 'cap_width']
        note = ('measured from the drawing' if row['status'] == 'measured'
                else 'drawn cap of the square block of this size; the flange view is not drawn at this size')
        for name, sign in (('front', -1), ('back', 1)):
            rows.num('end cap width ' + name, float(row['value']),
                     cap_width(faces, middle, float(spec['L1']), sign, float(spec['WR'])) if ok else None, TOL,
                     f"{row['source']} p.{row['page']}", f"{note}, +/- {row['uncertainty']} mm; not a printed dimension")

    # Mounting holes: threaded (nominal) cylinders along Z.
    diameter = float(spec['M'].split('x')[0][1:])
    holes = sorted((h for h in hole_cylinders(faces)
                    if abs(h['axis'][2]) > .999 and abs(2 * h['radius'] - diameter) < .25),
                   key=lambda h: (round(h['origin'][1], 4), h['origin'][0]))
    count = int(BLOCK_PATTERNS[part.model]['hole_count'])
    per_row = count // 2
    rows.eq('nominal mounting hole count', count, len(holes), source)
    valid = len(holes) == count and ok
    centres = [h['origin'] for h in holes] if valid else [None] * count
    for i in range(count):
        rows.num(f'M nominal diameter {i+1}', diameter, 2 * holes[i]['radius'] if valid else None, TOL, source)
        point = centres[i]
        depths = floor_depths(faces, point[0], point[1], diameter / 2, top, lo[2]) if point else []
        if not flange:
            rows.num(f'l thread depth {i+1}', float(spec['M'].split('x')[1]),
                     depths[0] if depths else None, TOL, source)
    # Left and right are as seen from the grease nipple end. The nipple is at -Y, so the viewer's left is -X and the right is +X.
    # Only the left wall steps in below T; the right one stays at W/2 down to its bottom chamfer.
    for side, sign in [('left', -1), ('right', 1)]:
        depth = side_depth(faces, lo, hi, sign) if ok else None
        if sign < 0:
            rows.num('T side left, seen from the nipple end (-X)', float(spec['T']), depth, TOL, source,
                     'Top face to lower edge of full-width side face, away from bores')
        else:
            if flange:
                drawn = DETAILS[part.model, 'edge_chamfer']
                reach = float(spec['T1']) - float(drawn['value'])
            else:
                drawn = CHAMFER_FOOT[part.model]
                reach = float(spec['H']) - float(drawn['value'])
            rows.num('right side flush with W/2, seen from the nipple end (+X)', reach, depth, TOL,
                     f"{drawn['source']} p.{drawn['page']}",
                     'Top face to lower edge of the full-width side face: no step at T on this side; drawn, not a printed dimension')
        if flange:
            underside = side_underside(faces, lo, hi, sign) if ok else None
            rows.num('T1 underside ' + side, float(spec['T1']), underside, TOL, source)
    for line in range(2):
        left, right = centres[line * per_row], centres[(line + 1) * per_row - 1]
        rows.num(f'B row {line+1}', float(spec['B']), right[0] - left[0] if valid else None, TOL, source)
        for side, value in [('left', left[0] - lo[0] if valid else None),
                            ('right', hi[0] - right[0] if valid else None)]:
            rows.num(f'B1 {side} row {line+1}', float(spec['B1']), value, TOL, source)
        for column in range(1, per_row):
            point = centres[line * per_row + column]
            rows.num(f'mounting row alignment {line+1}.{column+1}', 0,
                     point[1] - left[1] if valid else None, TOL, source)
    for column in range(per_row):
        first, last = centres[column], centres[per_row + column]
        rows.num(f'C column {column+1}', float(spec['C']), last[1] - first[1] if valid else None, TOL, source)
        rows.num(f'mounting column alignment {column+1}', 0, last[0] - first[0] if valid else None, TOL, source)
    rows.num('mounting pattern centered on block', 0,
             sum(c[1] for c in centres) / count - middle if valid else None, TOL, source,
             'Drawn-only: the side view centers C on L')
    if flange and per_row == 3:
        center_hole_rows(rows, part, faces, [centres[1], centres[4]], top, lo[2] if ok else None)
    if per_row == 3:
        rows.num('middle mounting column X', 0, centres[1][0] if valid else None, TOL, source,
                 'Drawn-only: the plan view centers the middle column')
    spacing = (centres[per_row][1] - centres[0][1]) if valid else None

    # Side screw holes (axis X) locate K2 and H3.
    sides = sorted((h for h in hole_cylinders(faces) if abs(h['axis'][0]) > .999),
                   key=lambda h: h['origin'][1])
    # A hole on each face shares one axis line: two representatives, one per end.
    rows.eq('side screw axis count', 2, len(sides), source)
    for i in range(2):
        point = sides[i]['origin'] if len(sides) == 2 else None
        # Sorted axes must occupy opposite ends. Absolute distances alone
        # would accept two different-radius axes at the same end.
        sign = -1 if i == 0 else 1
        offset = sign * (point[1] - middle) if point and ok else None
        if flange:
            # The recess is cut into the narrower cap: its wall lies inside the cap's side faces.
            walls_x = [abs(f['centroid'][0]) for f in faces if f.get('cylinder') and f.get('centroid')
                       and abs(f['cylinder']['axis'][0]) > .999 and point and abs(f['centroid'][1] - point[1]) < .5]
            rows.true(f'side screw hole {i+1} in the end cap',
                      bool(walls_x) and max(walls_x) < float(DETAILS[part.model, 'cap_width']['value']) / 2,
                      f"{DETAILS[part.model, 'cap_width']['source']} p.{DETAILS[part.model, 'cap_width']['page']}")
        rows.num(f'H3 end {i+1}', float(spec['H3']), top - point[2] if point and ok else None, TOL, source)
        rows.num(f'K2 end {i+1}', float(spec['K2']),
                 offset - length1 / 2 if offset is not None and length1 is not None else None, TOL, source)

    # Top ports have Z axes on the block center line; K1 starts at the mounting row.
    ports = sorted((h for h in hole_cylinders(faces)
                    if abs(h['axis'][2]) > .999 and abs(h['origin'][0]) < TOL
                    and ok and abs(h['origin'][1] - middle) > float(spec['L1']) / 2),
                   key=lambda h: h['origin'][1])
    expected = 0 if spec['K1'] == '-' else 2
    rows.eq('top port count', expected, len(ports), source)
    for i in range(expected):
        point = ports[i]['origin'] if len(ports) == expected else None
        sign = -1 if i == 0 else 1
        offset = sign * (point[1] - middle) if point and ok else None
        rows.num(f'K1 end {i+1}', float(spec['K1']),
                 offset - spacing / 2 if offset is not None and spacing is not None else None,
                 TOL, source)

    low, high = bounds(nipple)
    fitted = bool(low and high and ok)
    rows.true('closed grease fitting', bool(nipple and nipple.get('closed')),
              'Model integrity; grease fitting appearance is approximate')
    rows.num('grease fitting center X', 0, (low[0] + high[0]) / 2 if fitted else None,
             TOL, source, 'Model integrity; end fitting centered on the block')
    rows.num('grease fitting end contact', 0, high[1] - lo[1] if fitted else None,
             TOL, source, 'Model integrity; end fitting meets the block end face')
    rows.num('G', float(spec['G']), lo[1] - low[1] if fitted else None, TOL, source)
    rows.num('H2', float(spec['H2']), top - (low[2] + high[2]) / 2 if fitted else None, TOL, source)

    gap(rows, 'N', spec['N'], source, 'assembly dimension: measured on rail-with-blocks codes')
    gap(rows, 'block_kg', spec['block_kg'], source, 'no cited material density or block material composition')
    rows.rows.extend(auxiliary_rows(part).rows)
    return rows


def evaluate_assembly(part, rail, blocks):
    """rail = (measurement, faces); blocks = [(measurement, faces, nipple body)]."""
    require_supported(part)
    if part.kind != 'assembly':
        raise ValueError('QW assembly evaluation requires an assembly code')
    rows = Rows()
    source = 'S129 p.129' if part.model.startswith('QWH') else 'S130 p.130'
    rows.eq('assembly block count', part.count, len(blocks), 'S120 p.120')
    rail_part = replace(part, kind='rail', model='', count=0, options=())
    rail_rows = evaluate_rail(rail_part, rail[0], rail[1])
    rows.rows.extend((r[0], 'rail: ' + r[1], *r[2:]) for r in rail_rows.rows)
    rail_bodies = rail[0].get('bodies', [])
    rail_lo, rail_hi = bounds(rail_bodies[0] if len(rail_bodies) == 1 else None)
    block_part = replace(part, kind='block', length=0, count=0)
    previous_end = None
    for index, (measurement, faces, nipple) in enumerate(blocks):
        prefix = f'block {index+1}: '
        checked = evaluate_block(block_part, measurement, faces, nipple)
        rows.rows.extend((r[0], prefix + r[1], *r[2:]) for r in checked.rows if r[1] != 'N')
        bodies = measurement.get('bodies', [])
        lo, hi = bounds(bodies[0] if len(bodies) == 1 else None)
        valid = bool(lo and hi and rail_lo and rail_hi)
        if index:
            rows.true(prefix + 'separate from previous block',
                      bool(lo and previous_end is not None and lo[1] >= previous_end - TOL),
                      'Assembly integrity; block spacing is a display choice, not a catalog dimension')
        previous_end = hi[1] if hi else None
        # Assembly heights use the measured rail base, rather than assuming
        # the rail still occupies the recipe's Z=0 datum.
        for label, height in (('H', hi[2] if valid else None),
                              ('H1', lo[2] if valid else None)):
            rows.num(prefix + label + ' above rail base', float(part.spec[label]),
                     height - rail_lo[2] if valid else None, TOL, source)
        # N is the side overhang relative to the actual rail sides.
        for side, measured in (('left', rail_lo[0] - lo[0] if valid else None),
                               ('right', hi[0] - rail_hi[0] if valid else None)):
            rows.num(prefix + 'N ' + side, float(part.spec['N']), measured, TOL, source)
        rows.true(prefix + 'within the rail length',
                  valid and lo[1] >= rail_lo[1] - TOL and hi[1] <= rail_hi[1] + TOL, 'S120 p.120')
    return rows


def support_rows(part):
    """Installation limits describe the unmodeled mating supports, not part rounds."""
    rows = Rows()
    spec = next(r for r in read('mounting.csv') if r['size'] == part.size)
    labels = ('r1_max', 'E1') if part.kind == 'rail' else ('r2_max', 'E2')
    for label in labels:
        gap(rows, 'support ' + label, spec[label], spec['source'] + ' p.' + spec['page'],
            'mating support is not modeled; installation limit, not an inserted-part dimension')
    return rows


def auxiliary_rows(part):
    """Printed accessory dimensions of parts that are not modeled: never a pass.

    Installation shoulders and corner limits on p.127 belong to the mating
    support, not the inserted part.
    """
    rows = support_rows(part)
    if part.kind == 'rail':
        return rows
    for filename, labels in [('lubrication.csv', ('oring_do', 'oring_width', 'Tmax')),
                             ('seals.csv', ('t1', 't2'))]:
        for spec in read(filename):
            if spec['size'] != part.size:
                continue
            source = spec['source'] + ' p.' + spec['page']
            for label in labels:
                reason = 'accessory feature not modeled'
                if label == 'oring_width':
                    reason += '; printed tolerance +/-' + spec['oring_tolerance'] + ' mm'
                gap(rows, label, spec[label], source, reason)
    gap(rows, 'maximum protection projection length', part.protection['max_length'], 'S126 p.126',
        'screw and lip projection not modeled')
    return rows


def body_names(part):
    """Body names of the inserted design: the pattern numbers copies (2), (3), ..."""
    suffix = [''] + [f' ({i})' for i in range(2, part.count + 1)]
    return [('Block' + s, 'Nipple' + s) for s in suffix]


def check(part, design, out):
    require_supported(part)
    if part.kind == 'block':
        names = ['Block']
    else:
        names = ['Rail'] + [block for block, _ in body_names(part)]
    commands = [{'command': 'inspect.measure', 'params': {}}]
    commands += [{'command': 'model.faces', 'params': {'body': name}} for name in names]
    steel = [name for name in names if name != 'Rail']
    commands += [{'command': 'model.edges', 'params': {'body': name}} for name in steel]
    result = run_measure(design, commands, out, 'qw')
    bodies = {b.get('name'): b for b in result[0].get('bodies', [])}
    faces = {name: reply['faces'] for name, reply in zip(names, result[1:])}
    for name, reply in zip(steel, result[1 + len(names):]):
        faces[name] = with_side_bounds(faces[name], reply['edges'], bodies.get(name, {}).get('bbox'))

    def only(name):
        return {'bodies': [bodies[name]] if name in bodies else []}

    if part.kind == 'block':
        return evaluate_block(part, only('Block'), faces['Block'], bodies.get('Nipple'))
    blocks = [(only(block), faces[block], bodies.get(nipple)) for block, nipple in body_names(part)]
    return evaluate_assembly(part, (only('Rail'), faces['Rail']), blocks)
