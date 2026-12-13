"""Independent printed-dimension inventory; never read parametric tables.

Measurements use catalog labels qualified by component, e.g. block.H.
Absent geometric measurements fail. Mass remains an explicit GAP until a
catalog material and independent density source have been established.
"""
import csv
from dataclasses import replace
import math
from pathlib import Path
from runtime.check import Rows, GAP, hole_cylinders, run_measure

DATA = Path(__file__).resolve().parents[1] / 'data'
BLOCK_LABELS = ('H', 'H1', 'N', 'W', 'B', 'B1', 'C', 'L1', 'L', 'G',
                'K1', 'K2', 'T', 'T1', 'H2', 'H3', 'M', 'l', 'C1')
RAIL_LABELS = ('WR', 'HR', 'D', 'h', 'd', 'P', 'E')


def read_rows(filename, key):
    with (DATA / filename).open() as stream:
        return {r[key]: r for r in csv.DictReader(stream)}


BLOCKS = read_rows('blocks.csv', 'model')
BOTTOM = read_rows('bottom-rails.csv', 'size')
SEALS = read_rows('seal-lengths.csv', 'family')
BOLT_CAPS = read_rows('bolt-caps.csv', 'size')
COVER_JIGS = read_rows('cover-end-jigs.csv', 'model')
COVER_LABELS = ('H3', 'HC', 'H2', 'N', 'N1', 'N2', 'B', 'B1')


def requirements(part):
    """Yield (component.label, printed value, citation) for this ordering code."""
    row = BLOCKS[part.model] if part.model else next(
        r for name, r in BLOCKS.items() if name == f'CGH{part.size}CA')
    if part.kind != 'rail':
        for label in BLOCK_LABELS:
            if row.get(label):
                if label == 'L' and 'DD' in part.options:
                    seal = SEALS[f'CG{part.size}{part.model[-2]}']
                    option = 'DD_CS' if 'CS' in part.options else 'DD'
                    yield 'block.L', float(seal[option]), seal['source'] + ' p.' + seal['page']
                else:
                    yield 'block.' + label, float(row[label]), row['source'] + ' p.' + row['page']
    if part.kind != 'block':
        rail = BOTTOM[str(part.size)] if part.mounting == 'T' else row
        labels = ('WR', 'HR', 'thread_d', 'thread_pitch', 'depth', 'P', 'E') if part.mounting == 'T' else RAIL_LABELS
        for label in labels:
            yield 'rail.' + label, float(rail[label]), rail['source'] + ' p.' + rail['page']
        yield 'rail.L', part.length, 'S144 p.144 equation 2.1'
        if part.mounting == 'R' and not set(part.options) & {'CS', 'RC'}:
            cap = BOLT_CAPS[str(part.size)]
            for label in ('D', 'H'):
                yield 'bolt_cap.' + label, float(cap[label]), cap['source'] + ' p.' + cap['page']
        if 'CS' in part.options:
            # Page 149 explicitly identifies the plastic end jig as standard.
            # The metal jig is optional, without a code selector on page 133.
            jig = COVER_JIGS['plastic' + str(part.size)]
            for label in COVER_LABELS:
                yield 'cover_jig.' + label, float(jig[label]), jig['source'] + ' p.' + jig['page']


def evaluate(part, measurements):
    """Compare independent measurements; no fallback to the specification."""
    rows = Rows()
    for name, expected, source in requirements(part):
        rows.num(name, expected, measurements.get(name), 1e-6, source,
                 'Nominal equality with 1e-6 mm numerical allowance; no manufacturing tolerance claimed.')
    row = BLOCKS[part.model] if part.model else BLOCKS[f'CGH{part.size}CA']
    for label, unit, present in [('block_kg', 'kg', part.kind != 'rail'),
                                 ('rail_kg_m', 'kg/m', part.kind != 'block')]:
        if present:
            rows.rows.append((GAP, label + ' (' + unit + ')', row[label], '-', '',
                              row['source'] + ' p.' + row['page'],
                              'DECLARED GAP: no stated material density source; no mass match claimed.'))
    return rows


