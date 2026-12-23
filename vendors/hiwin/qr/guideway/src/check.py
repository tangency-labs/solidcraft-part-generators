"""Measure an inserted rail, block or assembly against the catalog tables.

Every value is read from the model's body bounds and faces; data/ gives only the expected side of each row. A missing body or face
fails its rows. Left and right are as seen from the grease nipple end: the nipple is at -X, so the viewer's left is +Y.
"""
from runtime.check import GAP, Rows, run_measure, hole_cylinders
from .guideway import BLOCKS, CENTER, DATA, RAILS, SHAPES, block_length, hole_count
from .layout import center_depth
import csv

TOL = .005
with (DATA / 'profile.csv').open(newline='') as _stream:
    PROFILE = list(csv.DictReader(_stream))
DRAWN = '; measured from the drawing, not a printed dimension'
SCALED = 'scaled from the drawing; never checked'


def cite(row):
    return f"{row['source']}, G99TE24-2410 (2024), printed p.{row['page']}"


def seal_names(i):
    return [f'Block {i} {end} dust protection (appearance outline, approximate)' for end in ('front', 'rear')]


def body_names(part):
    """Bodies the inserted part must have, and nothing else."""
    names = ['Rail'] if part.kind == 'assembly' else []
    for i in range(1, part.count + 1):
        names += [f'Block {i}', f'Block {i} front cap', f'Block {i} rear cap', f'Block {i} nipple']
        if part.dust:
            names += seal_names(i)
    return names


def face_names(part):
    """Bodies whose faces carry printed dimensions."""
    names = ['Rail'] if part.kind == 'assembly' else []
    for i in range(1, part.count + 1):
        names += [f'Block {i}', f'Block {i} front cap']
    return names


def sub(a, b):
    return None if a is None or b is None else a - b


def span(box, axis):
    return box['max'][axis] - box['min'][axis] if box else None


def along(faces, axis):
    return [c for c in hole_cylinders(faces) if abs(c['axis'][axis]) > .999999]


def planes(faces):
    return [(f['plane_normal'], f['centroid']) for f in faces if f.get('plane_normal') and f.get('centroid')]


def closest(values, wanted):
    values = [v for v in values if v is not None]
    return min(values, key=lambda v: abs(v - wanted), default=None)


def worst(values, wanted):
    values = [v for v in values if v is not None]
    return max(values, key=lambda v: abs(v - wanted), default=None)


