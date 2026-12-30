"""Measure an inserted support unit against the catalog tables.

Every value is read from the model's body bounds and faces; data/ gives only the expected side of each row. A missing body or face
fails its rows. X runs along the shaft from the lead screw face of the fixed unit; left and right are as seen from the stop plate end
(+X), so the viewer's right is +Y: the clamp screw is tapped and the relief arc is cut on that side.
"""
from runtime.check import GAP, Rows, run_measure, hole_cylinders
from .catalogue import ACCESSORY, BODY, PLATES, SUPPORT, UNITS, num

TOL = .005
SCREWS = 10.0          # half the printed 20 mm screw spacing
M6 = 6.0               # the printed thread of the unit's face screws and of the clamp screw
OFF_AXIS = 1.0         # how far the slot and the relief arc can move the nut recess floor's centroid (under 0.4 as drawn)
NUT = 'Bearing nut (appearance, approximate)'


def cite(row):
    return f"{row['source']}, MISUMI 2019 US, p.{row['page']}"


def body_names(part):
    """Bodies the inserted part must have, and nothing else."""
    if part.kind == 'support':
        return ['Housing', 'Bearing']
    names = ['Housing', 'Bearing 1', 'Bearing 2', 'Collar', NUT]
    if part.variant != 'N':
        names.append('Stop plate')
    if part.set:
        names += ['Support side housing', 'Support side bearing']
    return names


def sub(a, b):
    return None if a is None or b is None else a - b


def span(box, axis):
    return box['max'][axis] - box['min'][axis] if box else None


def side(box, end, axis):
    return box[end][axis] if box else None


def body_min(box):
    return box['min'][0] if box else 0


def body_max(box):
    return box['max'][0] if box else 0


def along(faces, axis):
    return [c for c in hole_cylinders(faces) if abs(c['axis'][axis]) > .999999]


def planes(faces):
    # SolidCraft gives a normal for a piece of a cylinder too, so the surface type says which faces are flat.
    return [(f['plane_normal'], f['centroid']) for f in faces
            if f.get('surface_type', 'plane') == 'plane' and f.get('plane_normal') and f.get('centroid')]


def closest(values, wanted):
    values = [v for v in values if v is not None]
    return min(values, key=lambda v: abs(v - wanted), default=None)


def worst(values, wanted):
    values = [v for v in values if v is not None]
    return max(values, key=lambda v: abs(v - wanted), default=None)


def bores(faces, axis, radius, at=None):
    """Origins of the cylinders of one radius along an axis; `at` also fixes (coordinate, value) pairs of the axis."""
    found = [c['origin'] for c in along(faces, axis) if abs(c['radius'] - radius) < TOL]
    for index, value in at or ():
        found = [o for o in found if abs(o[index] - value) < TOL]
    return found


def flats(faces, normal_axis, direction, near):
    """Positions along one axis of the planes facing one way whose centroid lies near (coordinate, value, radius) pairs."""
    return [c[normal_axis] for n, c in planes(faces) if direction*n[normal_axis] > .999999
            and all(abs(c[i] - v) <= r for i, v, r in near)]