def body_bounds(body):
    """Return closed, finite, positive bounds or no usable measurement.

    A malformed measurement must never establish a datum or a passing size.
    Booleans are not coordinates even though Python treats them as integers.
    """
    if not isinstance(body, dict) or body.get('closed') is not True:
        return None
    box = body.get('bbox')
    if not isinstance(box, dict):
        return None
    lo, hi = box.get('min'), box.get('max')
    if (not isinstance(lo, (list, tuple)) or not isinstance(hi, (list, tuple))
            or len(lo) != 3 or len(hi) != 3
            or not all(type(v) in (int, float) and math.isfinite(v) for v in (*lo, *hi))
            or any(a >= b for a, b in zip(lo, hi))):
        return None
    return lo, hi


def single_body_bounds(measurement):
    bodies = measurement.get('bodies', [])
    if not isinstance(bodies, (list, tuple)) or len(bodies) != 1:
        return None
    return body_bounds(bodies[0])


def rail_measurements(measurement, faces, mounting):
    """Extract rail X width, Y length, Z height and vertical mounting axes.

    No design parameters or catalog dimensions are used for extraction.
    A single rail body is required. Cylinder groups use measured radii, so a
    wrong diameter cannot be silently replaced by its expected value.
    Axial depths are extracted separately from circular boundary edges.
    """
    bounds = single_body_bounds(measurement)
    if bounds is None:
        return {}, []
    lo, hi = bounds
    result = {'rail.WR': hi[0]-lo[0], 'rail.L': hi[1]-lo[1],
              'rail.HR': hi[2]-lo[2]}
    cylinders = [c for c in hole_cylinders(faces, tol=1e-7)
                 if abs(c['axis'][2]) > 1-1e-9]
    radii = sorted(set(c['radius'] for c in cylinders))
    expected_groups = 1 if mounting == 'T' else 2
    if len(radii) != expected_groups:
        return result, []
    small = [c for c in cylinders if c['radius'] == radii[0]]
    stations = sorted((c['origin'][1]-lo[1], c['origin'][0]-(lo[0]+hi[0])/2)
                      for c in small)
    result['rail.thread_d' if mounting == 'T' else 'rail.d'] = 2*radii[0]
    if mounting == 'R':
        result['rail.D'] = 2*radii[1]
    if stations:
        result['rail.E'] = stations[0][0]
    if len(stations) > 1:
        result['rail.P'] = stations[1][0]-stations[0][0]
    return result, stations


def circular_boundaries(edges):
    """Recover horizontal circular boundaries from measured edge geometry.

    Three points and the measured arc length must agree. Straight edges,
    non-circular curves and tilted circles cannot establish a hole depth.
    Split arcs must cover the entire circumference at the same height.
    Duplicate or overlapping arcs cannot fill a missing angular interval.
    """
    from runtime.proof.section import Edge
    groups = []
    for edge in edges:
        if not isinstance(edge, dict):
            continue
        points = [edge.get(k) for k in ('start', 'mid', 'end')]
        if any(not isinstance(p, (list, tuple)) or len(p) != 3
               or not all(type(v) in (int, float) and math.isfinite(v) for v in p)
               for p in points):
            continue
        length = edge.get('length')
        if type(length) not in (int, float) or not math.isfinite(length) or length <= 0:
            continue
        a, m, b = points
        if max(p[2] for p in points)-min(p[2] for p in points) > 1e-7:
            continue
        if abs(math.dist(a, b)-edge['length']) < 1e-9:
            continue
        try:
            arc = Edge(a[:2], b[:2], m[:2])
        except (ZeroDivisionError, ValueError):
            continue
        if abs(arc.length()-edge['length']) > 1e-7*max(1, edge['length']):
            continue
        key = (arc.c[0], arc.c[1], arc.r, a[2])
        group = next((g for g in groups if all(abs(x-y) < 1e-7
                                              for x, y in zip(g[0], key))), None)
        if group is None:
            group = (key, [])
            groups.append(group)
        turn = 2*math.pi
        start = (arc.t0 + min(0, arc.sw)) % turn
        end = start + abs(arc.sw)
        group[1].append((start, min(end, turn)))
        if end > turn:
            group[1].append((0, end-turn))
    circles = []
    for key, intervals in groups:
        covered = 0.0
        complete = True
        # Compare arc-length gaps in mm, independently of the circle radius.
        for start, end in sorted(intervals):
            if (start-covered)*key[2] > 1e-7:
                complete = False
                break
            covered = max(covered, end)
        if complete and (2*math.pi-covered)*key[2] <= 1e-7:
            circles.append(key)
    return circles


