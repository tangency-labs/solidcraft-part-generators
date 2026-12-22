"""Independent built-model checks for WE rails, blocks and rails with blocks.

Every value is measured from body bounds, cylindrical walls and planar faces of
the inserted design, against the printed table row read from data/. Recipe
parameters and design tables are never consulted. A declared GAP is not a pass.
"""
import math
import re
from dataclasses import replace

from runtime.check import run_measure

from .catalogue import BLOCKS, BOTTOM, read

TOL = .005
# Drawn, not printed: measured on the vector end views of p.74, each value with its own uncertainty.
CENTER = {(r['model'], r['name']): r for r in read('center-holes')}


def on_axis_depths(faces, points):
    """Heights of the planar z-faces centered on each (x, y) hole axis."""
    levels = []
    for x, y in points:
        levels.append(sorted(f['centroid'][2] for f in faces
                             if f.get('plane_normal') and abs(f['plane_normal'][2]) > .999999
                             and math.hypot(f['centroid'][0] - x, f['centroid'][1] - y) < TOL))
    return levels


def rail_depths(part, faces):
    """Counterbore depth (R) or blind hole depth (T) at every station and side."""
    spec = part.spec
    top = float(spec['HR'])
    points = [(side * float(spec['WB']) / 2, part.end + station * float(spec['P']))
              for station in range(part.stations) for side in (-1, 1)]
    depths = []
    for levels in on_axis_depths(faces, points):
        inner = [z for z in levels if TOL < z < top - TOL]
        if len(inner) != 1:
            depths.append(None)
        else:
            depths.append(top - inner[0] if part.fields['rail_mount'] == 'R' else inner[0])
    return depths


def rail_datums(rows, spec, lo, hi, source):
    """Tie the measured envelope to the hole-pattern coordinate frame.

    Extents alone cannot establish that the rail surrounds its mounting holes.
    The section datum is the width center at the underside, shared by both
    independent bore probes. These coordinates derive from WR and HR rather
    than introducing new catalog dimensions.
    """
    for axis, name, low, high in [
            (0, 'transverse', -float(spec['WR']) / 2, float(spec['WR']) / 2),
            (2, 'vertical', 0, float(spec['HR']))]:
        rows.num(name + ' minimum datum', low, lo[axis] if lo else None,
                 .005, source, 'Section datum: width center at rail underside')
        rows.num(name + ' maximum datum', high, hi[axis] if hi else None,
                 .005, source, 'Section datum: width center at rail underside')