def outline_rows(rows, tag, spec, body, faces, thickness, label):
    """The T outline both sides share: A, B, C, J, h, F, d and the thickness."""
    source = cite(spec)
    rows.num(f'{tag}{label}, thickness along the shaft', thickness, span(body, 0), TOL, source)
    rows.num(f'{tag}A', num(spec, 'A'), span(body, 1), TOL, source)
    rows.num(f'{tag}B', num(spec, 'B'), side(body, 'max', 2), TOL, source)
    rows.num(f'{tag}base datum', 0, side(body, 'min', 2), TOL, source)
    rows.num(f'{tag}block on the shaft center plane', 0, (body['min'][1] + body['max'][1])/2 if body else None, TOL, source)
    top, low = side(body, 'max', 2), side(body, 'min', 2)
    for name, way in (('left (-Y)', -1), ('right (+Y)', 1)):
        walls = [way*c[1] for n, c in planes(faces) if way*n[1] > .999999 and body and c[2] > num(spec, 'J') + TOL]
        rows.num(f'{tag}{name} boss wall at C/2', num(spec, 'C')/2, closest(walls, num(spec, 'C')/2), TOL, source)
        shoulders = [c[2] for n, c in planes(faces) if n[2] > .999999 and way*c[1] > num(spec, 'C')/2 and body and c[2] < top - TOL
                     and c[2] > low + TOL]
        rows.num(f'{tag}{name} shoulder J', num(spec, 'J'), closest(shoulders, num(spec, 'J')), TOL, source)
    holes = sorted(bores(faces, 2, num(spec, 'd')/2), key=lambda o: o[1])
    rows.eq(f'{tag}mounting holes', 2, len(holes), source)
    rows.num(f'{tag}F', num(spec, 'F'), holes[-1][1] - holes[0][1] if len(holes) > 1 else None, TOL, source)
    rows.num(f'{tag}mounting holes centered across', 0, holes[-1][1] + holes[0][1] if len(holes) > 1 else None, TOL, source)
    rows.num(f'{tag}mounting holes at mid thickness', 0,
             worst([o[0] - (body['min'][0] + body['max'][0])/2 for o in holes] if body else [], 0), TOL, source)
    rows.eq(f'{tag}mounting holes go through', 0, len([1 for o in holes for way in (-1, 1) for z in
            flats(faces, 2, way, ((0, o[0], num(spec, 'd')/2), (1, o[1], num(spec, 'd')/2))) if body and low + TOL < z < num(spec, 'J') - TOL]),
            source)


def bearing_rows(rows, tag, name, box, faces, start, q, spec, source_row):
    """One bearing as a plain ring: V, U and the shaft bore, at its place along the shaft."""
    source = cite(source_row)
    rows.num(f'{tag}{name} outer diameter V', num(spec, 'V'), span(box, 1), TOL, source)
    rows.num(f'{tag}{name} width U', num(spec, 'U'), span(box, 0), TOL, source)
    rows.num(f'{tag}{name} position', start, side(box, 'min', 0), TOL, source)
    rows.num(f'{tag}{name} bore Q', q, min((2*c['radius'] for c in along(faces, 0)), default=None), TOL, source)
    rows.num(f'{tag}{name} height h', num(spec, 'h'), (box['min'][2] + box['max'][2])/2 if box else None, TOL, source)


def unit_thread_rows(rows, part, threads):
    """The two M6 threads of the fixed unit run the printed depth from the stop plate face."""
    unit = UNITS[part.q]
    source, face, depth, high = cite(unit), num(unit, 'L'), BODY['tap_depth'], num(unit, 'h') - num(unit, 'H')
    for y in (-BODY['tap_pitch']/2, BODY['tap_pitch']/2):
        name = f'M6 thread at y {y:g}: '
        found = [t for t in threads if abs(t['axis'][0]) > .999999 and abs(t['axis_point'][1] - y) < TOL and abs(t['axis_point'][2] - high) < TOL]
        rows.eq(name + 'size', 'M6', ', '.join(str(t.get('designation')) for t in found) or 'none', source)
        inner, outer = sorted(found[0]['axis_point'][0] + found[0]['axis'][0]*found[0][k] for k in ('start', 'end')) if len(found) == 1 else (None, None)
        rows.num(name + 'starts at the stop plate face', face, outer, .01, source)
        rows.num(name + 'depth', depth, sub(outer, inner), .01, source)