def rail_depths(measurement, faces, edges, mounting):
    """Return (station from first end, depth or None) from boundary levels.

    A depth needs precisely two measured levels at its measured cylinder.
    Top counterbores must open at the top; bottom blind holes at the bottom.
    No expected dimension selects or repairs a measured depth.
    """
    bounds = single_body_bounds(measurement)
    if bounds is None:
        return []
    lo, hi = bounds
    cylinders = [c for c in hole_cylinders(faces, tol=1e-7)
                 if abs(c['axis'][2]) > 1-1e-9]
    radii = sorted(set(c['radius'] for c in cylinders))
    if len(radii) != (1 if mounting == 'T' else 2):
        return []
    radius = radii[-1]
    circles = circular_boundaries(edges)
    result = []
    for cylinder in cylinders:
        if cylinder['radius'] != radius:
            continue
        x, y, _ = cylinder['origin']
        levels = sorted({round(z, 7) for cx, cy, r, z in circles
                         if abs(cx-x) < 1e-7 and abs(cy-y) < 1e-7
                         and abs(r-radius) < 1e-7})
        depth = None
        if len(levels) == 2:
            bottom, top = levels
            if mounting == 'R' and abs(top-hi[2]) < 1e-7 and lo[2] < bottom < top:
                depth = top-bottom
            if mounting == 'T' and abs(bottom-lo[2]) < 1e-7 and bottom < top < hi[2]:
                depth = top-bottom
        result.append((y-lo[1], depth))
    return sorted(result, key=lambda row: row[0])


