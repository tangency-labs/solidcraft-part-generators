"""Catalog dimension inventory; unfinished geometry must remain a GAP.

This inventory intentionally supplies no measured values. The top-rail checker
below supplies independent probes; the remaining inventory still needs probes.
It must never substitute a design parameter for an actual measurement.
"""
from .catalogue import BLOCKS, BOTTOM, read

ASSEMBLY = ('H', 'H1', 'N')
BLOCK = ('W', 'B', 'B1', 'C', 'L1', 'L', 'K1', 'K2', 'G', 'Mxl', 'M',
         'T', 'T1', 'H2', 'H3')
RAIL = ('WR', 'WB', 'HR', 'D', 'h', 'd', 'P', 'E', 'S', 'bolt')


def specification_rows():
    """One inventory row for each applicable printed dimensional table cell."""
    rows = []
    for model, spec in list(BLOCKS.items()) + [(r['model'], r) for r in BOTTOM.values()]:
        for label in ASSEMBLY + BLOCK + RAIL:
            if label not in spec or spec[label] == '-':
                continue
            rows.append(dict(model=model, label=label, expected=spec[label],
                             source=spec['source'], page=spec['page'],
                             status='GAP', measured=None,
                             reason='Independent SolidCraft geometry probe not implemented'))
        for label in ('block_kg', 'rail_kg_m'):
            if label in spec:
                rows.append(dict(model=model, label=label, expected=spec[label],
                                 source=spec['source'], page=spec['page'],
                                 status='GAP', measured=None,
                                 reason='No sourced material density or independent built volume'))
    for table, labels in [('protection', ('SS', 'SS_max', 'ZZ', 'ZZ_max', 'DD', 'DD_max',
                                           'KK', 'KK_max', 'scraper_t2', 'cap_D', 'cap_H')),
                          ('seals', ('seal_t1',)),
                          ('lengths', ('standard_lengths', 'P', 'E', 'max_length', 'max_standard_length'))]:
        for spec in read(table):
            for label in labels:
                rows.append(dict(model='WE' + spec['size'], label=label,
                                 expected=spec[label], source=spec['source'], page=spec['page'],
                                 status='GAP', measured=None,
                                 reason='Independent SolidCraft geometry probe not implemented'))
    return rows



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
    import math
    from runtime.check import Rows, hole_cylinders
    if part.kind != 'rail' or part.fields['rail_mount'] != 'R':
        raise ValueError('Rail geometry probes currently require a top-mounted R rail')
    rows = Rows()
    spec = part.spec
    source = f"S1 G99TE24-2410 printed p.{spec['page']}"
    length_source = 'S1 G99TE24-2410 printed p.72 Table 2-3-20'
    bodies = measurement.get('bodies', [])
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
    return rows


def check(part, design, out):
    """Entry point for independent probes of the existing development rail."""
    from runtime.check import run_measure
    if part.kind != 'rail':
        raise ValueError('Independent built-model checks for blocks and assemblies are not implemented')
    bottom = part.fields['rail_mount'] == 'T'
    spec = part.spec
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}}]
    for station in range(part.stations):
        y = part.end + station * float(spec['P'])
        for side in (-1, 1):
            x = side * float(spec['WB']) / 2
            if bottom:
                points = [[0, y, 0], [x, y, float(spec['h'])]]
            else:
                annulus_x = x + (float(spec['D']) + float(spec['d'])) / 4
                points = [[0, y, float(spec['HR'])],
                          [annulus_x, y, float(spec['HR']) - float(spec['h'])]]
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                {'type': 'face', 'body': part.code, 'point': point} for point in points]}})
    result = run_measure(design, commands, out, 'we-bottom-rail' if bottom else 'we-rail')
    face_result = result[1]
    faces = face_result['faces'] if isinstance(face_result, dict) else face_result[0]['faces']
    evaluate = evaluate_bottom_rail if bottom else evaluate_rail
    return evaluate(part, result[0], faces, [r.get('distance_mm') for r in result[2:]])


def evaluate_bottom_rail(part, measurement, faces, depths):
    """Independent p.75 nominal blind-hole probes, measured from the underside."""
    import math
    import re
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