def fixed_rows(rows, part, boxes, faces):
    unit, seat, extra = UNITS[part.q], SUPPORT[part.q], ACCESSORY[part.q]
    source, seat_source, extra_source = cite(unit), cite(seat) + ', same bearing type', cite(extra)
    body, hf = boxes.get('Housing'), faces.get('Housing', [])
    q, h, length, lead, width = float(part.q), num(unit, 'h'), num(unit, 'L'), num(unit, 'l'), num(seat, 'U')
    outline_rows(rows, '', unit, body, hf, length, 'L')
    pocket = lead + 2*width
    bore = bores(hf, 0, num(seat, 'V')/2, ((1, 0), (2, h)))
    rows.eq('bearing seat V on the axis h', 1, len(bore), seat_source)
    step = flats(hf, 0, -1, ((1, 0, .01), (2, h, .01)))
    rows.num('seat depth from the lead screw face, l + 2 U', pocket, closest(step, pocket), TOL, source)
    holes = sorted((c['origin'] for c in along(hf, 0) if c['radius'] < M6/2), key=lambda o: o[1])      # any tap drill
    depth = BODY['tap_depth']
    rows.eq('M6 screw holes', 2, len(holes), source)
    rows.num('M6 spacing', BODY['tap_pitch'], holes[-1][1] - holes[0][1] if len(holes) > 1 else None, TOL, source)
    rows.num('H below the shaft axis', num(unit, 'H'), worst([h - o[2] for o in holes], num(unit, 'H')), TOL, source)
    floors = [flats(hf, 0, 1, ((1, o[1], M6/2), (2, o[2], M6/2))) for o in holes]
    rows.eq('M6 holes end inside, open at the stop plate face', 2, sum(bool(f) for f in floors), source)
    rows.num('M6 depth from the stop plate face', depth, worst([length - x for f in floors for x in f], depth), TOL, source)
    for i in (1, 2):
        name = f'Bearing {i}'
        bearing_rows(rows, '', name, boxes.get(name), faces.get(name, []), lead + (i - 1)*width, q, {**seat}, seat)
    collar, nut = boxes.get('Collar'), boxes.get(NUT)
    rows.num('collar position', pocket, side(collar, 'min', 0), TOL, extra_source)
    rows.num('collar OD', num(extra, 'collar_od'), span(collar, 1), TOL, extra_source)
    rows.num('collar thickness', num(extra, 'collar_t'), span(collar, 0), TOL, extra_source)
    rows.num('collar ID', q, min((2*c['radius'] for c in along(faces.get('Collar', []), 0)), default=None), TOL, extra_source)
    rows.num('nut starts at the collar', pocket + num(extra, 'collar_t'), side(nut, 'min', 0), TOL, extra_source)
    rows.num('nut ends at l + l1', lead + num(unit, 'l1'), side(nut, 'max', 0), TOL, source)
    for name in ('bore behind the bearings', 'M6 tap drill'):
        rows.rows.append((GAP, name, "not printed", "-", "", source, "appearance, approximate; never checked"))


def clamp_thread_row(rows, part, threads, width, slot, high, source):
    """p.822 draws the M6 thread of the clamp screw from the side face to the slit, without a length: compared with our drawing."""
    found = [t for t in threads if abs(t['axis'][1]) > .999999 and abs(t['axis_point'][2] - high) < TOL]
    ends = sorted(found[0]['axis_point'][1] + found[0]['axis'][1]*found[0][k] for k in ('start', 'end')) if len(found) == 1 else None
    right = ends is not None and found[0].get('designation') == 'M6' and abs(ends[0] - slot/2) <= .01 and abs(ends[1] - width/2) <= .01
    rows.rows.append((GAP if right else False, 'clamp screw thread M6 from the slit to the side face', f'{slot/2:g} to {width/2:g}',
                      f'{ends[0]:.3f} to {ends[1]:.3f}' if ends else '-', '+-0.01', source,
                      'worked out from the catalog drawing, (width - slit) / 2, not printed as a value: compared with our drawing; a thread that stops short fails'))