def evaluate_rail(part, measurement, faces, edges=()):
    """Check every station, both ends and both diameters of top rail holes."""
    if part.kind != 'rail':
        raise ValueError('rail measurement adapter requires a rail-only code')
    measured, stations = rail_measurements(measurement, faces, part.mounting)
    depths = rail_depths(measurement, faces, edges, part.mounting)
    label = 'rail.depth' if part.mounting == 'T' else 'rail.h'
    valid_depths = [depth for _, depth in depths]
    if valid_depths and all(d is not None for d in valid_depths):
        # Individual rows below also reject a wrong depth at any station.
        measured[label] = valid_depths[0]
    rows = evaluate(part, measured)
    source = 'S144 p.144 table 2-8-25 and equation 2.1'
    spec = BOTTOM[str(part.size)] if part.mounting == 'T' else BLOCKS[f'CGH{part.size}CA']
    pitch, end = float(spec['P']), float(spec['E'])
    count = round((part.length-2*end)/pitch)+1
    if count == 1 and len(stations) == 1:
        # A single mounting axis has no measurable pitch. Keep the printed
        # requirement visible without manufacturing a measurement from P.
        rows.rows = [(GAP, *row[1:3], '-', '', row[5],
                      'DECLARED GAP: one-station rail has no second axis from which to measure pitch.')
                     if row[1] == 'rail.P' else row for row in rows.rows]
    rows.eq('rail mounting station count', count, len(stations), source)
    depth_source = spec['source'] + ' p.' + spec['page']
    rows.eq('rail depth station count', count, len(depths), depth_source)
    for i in range(count):
        y, depth = depths[i] if i < len(depths) else (None, None)
        rows.num(f'rail depth {i+1} station', end+i*pitch, y, 1e-6, source)
        rows.num(f'rail depth {i+1}', float(spec['depth' if part.mounting == 'T' else 'h']),
                 depth, 1e-6, depth_source)

    for i in range(count):
        station = stations[i] if i < len(stations) else (None, None)
        rows.num(f'rail hole {i+1} from first end', end+i*pitch, station[0], 1e-6, source)
        rows.num(f'rail hole {i+1} on centerline', 0, station[1], 1e-6, source)
    last = measured['rail.L']-stations[-1][0] if stations else None
    rows.num('rail last end distance', end, last, 1e-6, source)
    if part.mounting == 'R':
        # A nominal cylindrical diameter alone does not prove a through bore.
        # Require its measured boundaries at the bottom and counterbore floor.
        bounds = single_body_bounds(measurement)
        circles = circular_boundaries(edges)
        small = [c for c in hole_cylinders(faces, tol=1e-7)
                 if abs(c['axis'][2]) > 1-1e-9
                 and abs(2*c['radius']-float(spec['d'])) < 1e-6]
        small.sort(key=lambda c: c['origin'][1])
        large = [c for c in hole_cylinders(faces, tol=1e-7)
                 if abs(c['axis'][2]) > 1-1e-9
                 and abs(2*c['radius']-float(spec['D'])) < 1e-6]
        for i in range(count):
            opens = None
            if bounds and i < len(small) and i < len(depths):
                cylinder = small[i]
                x, y, _ = cylinder['origin']
                levels = sorted({round(z, 7) for cx, cy, r, z in circles
                                 if abs(cx-x) < 1e-7 and abs(cy-y) < 1e-7
                                 and abs(r-cylinder['radius']) < 1e-7})
                depth = depths[i][1]
                if depth is not None:
                    # Matching heights do not establish a connection when
                    # the counterbore axis is displaced laterally.
                    coaxial = [c for c in large
                               if abs(c['origin'][0]-x) < 1e-7
                               and abs(c['origin'][1]-y) < 1e-7]
                    opens = (len(coaxial) == 1 and len(levels) == 2
                             and abs(levels[0]-bounds[0][2]) < 1e-7
                             and abs(levels[1]-(bounds[1][2]-depth)) < 1e-7)
            rows.eq(f'rail bore {i+1} opens from bottom to counterbore', True, opens,
                    depth_source)
        counterbores = [c for c in hole_cylinders(faces, tol=1e-7)
                        if abs(c['axis'][2]) > 1-1e-9
                        and abs(2*c['radius']-float(spec['D'])) < 1e-6]
        rows.eq('rail counterbore count', count, len(counterbores), source)
        positions = sorted((c['origin'][1], c['origin'][0]) for c in counterbores)
        bounds = single_body_bounds(measurement)
        for i in range(count):
            y, x = positions[i] if i < len(positions) else (None, None)
            rows.num(f'rail counterbore {i+1} from first end', end+i*pitch,
                     y-bounds[0][1] if y is not None and bounds else None, 1e-6, source)
            rows.num(f'rail counterbore {i+1} on centerline', 0,
                     x-(bounds[0][0]+bounds[1][0])/2 if x is not None and bounds else None,
                     1e-6, source)
    return rows


def block_measurements(measurement, faces):
    """Extract envelope and a four-hole rectangular grid in X/Y.

    Coordinates are relative to the measured body, so translation cannot
    supply an assembly-height datum. No catalog value selects cylinders.
    Six-hole flanges have outer rows at C and a center row at C1.
    """
    bounds = single_body_bounds(measurement)
    if bounds is None:
        return {}, []
    lo, hi = bounds
    result = {'block.W': hi[0]-lo[0], 'block.L': hi[1]-lo[1]}
    holes = [c for c in hole_cylinders(faces, tol=1e-7)
             if abs(c['axis'][2]) > 1-1e-9]
    stations = sorted((c['origin'][0]-lo[0], c['origin'][1]-lo[1],
                       2*c['radius']) for c in holes)
    xs = sorted({round(x, 7) for x, _, _ in stations})
    ys = sorted({round(y, 7) for _, y, _ in stations})
    diameters = {d for _, _, d in stations}
    pairs = {(round(x, 7), round(y, 7)) for x, y, _ in stations}
    rectangular = len(stations) == 4 and len(pairs) == 4 and len(xs) == len(ys) == 2
    flange = (len(stations) == 6 and len(pairs) == 6 and len(xs) == 3 and len(ys) == 4
              and pairs == {(xs[0], ys[0]), (xs[0], ys[3]),
                            (xs[2], ys[0]), (xs[2], ys[3]),
                            (xs[1], ys[1]), (xs[1], ys[2])})
    if (rectangular or flange) and len(diameters) == 1:
        result.update({'block.B': xs[-1]-xs[0], 'block.C': ys[-1]-ys[0],
                       'block.B1': xs[0], 'block.M': diameters.pop()})
    if flange and len({d for _, _, d in stations}) == 1:
        result['block.C1'] = ys[2]-ys[1]
    return result, stations