def evaluate_rail(part, measurement, faces, depths):
    """Check top-mounted rail geometry; no recipe parameters are consulted.

    Cylinder axes locate every bore independently. Annular counterbore floors
    are measured against the top face, rather than inferred from cylinder
    origins (which may lie anywhere along their axes).
    """
    from runtime.check import Rows, hole_cylinders
    if part.kind != 'rail' or part.fields['rail_mount'] != 'R':
        raise ValueError('Rail geometry probes currently require a top-mounted R rail')
    rows = Rows()
    spec = part.spec
    source = f"S1 G99TE24-2410 printed p.{spec['page']}"
    length_source = 'S1 G99TE24-2410 printed p.72 Table 2-3-20'
    all_bodies = measurement.get('bodies', [])
    caps = [b for b in all_bodies if is_bolt_cap(b)]
    bodies = [b for b in all_bodies if not is_bolt_cap(b)]
    rows.eq('one closed rail', 1,
            len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    bounds = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    lo, hi = bounds.get('min'), bounds.get('max')
    rail_datums(rows, spec, lo, hi, source)
    for axis, label, expected in [(0, 'WR', float(spec['WR'])),
                                  (1, 'rail length', part.length),
                                  (2, 'HR', float(spec['HR']))]:
        actual = hi[axis] - lo[axis] if lo and hi else None
        rows.num(label, expected, actual, .005, source if axis != 1 else length_source)
    cylinders = hole_cylinders(faces)
    vertical = [h for h in cylinders if abs(h['axis'][2]) > .999999]
    rows.eq('vertical cylindrical walls', 4 * part.stations, len(vertical), source)
    rows.eq('other cylindrical walls', 0, len(cylinders) - len(vertical), source)
    rows.eq('counterbore floor measurements', 2 * part.stations, len(depths), source)
    # Locate by axis line only; a wrong diameter must fail its own row and
    # must not disappear through radius-based filtering.
    used = set()
    positions = []
    for station in range(part.stations):
        for side in (-1, 1):
            x = side * float(spec['WB']) / 2
            y = part.end + station * float(spec['P'])
            label = f'station {station + 1} {"left" if side < 0 else "right"}'
            candidates = [(i, h) for i, h in enumerate(vertical)
                          if math.hypot(h['origin'][0] - x, h['origin'][1] - y) < .005]
            candidates.sort(key=lambda item: item[1]['radius'])
            rows.eq(label + ' coaxial walls', 2, len(candidates), source)
            for index, key in enumerate(('d', 'D')):
                found = candidates[index] if len(candidates) == 2 else None
                if found:
                    used.add(found[0])
                rows.num(label + ' ' + key, float(spec[key]),
                         2 * found[1]['radius'] if found else None, .005, source)
            point = candidates[0][1]['origin'] if len(candidates) == 2 else None
            positions.append(point)
            rows.num(label + ' transverse position', x, point[0] if point else None, .005, source)
            rows.num(label + ' longitudinal position', y, point[1] if point else None, .005, length_source)
            depth_index = 2 * station + (side + 1) // 2
            rows.num(label + ' h', float(spec['h']),
                     depths[depth_index] if depth_index < len(depths) else None, .005, source)
    rows.eq('unmatched cylindrical walls', 0, len(vertical) - len(used), source)
    for station in range(part.stations):
        left, right = positions[2 * station:2 * station + 2]
        rows.num(f'station {station + 1} WB', float(spec['WB']),
                 right[0] - left[0] if left and right else None, .005, source)
        if station:
            previous = positions[2 * (station - 1)]
            rows.num(f'station {station + 1} P', float(spec['P']),
                     left[1] - previous[1] if left and previous else None, .005, length_source)
    for name, point, edge in [('first E', positions[0], 0),
                               ('last E', positions[-2], 1)]:
        actual = None
        if point and lo and hi:
            actual = point[1] - lo[1] if edge == 0 else hi[1] - point[1]
        rows.num(name, part.end, actual, .5, length_source,
                 'Printed standard E tolerance +/-0.5 mm; equal ends selected for non-standard lengths')
    # No density is supplied by these tables. A volume is not a mass
    # measurement; never insert a guessed density to turn this into a pass.
    rows.rows.append(('GAP', 'rail kg/m', spec['rail_kg_m'], '-', '', source,
                      'DECLARED GAP: no cited material density; mass not checked'))
    rows.rows.append(('GAP', 'raceway outline', '-', '-', '', source,
                      'DECLARED GAP: drawn-only section features not yet modeled or measured'))
    evaluate_bolt_caps(part, caps, rows)
    return rows


def evaluate_bottom_rail(part, measurement, faces, depths):
    """Independent p.75 nominal blind-hole probes, measured from the underside."""
    from runtime.check import Rows, hole_cylinders
    if part.kind != 'rail' or part.fields['rail_mount'] != 'T':
        raise ValueError('Bottom rail probes require a T rail')
    spec = part.spec
    source = 'S1 G99TE24-2410 printed p.75'
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed rail', 1,
            len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    bounds = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    lo, hi = bounds.get('min'), bounds.get('max')
    rail_datums(rows, spec, lo, hi, source)
    for axis, label, expected in [(0, 'WR', float(spec['WR'])),
                                  (1, 'rail length', part.length),
                                  (2, 'HR', float(spec['HR']))]:
        rows.num(label, expected, hi[axis] - lo[axis] if lo and hi else None,
                 .005, source if axis != 1 else 'S1 printed p.72')
    cylinders = hole_cylinders(faces)
    rows.eq('nominal blind hole walls', 2 * part.stations, len(cylinders), source)
    rows.eq('blind floor measurements', 2 * part.stations, len(depths), source)
    diameter = float(re.match(r'M([0-9.]+)', spec['S'])[1])
    positions = []
    for station in range(part.stations):
        for side in (-1, 1):
            x = side * float(spec['WB']) / 2
            y = part.end + station * float(spec['P'])
            name = f'station {station + 1} {"left" if side < 0 else "right"}'
            found = [h for h in cylinders if abs(h['axis'][2]) > .999999
                     and math.hypot(h['origin'][0] - x, h['origin'][1] - y) < .005]
            rows.eq(name + ' wall', 1, len(found), source)
            rows.num(name + ' S nominal diameter', diameter,
                     2 * found[0]['radius'] if len(found) == 1 else None, .005, source)
            positions.append(found[0]['origin'] if len(found) == 1 else None)
            index = 2 * station + (side + 1) // 2
            rows.num(name + ' h', float(spec['h']),
                     depths[index] if index < len(depths) else None, .005, source)
    for station in range(part.stations):
        left, right = positions[2 * station:2 * station + 2]
        rows.num(f'station {station + 1} WB', float(spec['WB']),
                 right[0] - left[0] if left and right else None, .005, source)
        if station:
            previous = positions[2 * (station - 1)]
            rows.num(f'station {station + 1} P', float(spec['P']),
                     left[1] - previous[1] if left and previous else None, .005, source)
    for name, point, edge in [('first E', positions[0], 0),
                               ('last E', positions[-2], 1)]:
        actual = None
        if point and lo and hi:
            actual = point[1] - lo[1] if edge == 0 else hi[1] - point[1]
        rows.num(name, part.end, actual, .5, 'S1 printed pp.72,75')
    for label, expected, reason in [
            ('rail kg/m', spec['rail_kg_m'], 'No cited material density'),
            ('thread helix', spec['S'], 'Nominal hole envelope only; thread helix not modeled'),
            ('raceway outline', '-', 'Drawn-only section not yet modeled or measured')]:
        rows.rows.append(('GAP', label, expected, '-', '', source, 'DECLARED GAP: ' + reason))
    return rows


def declared_gap(rows, name, value, source, reason):
    rows.rows.append(('GAP', name, value, '-', '', source, 'DECLARED GAP: ' + reason))


def is_bolt_cap(body):
    """Recognize a flat circular envelope above the rail underside, without names."""
    box = body.get('bbox', {})
    low, high = box.get('min'), box.get('max')
    return bool(low and high and low[2] > .5
                and abs((high[0] - low[0]) - (high[1] - low[1])) < TOL
                and high[2] - low[2] <= 3.5 + TOL)


def evaluate_bolt_caps(part, caps, rows):
    """Measure every undeformed p.69 bolt cap, independently of recipe values."""
    spec = next(r for r in read('protection') if int(r['size']) == part.size)
    source = 'S1 G99TE24-2410 printed p.69 Table 2-3-13'
    rows.eq('bolt cap count', 2 * part.stations, len(caps), source)
    used = set()
    for station in range(part.stations):
        for side in (-1, 1):
            x = side * float(part.spec['WB']) / 2
            y = part.end + station * float(part.spec['P'])
            found = [(i, body) for i, body in enumerate(caps)
                     if abs(sum(extent(body, 0)) / 2 - x) < TOL
                     and abs(sum(extent(body, 1)) / 2 - y) < TOL]
            prefix = f'bolt cap {station + 1} {side}: '
            rows.eq(prefix + 'located body', 1, len(found), source)
            body = found[0][1] if len(found) == 1 else None
            if body:
                used.add(found[0][0])
            for axis, label in [(0, 'cap_D'), (1, 'cap_D longitudinal'), (2, 'cap_H')]:
                lo, hi = extent(body, axis)
                rows.num(prefix + label, float(spec['cap_H' if axis == 2 else 'cap_D']),
                         difference(hi, lo), TOL, source)
            rows.num(prefix + 'top seating', float(part.spec['HR']), extent(body, 2)[1], TOL, source,
                     'Top flush with rail; cap represented before press-fit deformation')
            rows.eq(prefix + 'closed', True, bool(body and body.get('closed')), source)
    rows.eq('unmatched bolt caps', 0, len(caps) - len(used), source)


def extent(body, axis):
    box = (body or {}).get('bbox') or {}
    low, high = box.get('min'), box.get('max')
    return (low[axis], high[axis]) if low and high else (None, None)


def difference(a, b):
    return None if a is None or b is None else a - b


def classify(bodies):
    """Sort bodies by shape alone, so that no pattern naming is assumed.

    The rail stands on the datum, a grease nipple is narrower than 10 mm, a seal is at most 2.5 mm thick, an
    end cap is shorter than 25 mm along the rail and a block is the rest.
    """
    groups = dict(rail=[], nipple=[], seal=[], cap=[], block=[], scraper=[], bolt_cap=[])
    for body in bodies:
        x0, x1 = extent(body, 0)
        y0, y1 = extent(body, 1)
        z0, _ = extent(body, 2)
        if x0 is None:
            continue
        if is_bolt_cap(body):
            groups['bolt_cap'].append(body)
        elif body.get('name', '').startswith('Scraper'):
            groups['scraper'].append(body)
        elif z0 < .5:
            groups['rail'].append(body)
        elif x1 - x0 < 10:
            groups['nipple'].append(body)
        elif y1 - y0 <= 2.5 + TOL:
            groups['seal'].append(body)
        elif y1 - y0 < 25:
            groups['cap'].append(body)
        else:
            groups['block'].append(body)
    for items in groups.values():
        items.sort(key=lambda b: extent(b, 1)[0] + extent(b, 1)[1])
    return groups


def cylinders_along(faces, axis):
    from runtime.check import hole_cylinders
    return [c for c in hole_cylinders(faces) if abs(c['axis'][axis]) > .999999]


def evaluate_block(part, block, front, back, nipple, faces, rows, prefix=''):
    """One block: a steel body, two end-cap envelopes and a grease nipple.

    `faces` maps a body name to its model.faces list. Heights are measured from
    the datum at the underside of the rail.
    """
    spec = part.spec
    flange = part.fields['shape'] == 'W'
    size = part.size
    source = f"S1 G99TE24-2410 printed p.{spec['page']}"
    protection_source = 'S1 G99TE24-2410 printed p.69'

    def num(label, expected, got, src=source, note=''):
        rows.num(prefix + label, float(expected), got, TOL, src, note)

    block_faces = faces.get((block or {}).get('name'), [])
    x0, x1 = extent(block, 0)
    y0, y1 = extent(block, 1)
    z0, z1 = extent(block, 2)
    center = None if y0 is None else (y0 + y1) / 2
    num('H', spec['H'], z1, note='Top of the block above the rail underside')
    num('H1', spec['H1'], z0, note='Underside of the block above the rail underside')
    num('W', spec['W'], difference(x1, x0))
    num('L1', spec['L1'], difference(y1, y0))
    ends = [extent(b, 1) for b in (block, front, back)]
    overall = None if any(e[0] is None for e in ends) else max(e[1] for e in ends) - min(e[0] for e in ends)
    num('L', spec['L'], overall, protection_source if spec.get('length_page') == '69' else source)

    # L spans the two end caps, while L1 spans the steel body. An overall
    # envelope alone also accepts detached caps or caps extending into steel.
    # Check their shared interfaces independently from lubrication-port axes.
    for cap, name, steel_edge, cap_edge in ((front, 'front', y0, 1),
                                          (back, 'back', y1, 0)):
        inner = extent(cap, 1)[cap_edge]
        num(name + ' cap seated on steel body', 0, difference(inner, steel_edge),
            note='Contiguous end cap and steel body in the printed L/L1 side view')
        outer = extent(cap, 1)[1 - cap_edge]
        extension = difference(steel_edge, outer) if name == 'front' else difference(outer, steel_edge)
        num(name + ' end extension (L-L1)/2', (float(spec['L']) - float(spec['L1'])) / 2,
            extension, protection_source if spec.get('length_page') == '69' else source,
            'Symmetric end extensions in the printed side view; derived from L and L1')

    # Rail channel: the innermost x-facing wall on each side, and its ceiling.
    walls = [f['centroid'][0] for f in block_faces
             if f.get('plane_normal') and abs(f['plane_normal'][0]) > .999999]
    middle = None if x0 is None else (x0 + x1) / 2
    left = max((x for x in walls if middle is not None and x < middle), default=None)
    right = min((x for x in walls if middle is not None and x > middle), default=None)
    num('N left', spec['N'], difference(left, x0))
    num('N right', spec['N'], difference(x1, right))
    num('channel width (WR)', spec['WR'], difference(right, left))
    ceiling = [f['centroid'][2] for f in block_faces
               if f.get('plane_normal') and abs(f['plane_normal'][2]) > .999999
               and center is not None and abs(f['centroid'][0] - middle) < TOL
               and abs(f['centroid'][1] - center) < TOL and f['centroid'][2] < z1 - TOL]
    num('channel ceiling (HR)', spec['HR'], ceiling[0] if len(ceiling) == 1 else None)

    # Left and right are as seen from the grease nipple end. The nipple is at -Y, so the viewer's left is -X and the right is +X.
    # Only the left wall steps in below T. The right one stays at W/2 down to the underside (square) or the flange underside (p.74).
    right_depth = float(spec['T1']) if flange else float(spec['H']) - float(spec['H1'])
    for label, expected, edge, note in (
            ('T side left, seen from the nipple end (-X)', spec['T'], x0, ''),
            ('right side flush with W/2, seen from the nipple end (+X)', right_depth, x1,
             'Height of the full-width side face: no step at T on this side, as drawn')):
        outer = [f for f in block_faces if f.get('plane_normal')
                 and abs(f['plane_normal'][0]) > .999999
                 and edge is not None and abs(f['centroid'][0] - edge) < TOL]
        # Outer side faces are rectangular over the steel length: their
        # centroids bisect the top-to-step height (QH side-face datum).
        depths = [2 * (z1 - f['centroid'][2]) for f in outer]
        num(label, expected, depths[0] if len(depths) == 1 else None, note=note)

    # Mounting holes, located by their own cylindrical walls.
    holes = cylinders_along(block_faces, 2)
    from runtime.check import hole_cylinders
    rows.eq(prefix + 'other steel body cylindrical walls', 0,
            len(hole_cylinders(block_faces)) - len(holes), source,
            'The simplified steel body has only the printed vertical mounting bores')
    six = flange or size >= 27
    columns = ['left', 'center', 'right'] if six else ['left', 'right']
    lines = []
    for hole in holes:
        key = (round(hole['origin'][0], 2), round(hole['origin'][1], 2))
        if key not in lines:
            lines.append(key)
    lines.sort(key=lambda k: (k[1], k[0]))
    rows.eq(prefix + 'mounting hole count', 2 * len(columns), len(lines), source)
    complete = len(lines) == 2 * len(columns)
    grid = [lines[:len(columns)], lines[len(columns):]] if complete else None
    thread = float(spec['M'][1:]) if flange else float(spec['Mxl'][1:].split('x')[0])
    levels = on_axis_depths(block_faces, lines) if complete else []
    thread_label = 'M' if flange else 'Mxl diameter'
    for row_index, row_name in enumerate(('front', 'back')):
        for column, column_name in enumerate(columns):
            name = f'{row_name} {column_name} hole '
            radii, depths = [], []
            if complete:
                key = grid[row_index][column]
                radii = sorted(h['radius'] for h in holes
                               if math.hypot(h['origin'][0] - key[0], h['origin'][1] - key[1]) < .02)
                depths = [z for z in levels[row_index * len(columns) + column] if z < z1 - TOL]
            # The printed symmetric grid fixes every axis, including the
            # middle column. Overall B and C alone miss a displaced column.
            expected_x = {'left': -float(spec['B']) / 2, 'center': 0,
                          'right': float(spec['B']) / 2}[column_name]
            expected_y = (row_index * 2 - 1) * float(spec['C']) / 2
            num(name + 'transverse position', expected_x,
                grid[row_index][column][0] if complete else None)
            rows.num(prefix + name + 'longitudinal position', expected_y,
                     grid[row_index][column][1] - center if complete and center is not None else None, TOL, source,
                     'Symmetric mounting grid about the measured steel body center')
            # Outer flange holes are nominal through threads; blind holes
            # have a smaller approximate tap drill below the thread.
            radius = radii[-1] if len(radii) == (1 if flange and column_name != 'center' else 2) else None
            drawn = CENTER.get((spec['model'], 'center_thread')) if column_name == 'center' else None
            if drawn:
                radius = radii[0] if len(radii) == 2 else None      # here the wider wall is the pocket below the thread
            num(name + thread_label, thread, None if radius is None else 2 * radius)
            # The outer flange holes pass through; the middle holes and
            # square-block holes are blind, leaving an additional floor.
            # Extra coaxial floors must not disappear behind max(depths).
            expected_floors = 0 if flange and column_name != 'center' else 2
            rows.eq(prefix + name + 'internal floor count', expected_floors, len(depths), source)
            if drawn:
                want = {k: float(CENTER[spec['model'], k]['value']) for k in ('center_thread', 'center_pocket_d', 'center_pocket_end')}
                drawn_source = f"{drawn['source']} G99TE24-2410 printed p.{drawn['page']}"
                note = f"measured from the drawing, +/- {drawn['uncertainty']} mm; not a printed dimension"
                num(name + 'thread depth', want['center_thread'], z1 - max(depths) if len(depths) == 2 else None, drawn_source, note)
                num(name + 'pocket diameter', want['center_pocket_d'], 2 * radii[-1] if len(radii) == 2 else None, drawn_source, note)
                num(name + 'pocket floor depth', want['center_pocket_end'], z1 - min(depths) if len(depths) == 2 else None, drawn_source, note)
            if flange:
                if column_name != 'center':
                    walls = [f for f in block_faces if complete and f.get('cylinder')
                             and math.hypot(f['cylinder']['origin'][0] - key[0],
                                            f['cylinder']['origin'][1] - key[1]) < .02]
                    num(name + 'through thread T1', spec['T1'], 2 * (z1 - walls[0]['centroid'][2]) if len(walls) == 1 else None)
            else:
                length = spec['Mxl'].split('x')[1]
                num(name + 'Mxl length', length, z1 - max(depths) if len(depths) == 2 else None)
    front_y = grid[0][0][1] if complete else None
    back_y = grid[1][0][1] if complete else None
    left_x = grid[0][0][0] if complete else None
    right_x = grid[0][-1][0] if complete else None
    num('B', spec['B'], difference(right_x, left_x))
    num('B1 left', spec['B1'], difference(left_x, x0))
    num('B1 right', spec['B1'], difference(x1, right_x))
    num('C', spec['C'], difference(back_y, front_y))
    if flange:
        hole_keys = set(lines)
        under = [(f['centroid'][0] - middle, f['centroid'][2]) for f in block_faces
                 if f.get('plane_normal') and abs(f['plane_normal'][2]) > .999999 and middle is not None
                 and (round(f['centroid'][0], 2), round(f['centroid'][1], 2)) not in hole_keys
                 and abs(f['centroid'][0] - middle) > 1
                 and z0 is not None and f['centroid'][2] > z0 + TOL]
        # The two flange undersides are independent faces. The side step T makes
        # a second, higher face outside each of them, and the block's own bottom
        # faces lie further in: skip the bottom, then take the innermost.
        shoulders = []
        for side, sign in (('left', -1), ('right', 1)):
            outer = min(((sign * x, z) for x, z in under if sign * x > 0), default=None)
            thickness = None if outer is None else z1 - outer[1]
            num('T1 ' + side, spec['T1'], thickness)
            shoulders.append(thickness)
        num('T1', spec['T1'], shoulders[0] if all(t is not None for t in shoulders) else None)

    # End caps: top lubrication port (K1) and side screw recess (K2, H3).
    for cap, name, row_y, face_y, sign in ((front, 'front', front_y, y0, -1), (back, 'back', back_y, y1, 1)):
        cap_faces = faces.get((cap or {}).get('name'), [])
        ports = cylinders_along(cap_faces, 2)
        if spec['K1'] == '-':
            rows.eq(prefix + name + ' cap top port absent (K1 not printed)', 0, len(ports), source)
        else:
            port = ports[0]['origin'][1] if len(ports) == 1 else None
            offset = difference(port, row_y)
            num(name + ' K1', spec['K1'], None if offset is None else sign * offset)
        screws = cylinders_along(cap_faces, 0)
        screw = screws[0]['origin'] if len(screws) == 1 else None
        offset = difference(screw[1] if screw else None, face_y)
        num(name + ' K2', spec['K2'], None if offset is None else sign * offset)
        num(name + ' H3', spec['H3'], difference(z1, screw[2] if screw else None))

    n0, n1 = extent(nipple, 1)
    cap_front = extent(front, 1)[0]
    num('G', spec['G'], difference(cap_front, n0))
    num('grease nipple seated on the cap', 0, difference(cap_front, n1))
    nz0, nz1 = extent(nipple, 2)
    num('H2', spec['H2'], None if nz0 is None or z1 is None else z1 - (nz0 + nz1) / 2)


def block_gaps(part, rows):
    spec = part.spec
    size = part.size
    source = f"S1 G99TE24-2410 printed p.{spec['page']}"
    declared_gap(rows, 'block kg', spec['block_kg'], source, 'no cited material density; mass not checked')
    declared_gap(rows, 'L maximum', spec.get('L_max', '-'), 'S1 G99TE24-2410 printed p.69',
                 'screw head projection not modeled')
    if part.fields['shape'] == 'W' and (spec['model'], 'center_thread') not in CENTER:
        declared_gap(rows, 'center hole thread depth', '-', source,
                     'not printed, and the shared view is not drawn at this size; modeled as deep as the outer holes')
    declared_gap(rows, 'bottom seals', '-', 'S1 G99TE24-2410 printed p.68',
                 'standard protection includes bottom seals; bottom seals are not modeled')
    declared_gap(rows, 'sculpted outline and lower body width', '-', source,
                 'drawn-only; simplified to printed envelope')


def rail_of(part):
    """The rail of an assembly, with the printed row that dimensions it."""
    spec = BOTTOM[part.size] if part.fields['rail_mount'] == 'T' else BLOCKS[f'WEH{part.size}CA']
    return replace(part, kind='rail', spec=spec, options=())


def evaluate_carriage(part, bodies, faces):
    from runtime.check import Rows
    rows = Rows()
    source = 'S1 G99TE24-2410 printed p.62'
    groups = classify(bodies)
    count = 1 if part.kind == 'block' else int(part.fields['count'])
    scraper_count = 2 * count if set(part.options) & {'ZZ', 'KK'} else 0
    expected_caps = 2 * part.stations if part.kind == 'assembly' and part.fields['rail_mount'] == 'R' else 0
    rows.eq('bolt cap body count', expected_caps, len(groups['bolt_cap']), source)
    rows.eq('scraper body count', scraper_count, len(groups['scraper']), source)
    rows.eq('total body count', 6 * count + scraper_count + int(part.kind == 'assembly') + len(groups['bolt_cap']), len(bodies), source,
            'One steel body, two end caps, two seals and one grease nipple per block, plus the rail')
    rows.eq('all bodies closed', 1, int(bool(bodies) and all(b.get('closed') for b in bodies)), source)
    for key, expected in [('rail', int(part.kind == 'assembly')), ('block', count), ('cap', 2 * count), ('seal', 2 * count),
                          ('nipple', count)]:
        rows.eq(key + ' body count', expected, len(groups[key]), source)

    def item(key, index):
        return groups[key][index] if index < len(groups[key]) else None

    rail = None
    if part.kind == 'assembly':
        rail = item('rail', 0)
        rail_part = rail_of(part)
        rail_faces = faces.get((rail or {}).get('name'), [])
        evaluate = evaluate_bottom_rail if part.fields['rail_mount'] == 'T' else evaluate_rail
        checked = evaluate(rail_part, {'bodies': ([rail] if rail else []) + groups['bolt_cap']}, rail_faces,
                           rail_depths(rail_part, rail_faces))
        rows.rows.extend((r[0], 'rail: ' + r[1], *r[2:]) for r in checked.rows)
    for index in range(count):
        prefix = f'block {index + 1}: ' if count > 1 else ''
        block = item('block', index)
        # Envelope proxies preserve the outer seal datum for L and G while
        # the cap's own face list supplies its independent screw/port probes.
        caps = []
        seal_spec = next(r for r in read('seals') if int(r['size']) == part.size)
        seal_source = 'S1 G99TE24-2410 printed p.68 Table 2-3-11'
        for side, offset in (('front', 0), ('back', 1)):
            cap = item('cap', 2 * index + offset)
            seal = item('seal', 2 * index + offset)
            low, high = extent(seal, 1)
            rows.num(prefix + side + ' seal_t1', float(seal_spec['seal_t1']),
                     difference(high, low), TOL, seal_source)
            cap_low, cap_high = extent(cap, 1)
            rows.num(prefix + side + ' seal seating', 0,
                     difference(high, cap_low) if offset == 0 else difference(low, cap_high),
                     TOL, seal_source, 'Seal abuts the end cap inside the printed L envelope')
            scraper = item('scraper', 2 * index + offset) if scraper_count else None
            scraper_t = 0
            if scraper_count:
                scraper_source = 'S1 G99TE24-2410 printed p.69 Table 2-3-12'
                expected_t = float(next(r for r in read('protection') if int(r['size']) == part.size)['scraper_t2'])
                sl, sh = extent(scraper, 1)
                rows.num(prefix + side + ' scraper_t2', expected_t, difference(sh, sl), TOL, scraper_source)
                rows.num(prefix + side + ' scraper seating', 0,
                         difference(sh, low) if offset == 0 else difference(sl, high), TOL, scraper_source,
                         'Scraper abuts the outer end seal; profile is appearance, approximate')
                scraper_t = expected_t
            if cap and seal:
                proxy = dict(cap, bbox=dict(cap['bbox']))
                proxy['bbox']['min'] = list(cap['bbox']['min'])
                proxy['bbox']['max'] = list(cap['bbox']['max'])
                thickness = high - low + scraper_t
                proxy['bbox']['min' if offset == 0 else 'max'][1] = (
                    cap_low - thickness if offset == 0 else cap_high + thickness)
                caps.append(proxy)
            else:
                caps.append(cap)
        evaluate_block(part, block, *caps, item('nipple', index), faces, rows, prefix)
        if part.kind == 'assembly':
            spec_source = f"S1 G99TE24-2410 printed p.{part.spec['page']}"
            rx0, rx1 = extent(rail, 0)
            bx0, bx1 = extent(block, 0)
            rz0 = extent(rail, 2)[0]
            bz0, bz1 = extent(block, 2)
            rows.num(prefix + 'assembly H', float(part.spec['H']), difference(bz1, rz0), TOL, spec_source)
            rows.num(prefix + 'assembly H1', float(part.spec['H1']), difference(bz0, rz0), TOL, spec_source)
            rows.num(prefix + 'assembly N left', float(part.spec['N']), difference(rx0, bx0), TOL, spec_source)
            rows.num(prefix + 'assembly N right', float(part.spec['N']), difference(bx1, rx1), TOL, spec_source)
    if part.kind == 'assembly':
        # Check fit from measured steel faces and the printed end extension. Correct local dimensions do not
        # establish that the patterned blocks lie on their rail or stay apart.
        rail_start, rail_end = extent(rail, 1)
        previous_end = None
        for index in range(count):
            steel_start, steel_end = extent(item('block', index), 1)
            extension = (float(part.spec['L']) - float(part.spec['L1'])) / 2
            start = None if steel_start is None else steel_start - extension
            end = None if steel_end is None else steel_end + extension
            source = 'S1 G99TE24-2410 printed pp.69,72-74'
            for name, clearance in (
                    ('rail start clearance', difference(start, rail_start)),
                    ('rail end clearance', difference(rail_end, end))):
                rows.eq(f'block {index + 1}: ' + name, True,
                        clearance is not None and clearance >= -TOL, source,
                        'Printed L envelope located from measured steel faces must fit within the measured rail length')
            if index:
                clearance = difference(start, previous_end)
                rows.eq(f'block {index + 1}: previous block clearance', True,
                        clearance is not None and clearance >= -TOL, source,
                        'Adjacent printed L envelopes located from measured steel faces must not overlap')
            previous_end = end
    block_gaps(part, rows)
    if part.kind == 'assembly':
        declared_gap(rows, 'mounting bolt', part.spec['bolt'], f"S1 printed p.{part.spec['page']}",
                     'bolts are not part of the product model')
    return rows


def check(part, design, out):
    """Measure the inserted design: all bodies first, then each body's faces."""
    name = 'we-' + part.kind
    bodies = run_measure(design, [{'command': 'inspect.measure', 'params': {}}], out, name)[0].get('bodies', [])
    commands = [{'command': 'model.faces', 'params': {'body': b['name']}} for b in bodies]
    replies = run_measure(design, commands, out, name + '-faces') if commands else []
    faces = {b['name']: reply['faces'] for b, reply in zip(bodies, replies)}
    if part.kind != 'rail':
        return evaluate_carriage(part, bodies, faces)
    rails = [b for b in bodies if not is_bolt_cap(b)]
    rail_faces = faces.get(rails[0]['name'], []) if len(rails) == 1 else []
    evaluate = evaluate_bottom_rail if part.fields['rail_mount'] == 'T' else evaluate_rail
    return evaluate(part, {'bodies': bodies}, rail_faces, rail_depths(part, rail_faces))