def rail_rows(rows, part, boxes, faces):
    spec = RAILS[part.size]
    source = cite(spec)
    box = boxes.get('Rail')
    rows.num('rail length', part.length, span(box, 0), TOL, 'ordering code')
    rows.num('WR', float(spec['WR']), span(box, 1), TOL, source)
    rows.num('HR', float(spec['HR']), span(box, 2), TOL, source)
    rows.num('rail base datum', 0, box['min'][2] if box else None, TOL, source)
    pitch, end, count = float(spec['P']), float(spec['E']), hole_count(part)
    cylinders = along(faces.get('Rail', []), 2)
    bottom = part.mounting == 'T'
    groups = (('S thread', float(spec['thread'])),) if bottom else (('D', float(spec['D'])), ('d', float(spec['d'])))
    rows.eq('rail cylindrical surface count', count*len(groups), len(hole_cylinders(faces.get('Rail', []))), source)
    for label, diameter in groups:
        pick = (max if label == 'D' else min)
        radius = pick((c['radius'] for c in cylinders), default=None)
        holes = sorted((c['origin'] for c in cylinders if abs(c['radius'] - radius) < TOL), key=lambda o: o[0]) if radius else []
        rows.eq(f'rail {label} hole count', count, len(holes), source)
        rows.num(label, diameter, None if radius is None else 2*radius, TOL, source)
        rows.num(f'E first ({label})', end, sub(holes[0][0], box['min'][0]) if holes and box else None, TOL, source)
        rows.num(f'E last ({label})', end, sub(box['max'][0], holes[-1][0]) if holes and box else None, TOL, source)
        rows.num(f'P ({label}, worst step)', pitch, worst([b[0] - a[0] for a, b in zip(holes, holes[1:])], pitch), TOL, source)
        rows.num(f'rail holes on the center line ({label})', 0, max((abs(o[1]) for o in holes), default=None), TOL, source)
    radius = max((c['radius'] for c in cylinders), default=0)
    axes = [c['origin'] for c in cylinders if abs(c['radius'] - radius) < TOL]
    top, low = (box['max'][2], box['min'][2]) if box else (None, None)
    # flat floors of the counterbores (facing up) or ceilings of the tapped holes (facing down), inside each hole
    found = [[c[2] for n, c in planes(faces.get('Rail', [])) if (n[2] < -.999999 if bottom else n[2] > .999999)
              and box and low + TOL < c[2] < top - TOL and (c[0] - o[0])**2 + (c[1] - o[1])**2 < radius**2] for o in axes]
    rows.eq('tapped hole ends' if bottom else 'counterbore floors', count, sum(bool(z) for z in found), source)
    if bottom:
        rows.num('h thread depth from the base', float(spec['thread_depth']),
                 worst([z - low for zs in found for z in zs], float(spec['thread_depth'])), TOL, source)
    else:
        rows.num('h', float(spec['h']), worst([top - z for zs in found for z in zs], float(spec['h'])), TOL, source)
    depth = float(PROFILE[1]['v'])*float(spec['HR'])
    # a groove is a shallow face over the base, looking down, one each side of the center line; its depth is only shown
    grooves = [c for n, c in planes(faces.get('Rail', [])) if n[2] < -.999999 and box and low + TOL < c[2] < low + .1*(top - low)
               and abs(c[1]) > .1*float(spec['WR'])]
    both = {c[1] > 0 for c in grooves} == {True, False}
    rows.gap('base grooves of the rail section, distance from the drawn depth', 0,
             max(abs(c[2] - low - depth) for c in grooves) if both else None, cite(PROFILE[1]) + ', end view' + DRAWN,
             SCALED + ' (only that there is a groove each side)')
    rows.rows.append((GAP, 'rail mass kg/m', spec['rail_kg_m'], '-', '', source, 'DECLARED GAP: the catalog states no density'))