def block_depths(measurement, faces, edges):
    """Measure blind-hole depths from their top and bottom circular edges."""
    bounds = single_body_bounds(measurement)
    if bounds is None:
        return []
    lo, hi = bounds
    circles = circular_boundaries(edges)
    result = []
    for cylinder in hole_cylinders(faces, tol=1e-7):
        if abs(cylinder['axis'][2]) <= 1-1e-9:
            continue
        x, y, _ = cylinder['origin']
        radius = cylinder['radius']
        levels = sorted({round(z, 7) for cx, cy, r, z in circles
                         if abs(cx-x) < 1e-7 and abs(cy-y) < 1e-7
                         and abs(r-radius) < 1e-7})
        depth = None
        if len(levels) == 2 and abs(levels[-1]-hi[2]) < 1e-7 and lo[2] < levels[0]:
            depth = levels[-1]-levels[0]
        result.append((x-lo[0], y-lo[1], depth))
    return sorted(result, key=lambda row: row[:2])


def flange_hole_spans(measurement, faces, edges):
    """Measure outer-column hole extents without inferring an underside face.

    The p.148 end view labels the flange underside T1 below its top. The
    four outer holes open through this flange. A circular lower boundary
    alone cannot distinguish its underside from a blind-hole floor, so this
    measurement never supplies block.T1. Center holes open into the rail clearance.
    Require a six-hole grid before selecting its outer columns.
    """
    measured, stations = block_measurements(measurement, faces)
    if 'block.C1' not in measured:
        return []
    xs = sorted({x for x, _, _ in stations})
    return [(x, y, depth) for x, y, depth in block_depths(measurement, faces, edges)
            if min(abs(x-xs[0]), abs(x-xs[-1])) < 1e-7]


def evaluate_block(part, measurement, faces, edges=()):
    """Check every mounting position, not merely grid span or first hole."""
    if part.kind != 'block':
        raise ValueError('block measurement adapter requires a block-only code')
    measured, stations = block_measurements(measurement, faces)
    if part.model.endswith('C') and 'block.C1' not in measured:
        measured = {k: v for k, v in measured.items() if k in ('block.W', 'block.L')}
    depths = block_depths(measurement, faces, edges)
    spec = BLOCKS[part.model]
    if spec.get('l') and len(depths) == 4 and all(d is not None for _, _, d in depths):
        measured['block.l'] = depths[0][2]
    flange_depths = flange_hole_spans(measurement, faces, edges) if part.model.endswith('C') else []
    rows = evaluate(part, measured)
    source = spec['source'] + ' p.' + spec['page']
    bounds = single_body_bounds(measurement)
    rows.num('block height H-H1', float(spec['H'])-float(spec['H1']),
             bounds[1][2]-bounds[0][2] if bounds else None, 1e-6, source,
             'Difference of printed assembly datums H and H1; measured block envelope height. '
             'This does not establish either assembly datum separately.')
    flange = part.model.endswith('C')
    if flange:
        rows.eq('block flange opening count', 4, len(flange_depths), source)
        for i in range(4):
            depth = flange_depths[i][2] if i < len(flange_depths) else None
            rows.num(f'block flange opening {i+1} axial span', float(spec['T1']),
                     depth, 1e-6, source,
                     'Nominal through-hole span T1. Circular boundaries alone do not '
                     'establish an exterior underside: block.T1 and threaded T '
                     'remain separate, unmeasured requirements.')
    rows.eq('block mounting hole count', 6 if flange else 4, len(stations), source)
    width, length, b, c = (float(spec[k]) for k in ('W', 'L', 'B', 'C'))
    expected = [(x, y) for x in ((width-b)/2, (width+b)/2)
                for y in ((length-c)/2, (length+c)/2)]
    if flange:
        c1 = float(spec['C1'])
        expected.extend((width/2, y) for y in ((length-c1)/2, (length+c1)/2))
    expected.sort()
    for i, (x, y) in enumerate(expected):
        actual = stations[i] if i < len(stations) else (None, None, None)
        for label, wanted, got in (('X', x, actual[0]), ('Y', y, actual[1]),
                                    ('diameter', float(spec['M']), actual[2])):
            if label == 'Y' and 'DD' in part.options:
                rows.rows.append((GAP, f'block hole {i+1} Y', '-', '-', '',
                                  'S141 p.141 table 2-8-18',
                                  'DECLARED GAP: total DD length does not locate holes from the extended ends.'))
            else:
                rows.num(f'block hole {i+1} {label}', wanted, got, 1e-6, source)
    if spec.get('l'):
        rows.eq('block depth station count', 4, len(depths), source)
        for i, (x, y) in enumerate(expected):
            actual = depths[i] if i < len(depths) else (None, None, None)
            for label, wanted, got in (('X', x, actual[0]), ('Y', y, actual[1]),
                                       ('depth', float(spec['l']), actual[2])):
                if label == 'Y' and 'DD' in part.options:
                    rows.rows.append((GAP, f'block blind hole {i+1} Y', '-', '-', '',
                                      'S141 p.141 table 2-8-18',
                                      'DECLARED GAP: total DD length does not locate holes from the extended ends.'))
                else:
                    rows.num(f'block blind hole {i+1} {label}', wanted, got, 1e-6, source)
    return rows