def plate_rows(rows, part, boxes, faces, threads):
    unit, plate, extra = UNITS[part.q], PLATES[part.variant], ACCESSORY[part.q]
    source = cite(plate)
    body, pf = boxes.get('Stop plate'), faces.get('Stop plate', [])
    length, thick, h = num(unit, 'L'), num(unit, 'R'), num(unit, 'h')
    width = num(plate, 'width')
    top = num(unit, plate['top_from']) if plate['top_from'] else num(plate, 'bottom') + num(plate, 'height')
    rows.num('plate starts at the unit face', length, side(body, 'min', 0), TOL, cite(unit))
    rows.num('R', thick, span(body, 0), TOL, cite(unit))
    rows.num('plate width', width, span(body, 1), TOL, source)
    rows.num('plate bottom 1 above the base', num(plate, 'bottom'), side(body, 'min', 2), TOL, source)
    rows.num('plate top', top, side(body, 'max', 2), TOL, source)
    bottom = num(plate, 'bottom')
    holes = sorted(bores(pf, 0, num(plate, 'hole_d')/2, ((2, bottom + num(plate, 'screw_up')),)), key=lambda o: o[1])
    rows.eq('plate screw holes 9 above the bottom', 2, len(holes), source)
    rows.num('plate screw spacing', num(plate, 'screw_pitch'), holes[-1][1] - holes[0][1] if len(holes) > 1 else None, TOL, source)
    rows.num('screws meet the M6 holes of the unit', h - num(unit, 'H'), bottom + num(plate, 'screw_up') if holes else None, TOL, source)
    cbore = num(plate, 'cbore_d')/2
    heads = bores(pf, 0, cbore, ((2, bottom + num(plate, 'screw_up')),))
    rows.eq('counterbores', 2, len(heads), source)
    floors = [flats(pf, 0, 1, ((1, o[1], cbore), (2, o[2], cbore))) for o in heads]
    rows.num('counterbore depth from the outer face', num(plate, 'cbore_depth'),
             worst([length + thick - x for f in floors for x in f], num(plate, 'cbore_depth')), TOL, source)
    rows.eq('shaft bore E on the axis', 1, len(bores(pf, 0, num(unit, 'E')/2, ((1, 0), (2, h)))), cite(unit))
    # The recess floor: the plane inside the plate facing the unit, around the axis. The 2 mm slot above the shaft bore cuts it on
    # every plate (and the relief arc, except on LP), so its centroid is off the axis by a few tenths.
    floor = [x for x in flats(pf, 0, -1, ((1, 0, OFF_AXIS), (2, h, OFF_AXIS)))
             if body_min(body) + TOL < x < body_max(body) - TOL]
    seen = '' if floor else 'planes facing -X: ' + '; '.join(
        f'x={c[0]:.3f} y={c[1]:.3f} z={c[2]:.3f}' for n, c in planes(pf) if -n[0] > .999999)
    rows.num('nut recess ends at l + l1', num(unit, 'l') + num(unit, 'l1'),
             closest(floor, num(unit, 'l') + num(unit, 'l1')), TOL, cite(unit), seen)
    for name, way in (('left', -1), ('right', 1)):
        walls = flats(pf, 1, -way, ((2, (h + top)/2, top - h), (1, way*num(plate, 'slot_w')/2, 1.5)))
        rows.num(f'slot {name} wall', way*num(plate, 'slot_w')/2, closest(walls, way*num(plate, 'slot_w')/2), TOL, source)
    up = float(plate['clamp_up'] or unit['G'])
    # the two halves of the clamp screw share an axis line, so their side is read from the face centroid, not the cylinder origin
    screws = [(f['cylinder'], f['centroid']) for f in pf if f.get('cylinder') and f.get('centroid') and abs(f['cylinder']['axis'][1]) > .999999]
    tapped = [(c['origin'], m) for c, m in screws if c['radius'] < M6/2]     # any tap drill
    clear = [(c['origin'], m) for c, m in screws if c['radius'] > M6/2]
    for name, found, way in (('clamp screw tapped on the right (+Y)', tapped, 1), ('clamp screw clearance on the left (-Y)', clear, -1)):
        right = any(way*m[1] > 0 for o, m in found) and not any(way*m[1] < 0 for o, m in found)
        rows.rows.append((GAP if right else False, name, 'yes', 'yes' if right else 'no', '', source,
                          'the page draws the same lines on both sides of the slit and its M6 points at the right: our reading, not a catalog value'))
    clamp_thread_row(rows, part, threads, width, num(plate, 'slot_w'), h + up, source)
    rows.num('clamp screw above the shaft axis', up, worst([o[2] - h for o, m in tapped + clear], up), TOL, source)
    radius, gap = num(plate, 'notch_r'), float(plate['notch_gap'] or unit['X'])
    arcs = [o for o in bores(pf, 0, radius, ((2, h),)) if abs(o[1]) > TOL]      # the nut recess is on the axis
    rows.eq('relief arc on the right (+Y) side face', 1, len([o for o in arcs if o[1] > 0]), source)
    rows.num('web between the bore E and the relief arc', gap, worst([o[1] - radius - num(unit, 'E')/2 for o in arcs], gap), TOL, source)
    if part.variant in ('CP', 'LP'):
        pins = [c['origin'] for c in along(pf, 0) if abs(c['origin'][1]) < TOL and c['origin'][2] > h + TOL]    # above the shaft bore
        rows.num('indicator pin hole above the shaft axis', num(plate, 'pin_up'),
                 worst([o[2] - h for o in pins], num(plate, 'pin_up')), TOL, source)
    hidden = ['nut recess diameter', 'clamp screw clearance and tap drill']
    if part.variant in ('CP', 'LP'):
        hidden.append('indicator pin hole diameter')
    for name in hidden:
        rows.rows.append((GAP, name, "not printed", "-", "", source, "appearance, approximate; never checked"))