def side_rows(rows, tag, part, body, faces):
    """Both side walls, their steps and both bottom chamfers, each on its drawn side."""
    spec, shape = BLOCKS[part.model], SHAPES[part.family]
    source = cite(shape) + ', end view' + DRAWN
    width, height, low = float(spec['W']), float(spec['H']), float(spec['H1'])
    half, inset = width/2, float(shape['inset_w'])*width
    flange = part.family == 'QRW'
    center = (body['min'][1] + body['max'][1])/2 if body else 0
    found = [(n, c) for n, c in planes(faces) if body]
    chamfer = float(shape['chamfer_w'])*width

    def slopes(side):
        """45 degree faces near the side wall of one side (+1 left) that face outwards and down, well above the bottom chamfer."""
        return [c for n, c in found if side*n[1] > .7 and n[2] < -.7 and side*(c[1] - center) > .9*half
                and c[2] > low + .3*(height - low)]

    for name, side, depth in (('left (+Y)', 1, float(spec['T'])), ('right (-Y)', -1, None)):
        walls = [side*(c[1] - center) for n, c in found if side*n[1] > .999999 and side*(c[1] - center) > .9*half]
        rows.num(f'{tag}{name} side wall at W/2', half, max(walls, default=None), TOL, source)
        if depth is None:
            rows.eq(f'{tag}{name} side wall without a step', 0, len(slopes(side)), source)
            continue
        # The slope is at 45 degrees, so it is as high as the model's own set-in is wide; T is printed, the set-in is not.
        inner = closest([w for w in walls if w < max(walls) - TOL], half - inset)
        step = None if inner is None else max(walls) - inner
        measured = [None if step is None else height - (c[2] + step/2) for c in slopes(side)]
        rows.num(f'{tag}{name} T, top of the step below the top face', depth, worst(measured, depth), TOL, cite(spec))
        rows.gap(f'{tag}{name} set-in wall', half - inset, inner, source, SCALED + ' (only that there is a set-in)')
    under = [(n, c) for n, c in found
             if abs(n[0]) < 1e-6 and n[2] < 0 and abs(abs(n[1]) - abs(n[2])) < 1e-6 and c[2] < low + .45*height]
    for name, side in (('left (+Y)', 1), ('right (-Y)', -1)):
        if flange:
            across = float(shape['wing_w'])*width                  # a 45 degree slope
            foot = half - across
            reach = half - inset if side == 1 else half
            mid = (side*(foot + reach)/2, low + (reach - foot)/2)
        else:
            foot = (half - inset if side == 1 else half) - chamfer
            mid = (side*(foot + chamfer/2), low + chamfer/2)
        # The distance of the drawn point from the face's plane. The centroid lies in that plane but not mid-slope: on QRW the
        # relief of the mounting holes breaks out through the slope.
        errors = [abs(n[1]*(c[1] - center - mid[0]) + n[2]*(c[2] - mid[1])) for n, c in under
                  if side*n[1] > 0 and side*(c[1] - center) > .6*half]
        rows.gap(f'{tag}{name} bottom chamfer, distance from the drawn position', 0, min(errors, default=None), source,
                 SCALED + ' (only that a 45 degree face is there)')
    groove = height - float(shape['groove_h'])*height
    # shallow faces under the top face, looking up, one each side; where they lie is only shown
    mids = sorted(c[1] - center for n, c in found if n[2] > .999999 and .95*height < c[2] < height - TOL)
    offset = (float(shape['groove_u1']) + float(shape['groove_u2']))/2*width
    depths = [abs(c[2] - groove) for n, c in found if n[2] > .999999 and .95*height < c[2] < height - TOL]
    rows.gap(tag + 'two grooves in the top face, distance from the drawn positions', 0,
             max([abs(mids[0] + offset), abs(mids[-1] - offset)] + depths) if mids and mids[0] < 0 < mids[-1] else None, source,
             SCALED + ' (only that there is a groove each side)')