def assembly_bounds(measurement):
    """Identify the unique lowest body as rail, without expected dimensions.

    Coordinates are X across, Y along and Z up. All bodies must be closed,
    finite and have positive extents. An ambiguous lowest datum supplies no
    measurements; component order and component names never select the rail.
    """
    bodies = measurement.get('bodies', [])
    if not isinstance(bodies, (list, tuple)):
        return None, []
    bounds = []
    for body in bodies:
        box = body_bounds(body)
        if box is None:
            return None, []
        bounds.append(box)
    if len(bounds) < 2:
        return None, []
    lowest = min(lo[2] for lo, hi in bounds)
    candidates = [i for i, (lo, hi) in enumerate(bounds) if abs(lo[2]-lowest) < 1e-7]
    if len(candidates) != 1:
        return None, []
    rail = bounds.pop(candidates[0])
    return rail, sorted(bounds, key=lambda box: (box[0][1], box[0][0], box[0][2]))


def evaluate_assembly(part, measurement, components=()):
    """Check every block's assembly datums against the measured rail bottom.

    Per-body face and edge replies establish mounting patterns and depths.
    Bounds alone cannot establish internal dimensions; absent replies fail.
    Both lateral overhangs and every block are checked independently.
    """
    if part.kind != 'assembly':
        raise ValueError('assembly measurement adapter requires an assembly code')
    rail, blocks = assembly_bounds(measurement)
    shared = {}
    if rail:
        lo, hi = rail
        shared = {'rail.WR': hi[0]-lo[0], 'rail.L': hi[1]-lo[1], 'rail.HR': hi[2]-lo[2]}
    measured = dict(shared)
    if rail and blocks:
        lo, hi = blocks[0]
        measured.update({'block.W': hi[0]-lo[0], 'block.L': hi[1]-lo[1],
                         'block.H': hi[2]-rail[0][2], 'block.H1': lo[2]-rail[0][2],
                         'block.N': rail[0][0]-lo[0]})
    component_rows = []
    for index, box in enumerate(([rail] + blocks) if rail else []):
        matches = [item for item in components if single_body_bounds(item[0]) == box]
        # Never borrow another component's faces or silently select a duplicate.
        faces, edges = matches[0][1:] if len(matches) == 1 else ([], [])
        body_measurement = {'bodies': [{'closed': True, 'bbox': {'min': box[0], 'max': box[1]}}]}
        if index == 0:
            component = replace(part, kind='rail', model=None, count=0)
            extracted, _ = rail_measurements(body_measurement, faces, part.mounting)
            depths = rail_depths(body_measurement, faces, edges, part.mounting)
            if depths and all(d is not None for _, d in depths):
                extracted['rail.depth' if part.mounting == 'T' else 'rail.h'] = depths[0][1]
            measured.update(extracted)
            checked = evaluate_rail(component, body_measurement, faces, edges)
            prefix = 'component rail '
        else:
            component = replace(part, kind='block', length=None, count=1)
            extracted, _ = block_measurements(body_measurement, faces)
            depths = block_depths(body_measurement, faces, edges)
            if len(depths) == 4 and all(d is not None for _, _, d in depths):
                extracted['block.l'] = depths[0][2]
            if index == 1:
                measured.update(extracted)
            checked = evaluate_block(component, body_measurement, faces, edges)
            prefix = f'component block {index} '
        for row in checked.rows:
            if row[1] not in ('block.H', 'block.H1', 'block.N'):
                component_rows.append((row[0], prefix + row[1], *row[2:]))
    rows = evaluate(part, measured)
    rows.rows.extend(component_rows)
    spec = BLOCKS[part.model]
    source = spec['source'] + ' p.' + spec['page']
    rows.eq('assembly closed body count', part.count+1,
            len(measurement.get('bodies', [])) if rail else None, source)
    rows.eq('assembly block count', part.count, len(blocks) if rail else None, source)
    for i in range(part.count):
        box = blocks[i] if i < len(blocks) else None
        values = {}
        if box and rail:
            lo, hi = box
            values = {'H': hi[2]-rail[0][2], 'H1': lo[2]-rail[0][2],
                      'N left': rail[0][0]-lo[0], 'N right': hi[0]-rail[1][0],
                      'W': hi[0]-lo[0], 'L': hi[1]-lo[1]}
        for label in ('H', 'H1', 'N left', 'N right', 'W', 'L'):
            rows.num(f'assembly block {i+1} {label}', float(spec[label.split()[0]]),
                     values.get(label), 1e-6, source)
        fits = None
        if box and rail:
            fits = box[0][1] >= rail[0][1]-1e-6 and box[1][1] <= rail[1][1]+1e-6
        rows.eq(f'assembly block {i+1} within rail ends', True, fits, 'S144 p.144')
    for i in range(1, len(blocks)):
        rows.eq(f'assembly blocks {i} and {i+1} do not overlap', True,
                blocks[i][0][1] >= blocks[i-1][1][1]-1e-6, source)
    return rows