def support_rows(rows, part, tag, names, boxes, faces):
    spec = SUPPORT[part.q]
    source = cite(spec)
    body, hf = boxes.get(names[0]), faces.get(names[0], [])
    outline_rows(rows, tag, spec, body, hf, num(spec, 'T'), 'T')
    bore = bores(hf, 0, num(spec, 'V')/2, ((1, 0), (2, num(spec, 'h'))))
    rows.eq(f'{tag}bearing bore V through', 1, len(bore), source)
    # A floor closing the bore lies between the two end faces, across the axis. The end faces are centered too, and are no floor.
    across = ((1, 0, num(spec, 'V')/2), (2, num(spec, 'h'), num(spec, 'V')/2))
    closing = [x for way in (-1, 1) for x in flats(hf, 0, way, across) if body_min(body) + TOL < x < body_max(body) - TOL]
    rows.eq(f'{tag}no floor in the bearing bore', 0, len(closing), source)
    start = (body['min'][0] if body else 0) + num(spec, 'N')
    bearing_rows(rows, tag, names[1], boxes.get(names[1]), faces.get(names[1], []), start, float(part.q), spec, spec)


def evaluate(part, measurement, faces, threads):
    """measurement: the inspect.measure reply; faces: {body name: face list}; threads: the model.threads list."""
    rows = Rows()
    source = cite(part.spec)
    bodies = measurement.get('bodies', [])
    boxes = {b.get('name'): b.get('bbox') for b in bodies}
    wanted = body_names(part)
    rows.eq('body count', len(wanted), len(bodies), source)
    rows.true('every expected body is present', all(boxes.get(n) for n in wanted), source)
    rows.true('every body is closed', bool(bodies) and all(b.get('closed') is True for b in bodies), source)
    if part.kind == 'support':
        support_rows(rows, part, '', ('Housing', 'Bearing'), boxes, faces)
        return rows
    fixed_rows(rows, part, boxes, faces)
    unit_thread_rows(rows, part, threads)
    if part.variant != 'N':
        plate_rows(rows, part, boxes, faces, threads)
    if part.set:
        support_rows(rows, part, 'support side ', ('Support side housing', 'Support side bearing'), boxes, faces)
        rows.true('support side stands clear of the fixed side',
                  bool(boxes.get('Support side housing')) and boxes['Support side housing']['max'][0] < 0, source)
    return rows


def check(part, design, out):
    name = 'mtuz' if part.kind == 'support' else 'mtwz'
    measurement, listed = run_measure(design, [{'command': 'inspect.measure', 'params': {}}, {'command': 'model.threads', 'params': {}}], out, name)
    threads = (listed if isinstance(listed, dict) else listed[0])['threads']
    present = {b.get('name') for b in measurement.get('bodies', [])}
    queried = [n for n in body_names(part) if n in present and n != NUT]
    faces = {}
    if queried:
        replies = run_measure(design, [{'command': 'model.faces', 'params': {'body': n}} for n in queried], out, name)
        for body, reply in zip(queried, replies):
            faces[body] = (reply if isinstance(reply, dict) else reply[0])['faces']
    return evaluate(part, measurement, faces, threads)