def hole_rows(rows, tag, part, body, faces):
    spec = BLOCKS[part.model]
    source = cite(spec)
    flange = part.family == 'QRW'
    nominal = float(spec['nominal_M'])
    holes = sorted((c['origin'] for c in along(faces, 2) if abs(2*c['radius'] - nominal) < TOL),
                   key=lambda o: (round(o[0], 3), o[1]))
    rows.eq(tag + 'mounting holes', 6, len(holes), source)
    rows.num(tag + 'mounting nominal M', nominal, 2*min((c['radius'] for c in along(faces, 2)), default=0) or None, TOL, source)
    if not body:
        return
    low, high = body['min'], body['max']
    center_x, center_y = (low[0] + high[0])/2, (low[1] + high[1])/2
    outer = [o for o in holes if abs(o[1] - center_y) > TOL]
    mid = [o for o in holes if abs(o[1] - center_y) <= TOL]
    pitch_mid = float(spec['C1'] or spec['C'])

    def extent(points, axis):
        return max(p[axis] for p in points) - min(p[axis] for p in points) if points else None

    rows.num(tag + 'B', float(spec['B']), extent(outer, 1), TOL, source)
    rows.num(tag + 'C', float(spec['C']), extent(outer, 0), TOL, source)
    rows.num(tag + ('C1' if flange else 'C, center row'), pitch_mid, extent(mid, 0), TOL, source)
    rows.num(tag + 'B1', float(spec['B1']),
             worst([min(o[1] - low[1], high[1] - o[1]) for o in outer], float(spec['B1'])), TOL, source)
    b, c = float(spec['B'])/2, float(spec['C'])/2
    expected = [(center_x + x, center_y + y) for x in (-c, c) for y in (-b, b)]
    expected += [(center_x + x, center_y) for x in (-pitch_mid/2, pitch_mid/2)]
    remaining = list(holes)
    for number, (x, y) in enumerate(expected, 1):
        nearest = min(remaining, key=lambda o: (o[0] - x)**2 + (o[1] - y)**2, default=None)
        if nearest is not None:
            remaining.remove(nearest)
        rows.num(tag + f'mounting hole {number} axis position', 0,
                 None if nearest is None else max(abs(nearest[0] - x), abs(nearest[1] - y)), TOL, source)
    top = high[2]

    def inside(direction, axes, radius):
        return [[c[2] for n, c in planes(faces) if direction*n[2] > .999999 and low[2] + TOL < c[2] < top - TOL
                 and (c[0] - o[0])**2 + (c[1] - o[1])**2 < radius**2] for o in axes]

    if not flange:
        depth = float(spec['tap_depth'])
        floors = inside(1, holes, nominal/2)
        rows.eq(tag + 'blind hole floors', 6, sum(bool(z) for z in floors), source)
        rows.num(tag + 'thread depth l', depth, worst([top - z for zs in floors for z in zs], depth), TOL, source)
        return
    # T1: the underside of the flange, at the top of the relief under each outer hole
    flange_t = float(spec['T1'])
    reliefs = [[c[2] for n, c in planes(faces) if n[2] < -.999999 and low[2] + TOL < c[2] < top - TOL
                and abs(c[0] - o[0]) < nominal and (c[1] - center_y)*(o[1] - center_y) > 0 and abs(c[1] - center_y) > abs(o[1] - center_y) - nominal]
               for o in outer]
    rows.eq(tag + 'flange undersides at the holes', 4, sum(bool(z) for z in reliefs), source)
    rows.num(tag + 'T1', flange_t, worst([top - z for zs in reliefs for z in zs], flange_t), TOL, source)
    drawn = CENTER['QRW' + part.size]
    csource = cite(drawn) + ', end view' + DRAWN
    depth, diameter = center_depth(part), float(drawn['pocket_m'])*nominal
    ceilings = inside(-1, mid, nominal)
    rows.eq(tag + 'center holes with a pocket', 2, sum(bool(z) for z in ceilings), csource)
    rows.eq(tag + 'center holes with a floor above the channel', 0, sum(bool(z) for z in inside(1, mid, nominal)), csource)
    rows.gap(tag + 'center thread depth', depth, worst([top - z for zs in ceilings for z in zs], depth), csource, SCALED)
    pockets = [2*max((c['radius'] for c in along(faces, 2) if abs(c['origin'][0] - o[0]) < TOL and abs(c['origin'][1] - o[1]) < TOL),
                     default=0) for o in mid]
    wider = len(pockets) == 2 and min(pockets) > nominal + TOL
    rows.gap(tag + 'center pocket diameter', diameter, worst(pockets, diameter) if wider else None, csource,
             SCALED + ' (only that the pocket is wider than the hole)')