def check(part, design, out):
    """Measure component interfaces; unsupported dimensions remain failures."""
    if part.kind == 'assembly':
        replies = run_measure(design, [
            {'command': 'inspect.measure', 'params': {}},
        ], out, 'cg-assembly')
        measurement = replies[0]
        bodies = measurement.get('bodies', [])
        names = [body.get('name') for body in bodies]
        components = []
        if all(isinstance(name, str) and name for name in names) and len(set(names)) == len(names):
            for body in bodies:
                geometry = run_measure(design, [
                    {'command': 'model.faces', 'params': {'body': body['name']}},
                    {'command': 'model.edges', 'params': {'body': body['name']}},
                ], out, f'cg-assembly-component-{len(components)}')
                faces, edges = [reply[key] if isinstance(reply, dict) else reply[0][key]
                                for reply, key in zip(geometry, ('faces', 'edges'))]
                components.append(({'bodies': [body]}, faces, edges))
        return evaluate_assembly(part, measurement, components)
    replies = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': part.code}},
        {'command': 'model.edges', 'params': {'body': part.code}},
    ], out, 'cg-' + part.kind)
    reply = replies[1]
    faces = reply['faces'] if isinstance(reply, dict) else reply[0]['faces']
    edge_reply = replies[2]
    edges = edge_reply['edges'] if isinstance(edge_reply, dict) else edge_reply[0]['edges']
    adapter = evaluate_rail if part.kind == 'rail' else evaluate_block
    return adapter(part, replies[0], faces, edges)