def block_rows(rows, part, index, boxes, faces):
    spec = BLOCKS[part.model]
    source = cite(spec)
    tag = f'block {index} ' if part.kind == 'assembly' else ''
    body = boxes.get(f'Block {index}')
    front, rear = boxes.get(f'Block {index} front cap'), boxes.get(f'Block {index} rear cap')
    outer = [boxes.get(n) for n in seal_names(index)] if part.dust else [front, rear]
    nipple = boxes.get(f'Block {index} nipple')
    block_faces = faces.get(f'Block {index}', [])
    start = outer[0]['min'][0] if outer[0] else None
    rows.num(tag + 'L', block_length(part), sub(outer[1]['max'][0] if outer[1] else None, start), TOL,
             'S195, G99TE24-2410 (2024), printed p.195, table 2-11-18')
    for end, cap, side in (('front', front, 'min'), ('rear', rear, 'max')):
        rows.num(tag + end + ' cap meets the body', 0,
                 sub(cap['max' if end == 'front' else 'min'][0] if cap else None, body[side][0] if body else None), TOL, source)
    rows.num(tag + 'L1', float(spec['L1']), span(body, 0), TOL, source)
    rows.num(tag + 'W', float(spec['W']), span(body, 1), TOL, source)
    rows.num(tag + 'H', float(spec['H']), body['max'][2] if body else None, TOL, source)
    rows.num(tag + 'H1', float(spec['H1']), body['min'][2] if body else None, TOL, source)
    rows.num(tag + 'block on the rail center plane', 0, (body['min'][1] + body['max'][1])/2 if body else None, TOL, source)
    if part.kind == 'assembly':
        rail = boxes.get('Rail')
        rows.num(tag + 'N', float(spec['N']), sub(rail['min'][1] if rail else None, body['min'][1] if body else None), TOL, source)
    hole_rows(rows, tag, part, body, block_faces)
    side_rows(rows, tag, part, body, block_faces)

    cap_faces = faces.get(f'Block {index} front cap', [])
    ports = along(cap_faces, 2)
    top_port = ports[0]['origin'] if len(ports) == 1 else None
    sides = along(cap_faces, 1)
    holes = [c['origin'][0] for c in along(block_faces, 2) if abs(2*c['radius'] - float(spec['nominal_M'])) < TOL]
    rows.num(tag + 'K1', float(spec['K1']), sub(min(holes, default=None), top_port[0] if top_port else None), TOL, source)
    rows.eq(tag + 'side port axes on the front cap', 1, len(sides), source)
    rows.num(tag + 'K2', float(spec['K2']),
             worst([sub(body['min'][0] if body else None, c['origin'][0]) for c in sides], float(spec['K2'])), TOL, source)
    top = body['max'][2] if body else None
    rows.num(tag + 'H3', float(spec['H3']), worst([sub(top, c['origin'][2]) for c in sides], float(spec['H3'])), TOL, source)
    rows.num(tag + 'G', float(spec['G']), sub(start, nipple['min'][0] if nipple else None), TOL, source)
    rows.num(tag + 'H2', float(spec['H2']),
             sub(top, (nipple['min'][2] + nipple['max'][2])/2 if nipple else None), TOL, source)
    rows.rows.append((GAP, tag + 'block mass kg', spec['block_kg'], '-', '', source, 'DECLARED GAP: the catalog states no density'))


def evaluate(part, measurement, faces):
    """measurement: the inspect.measure reply; faces: {body name: face list}."""
    rows = Rows()
    source = cite(part.spec)
    bodies = measurement.get('bodies', [])
    boxes = {b.get('name'): b.get('bbox') for b in bodies}
    wanted = body_names(part)
    rows.eq('body count', len(wanted), len(bodies), source)
    rows.true('every expected body is present', all(boxes.get(n) for n in wanted), source)
    rows.true('every body is closed', bool(bodies) and all(b.get('closed') is True for b in bodies), source)
    if part.kind == 'assembly':
        rail_rows(rows, part, boxes, faces)
    for index in range(1, part.count + 1):
        block_rows(rows, part, index, boxes, faces)
    return rows


def check(part, design, out):
    name = 'qr-' + {'assembly': 'set'}.get(part.kind, part.kind)
    measurement = run_measure(design, [{'command': 'inspect.measure', 'params': {}}], out, name)[0]
    present = {b.get('name') for b in measurement.get('bodies', [])}
    queried = [n for n in face_names(part) if n in present]
    faces = {}
    if queried:
        replies = run_measure(design, [{'command': 'model.faces', 'params': {'body': n}} for n in queried], out, name)
        for body, reply in zip(queried, replies):
            faces[body] = (reply if isinstance(reply, dict) else reply[0])['faces']
    return evaluate(part, measurement, faces)
