"""Independent printed-dimension checker; never reads the design tables.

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
                    yield 'block.L', sealed_length(part), seal['source'] + ' p.' + seal['page']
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


def sealed_length(part):
    """Overall block length for this code: table 2-8-18 with DD."""
    if 'DD' not in part.options:
        return float(BLOCKS[part.model]['L'])
    seal = SEALS[f'CG{part.size}{part.model[-2]}']
    return float(seal['DD_CS' if 'CS' in part.options else 'DD'])


def unmodelled(name):
    """Why a printed value has no geometry, or None when it must be measured."""
    if name == 'rail.thread_pitch':
        return 'threaded holes are modeled as nominal cylinders without a pitch.'
    if name.startswith('bolt_cap.'):
        return 'rail hole caps are an accessory and are not modeled.'
    if name.startswith('cover_jig.'):
        return 'the cover strip and its end jigs are accessories and are not modeled.'
    return None


def evaluate(part, measurements):
    """Compare independent measurements; no fallback to the specification."""
    rows = Rows()
    for name, expected, source in requirements(part):
        why = unmodelled(name)
        if why:
            rows.rows.append((GAP, name, f'{expected:.4g}', '-', '', source,
                              'DECLARED GAP: ' + why))
            continue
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


def rail_cylinder_groups(faces):
    """Group measured vertical radii within geometric tolerance, not by labels.

    Keep each original radius for individual diameter checks. A representative
    is never averaged or substituted into another cylinder's measurement.
    """
    cylinders = [c for c in hole_cylinders(faces, tol=1e-7)
                 if abs(c['axis'][2]) > 1-1e-9]
    groups = []
    for cylinder in sorted(cylinders, key=lambda c: c['radius']):
        if not groups or cylinder['radius']-groups[-1][0]['radius'] > 1e-7:
            groups.append([])
        groups[-1].append(cylinder)
    return groups


def rail_measurements(measurement, faces, mounting):
    """Extract rail X width, Y length, Z height and vertical mounting axes.

    No design parameters or catalog dimensions are used for extraction.
    A single rail body is required. Cylinder groups use measured radii, so a
    wrong diameter cannot be silently replaced by its expected value.
    Axial depths are extracted separately from measured rim edges.
    """
    bounds = single_body_bounds(measurement)
    if bounds is None:
        return {}, []
    lo, hi = bounds
    result = {'rail.WR': hi[0]-lo[0], 'rail.L': hi[1]-lo[1],
              'rail.HR': hi[2]-lo[2]}
    groups = rail_cylinder_groups(faces)
    if not groups:
        return result, []
    small = groups[0]
    radii = [group[0]['radius'] for group in groups]
    stations = sorted((c['origin'][1]-lo[1], c['origin'][0]-(lo[0]+hi[0])/2)
                      for c in small)
    if len(groups) == (1 if mounting == 'T' else 2):
        result['rail.thread_d' if mounting == 'T' else 'rail.d'] = 2*radii[0]
    if mounting == 'R' and len(groups) >= 2:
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


def rim_levels(edges, cylinder):
    """Measured circular rim heights, including profile intersections.

    Project each rim to XY and validate its radius, center and arc length.
    A sloped profile can split a rim or give it varying Z. Keep its highest
    measured point, rather than requiring a full horizontal circle.
    """
    from runtime.proof.section import Edge
    x, y, _ = cylinder['origin']
    found = []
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
        try:
            arc = Edge(a[:2], b[:2], m[:2])
        except (ZeroDivisionError, ValueError):
            continue
        if (math.dist(arc.c, (x, y)) > 1e-7
                or abs(arc.r-cylinder['radius']) > 1e-7
                or abs(arc.length()-edge['length']) > 1e-7):
            continue
        found.append(max(a[2], m[2], b[2]))
    return levels(found)


def rail_depths(measurement, faces, edges, mounting):
    """Return (station from first end, depth or None) from boundary levels.

    A depth needs precisely two measured rim levels at its measured cylinder.
    Top counterbores must open at the top; bottom blind holes at the bottom.
    No expected dimension selects or repairs a measured depth.
    """
    bounds = single_body_bounds(measurement)
    if bounds is None:
        return []
    lo, hi = bounds
    groups = rail_cylinder_groups(faces)
    if len(groups) != (1 if mounting == 'T' else 2):
        return []
    result = []
    for cylinder in groups[-1]:
        _, y, _ = cylinder['origin']
        levels = rim_levels(edges, cylinder)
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
    # Keep topology failures separate from measured bore positions. Missing
    # counterbores must not erase the stations of the remaining bores.
    groups = rail_cylinder_groups(faces)
    rows.eq('rail vertical cylinder radius group count',
            1 if part.mounting == 'T' else 2, len(groups), source)
    rows.eq('rail vertical cylinder axis count',
            count * (1 if part.mounting == 'T' else 2),
            sum(len(group) for group in groups), source)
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
    groups = rail_cylinder_groups(faces)
    labels = ('thread_d',) if part.mounting == 'T' else ('d', 'D')
    for group_index, diameter_label in enumerate(labels):
        group = groups[group_index] if len(groups) == len(labels) else []
        group = sorted(group, key=lambda c: c['origin'][1])
        rows.eq(f'rail {diameter_label} cylinder count', count, len(group), depth_source)
        for i in range(count):
            diameter = 2*group[i]['radius'] if i < len(group) else None
            rows.num(f'rail hole {i+1} {diameter_label}', float(spec[diameter_label]),
                     diameter, 1e-6, depth_source)
    last = measured['rail.L']-stations[-1][0] if stations else None
    rows.num('rail last end distance', end, last, 1e-6, source)
    if part.mounting == 'R':
        # A nominal cylindrical diameter alone does not prove a through bore.
        # Require its measured boundaries at the bottom and counterbore floor.
        bounds = single_body_bounds(measurement)
        circles = circular_boundaries(edges)
        small = list(groups[0]) if len(groups) == 2 else []
        small.sort(key=lambda c: c['origin'][1])
        large = list(groups[1]) if len(groups) == 2 else []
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
        counterbores = list(groups[1]) if len(groups) == 2 else []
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


def planes(faces, axis):
    """(sign, coordinate, centroid) of planar faces normal to one axis."""
    out = []
    for face in faces:
        normal, centroid = face.get('plane_normal'), face.get('centroid')
        if face.get('surface_type') != 'plane' or not normal or not centroid:
            continue
        # Blind side-port end disks are not rail-clearance walls.
        # Identify them from measured geometry, without catalog dimensions.
        disk = False
        for wall in faces:
            cylinder = wall.get('cylinder')
            if axis != 0 or not cylinder or 'area' not in face:
                continue
            direction = cylinder['axis']
            if abs(direction[axis]) < 1-1e-7:
                continue
            if (all(abs(centroid[i]-cylinder['origin'][i]) < 1e-7
                    for i in range(3) if i != axis)
                    and abs(face['area']-math.pi*cylinder['radius']**2) < 1e-7):
                disk = True
                break
        if disk:
            continue
        length = math.sqrt(sum(v*v for v in normal))
        if length and abs(normal[axis])/length > 1-1e-7:
            out.append((1 if normal[axis] > 0 else -1, centroid[axis], centroid))
    return out


def levels(values):
    out = []
    for value in sorted(values):
        if not out or value-out[-1] > 1e-6:
            out.append(value)
    return out


def single(values):
    """The one measured level, or nothing when faces disagree."""
    found = levels(values)
    return found[0] if len(found) == 1 else None


def axis_cylinders(faces, axis):
    return [c for c in hole_cylinders(faces, tol=1e-7) if abs(c['axis'][axis]) > 1-1e-9]


def hole_depth(circles, cylinder, top, edges=()):
    """Axial span between the two full circular edges of a vertical hole."""
    x, y, _ = cylinder['origin']
    found = sorted({round(z, 7) for cx, cy, r, z in circles
                    if abs(cx-x) < 1e-7 and abs(cy-y) < 1e-7
                    and abs(r-cylinder['radius']) < 1e-7})
    if len(found) != 2:
        found = rim_levels(edges, cylinder)
    if len(found) == 2 and abs(found[1]-top) < 1e-7:
        return found[1]-found[0]
    return None


def block_measurements(measurement, faces, edges=(), datum=0.0):
    """Measure every printed block dimension on one block body.

    X is across, Y along and Z up; datum is the rail mounting face. Values come
    from the body envelope, planar faces, cylinder axes and circular edges
    only. A feature that cannot be identified supplies no value, so its row
    fails. Returns (values, holes) with hole stations measured from the first
    end face and the low X side.
    """
    bounds = single_body_bounds(measurement)
    if bounds is None:
        return {}, {}
    lo, hi = bounds
    center, width, top = (lo[0]+hi[0])/2, hi[0]-lo[0], hi[2]
    values = {'block.W': width, 'block.H': top-datum, 'block.H1': lo[2]-datum}
    holes = {'outer': [], 'center': []}

    # Y faces, in order: nipple end, first end face, core start, pockets,
    # core end, last end face.
    along = levels(c for _, c, _ in planes(faces, 1))
    end = core0 = core1 = None
    if len(along) >= 5 and abs(along[0]-lo[1]) < 1e-6 and abs(along[-1]-hi[1]) < 1e-6:
        end, core0, core1 = along[1], along[2], along[-2]
        values.update({'block.G': end-along[0], 'block.L': along[-1]-end,
                       'block.L1': core1-core0})

    walls = planes(faces, 0)
    # N is the mouth datum, below the sculpted bearing raceways.
    inward = [(sign, c, q) for sign, c, q in walls
              if (sign > 0 and c < center) or (sign < 0 and c > center)]
    if inward:
        mouth_z = min(q[2] for _, _, q in inward)
        walls = [(sign, c, q) for sign, c, q in inward
                 if abs(q[2]-mouth_z) < 1e-6]
    left = [c for sign, c, q in walls if sign > 0 and c < center ]
    right = [c for sign, c, q in walls if sign < 0 and c > center ]
    left = [min(left)] if left else []
    right = [max(right)] if right else []
    slot = None
    if single(left) is not None and single(right) is not None:
        slot = single(right)-single(left)
        values['block.N'] = single(left)-lo[0]
        values['block.N right'] = hi[0]-single(right)

    ground, flange = [], []
    for sign, z, centroid in planes(faces, 2):
        offset = abs(centroid[0]-center)
        if sign > 0 or abs(z-lo[2]) < 1e-6 or slot is None or offset < slot/2:
            continue
        (ground if offset > width/2-1 else flange).append(z)
    if single(ground) is not None:
        values['block.T'] = top-single(ground)
    if single(flange) is not None:
        values['block.T1'] = top-single(flange)

    vertical = axis_cylinders(faces, 2)
    mounting = [c for c in vertical if abs(c['origin'][0]-center) > 1e-6]
    span = max((abs(c['origin'][0]-center) for c in mounting), default=0)
    outer = [c for c in mounting if abs(abs(c['origin'][0]-center)-span) < 1e-6]
    radius = single(c['radius'] for c in outer)
    if radius is None or end is None:
        return values, holes
    middle = [c for c in vertical if abs(c['origin'][0]-center) <= 1e-6]
    inner = [c for c in mounting if c not in outer and abs(c['radius']-radius) < 1e-7]
    ports = sorted(c['origin'][1] for c in middle if abs(c['radius']-radius) >= 1e-7)
    values['block.M'] = 2*radius
    circles = circular_boundaries(edges)

    def station(c):
        return (c['origin'][0]-lo[0], c['origin'][1]-end, 2*c['radius'],
                hole_depth(circles, c, top, edges))

    # Mounting columns lie on opposite sides of the measured center. Group
    # by side so coordinate noise cannot split a column across rounding bins.
    holes['outer'] = sorted((station(c) for c in outer),
                            key=lambda row: (row[0] > width/2, row[1]))
    # The additional pair spans C1 across X at the longitudinal midpoint.
    holes['center'] = sorted((station(c) for c in inner), key=lambda row: row[0])
    xs = levels(x for x, _, _, _ in holes['outer'])
    ys = levels(y for _, y, _, _ in holes['outer'])
    if len(holes['outer']) == 4 and len(xs) == len(ys) == 2:
        values.update({'block.B': xs[1]-xs[0], 'block.B1': xs[0], 'block.C': ys[1]-ys[0]})
        if len(ports) == 2:
            values['block.K1'] = (ys[0]+end)-ports[0]
            values['block.K1 far end'] = ports[1]-(ys[1]+end)
        depths = [d for _, _, _, d in holes['outer']]
        if all(d is not None for d in depths) and single(depths) is not None:
            values['block.l'] = single(depths)
    if len(holes['center']) == 2:
        values['block.C1'] = holes['center'][1][0]-holes['center'][0][0]

    sides = axis_cylinders(faces, 0)
    ys = levels(c['origin'][1] for c in sides)
    height = single(c['origin'][2] for c in sides)
    if len(ys) == 2 and height is not None:
        values['block.K2'] = core0-ys[0]
        values['block.K2 far end'] = ys[1]-core1
        values['block.H3'] = top-height
    nipple = axis_cylinders(faces, 1)
    if len(nipple) == 1:
        values['block.H2'] = top-nipple[0]['origin'][2]
    return values, holes


def hole_rows(rows, spec, holes, length, source):
    """Each mounting hole's own position, diameter and depth."""
    width, b, c = (float(spec[k]) for k in ('W', 'B', 'C'))
    flange = bool(spec['T1'])
    outer = sorted((x, y) for x in ((width-b)/2, (width+b)/2)
                   for y in ((length-c)/2, (length+c)/2))
    groups = [('outer', outer, float(spec['T1' if flange else 'l']))]
    if spec['C1']:
        c1 = float(spec['C1'])
        groups.append(('center', [((width-c1)/2, length/2), ((width+c1)/2, length/2)], float(spec['T1'])))
    rows.eq('block mounting hole count', 6 if spec['C1'] else 4,
            len(holes.get('outer', [])) + len(holes.get('center', [])), source)
    for group, expected, depth in groups:
        actual = holes.get(group, [])
        label = 'block hole' if group == 'outer' else 'block center hole'
        for i, (x, y) in enumerate(expected):
            got = actual[i] if i < len(actual) else (None, None, None, None)
            rows.num(f'{label} {i+1} X', x, got[0], 1e-6, source)
            rows.num(f'{label} {i+1} Y', y, got[1], 1e-6, source)
            rows.num(f'{label} {i+1} diameter', float(spec['M']), got[2], 1e-6, source)
            if depth is not None:
                rows.num(f'{label} {i+1} depth', depth, got[3], 1e-6, source)


def evaluate_block(part, measurement, faces, edges=(), datum=0.0):
    """Check every printed block dimension and every mounting position."""
    if part.kind != 'block':
        raise ValueError('block measurement adapter requires a block-only code')
    measured, holes = block_measurements(measurement, faces, edges, datum)
    rows = evaluate(part, measured)
    spec = BLOCKS[part.model]
    source = spec['source'] + ' p.' + spec['page']
    for label in ('N', 'K1', 'K2'):
        name = 'block.' + label + (' right' if label == 'N' else ' far end')
        rows.num(name, float(spec[label]), measured.get(name), 1e-6, source)
    hole_rows(rows, spec, holes, sealed_length(part), source)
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
    """Check the rail and every block against the measured rail mounting face.

    Per-body face and edge replies establish each component's dimensions.
    Absent replies fail. Block spacing along the rail is not a catalog value.
    """
    if part.kind != 'assembly':
        raise ValueError('assembly measurement adapter requires an assembly code')
    rail, blocks = assembly_bounds(measurement)
    rows = Rows()
    spec = BLOCKS[part.model]
    source = spec['source'] + ' p.' + spec['page']

    def geometry(box):
        matches = [item for item in components if single_body_bounds(item[0]) == box]
        # Never borrow another component's faces or silently select a duplicate.
        faces, edges = matches[0][1:] if len(matches) == 1 else ([], [])
        body = {'bodies': [{'closed': True, 'bbox': {'min': box[0], 'max': box[1]}}]}
        return body, faces, edges

    rail_part = replace(part, kind='rail', model=None, count=0)
    block_part = replace(part, kind='block', length=None, count=1)
    if rail:
        body, faces, edges = geometry(rail)
        checked = evaluate_rail(rail_part, body, faces, edges)
    else:
        checked = evaluate_rail(rail_part, {}, [])
    rows.rows.extend(checked.rows)
    for i in range(part.count):
        box = blocks[i] if i < len(blocks) else None
        prefix = f'block {i+1} '
        if box and rail:
            body, faces, edges = geometry(box)
            checked = evaluate_block(block_part, body, faces, edges, datum=rail[0][2])
        else:
            checked = evaluate_block(block_part, {}, [])
        rows.rows.extend((r[0], prefix + r[1], *r[2:]) for r in checked.rows)
        sides = (rail[0][0]-box[0][0], box[1][0]-rail[1][0]) if box and rail else (None, None)
        rows.num(prefix + 'N from rail left', float(spec['N']), sides[0], 1e-6, source)
        rows.num(prefix + 'N from rail right', float(spec['N']), sides[1], 1e-6, source)
        fits = None
        if box and rail:
            fits = box[0][1] >= rail[0][1]-1e-6 and box[1][1] <= rail[1][1]+1e-6
        rows.eq(prefix + 'within rail ends', True, fits, 'S144 p.144')
    for i in range(1, len(blocks)):
        rows.eq(f'blocks {i} and {i+1} do not overlap', True,
                blocks[i][0][1] >= blocks[i-1][1][1]-1e-6, source)
    rows.eq('assembly closed body count', part.count+1,
            len(measurement.get('bodies', [])) if rail else None, source)
    rows.eq('assembly block count', part.count, len(blocks) if rail else None, source)
    return rows


def check(part, design, out):
    """Measure every body by its own reported name; absent replies fail."""
    measurement = run_measure(design, [{'command': 'inspect.measure', 'params': {}}],
                              out, 'cg-' + part.kind)[0]
    bodies = measurement.get('bodies', [])
    names = [body.get('name') for body in bodies]
    components = []
    if all(isinstance(name, str) and name for name in names) and len(set(names)) == len(names):
        for index, body in enumerate(bodies):
            replies = run_measure(design, [
                {'command': 'model.faces', 'params': {'body': body['name']}},
                {'command': 'model.edges', 'params': {'body': body['name']}},
            ], out, f'cg-{part.kind}-body-{index}')
            faces, edges = [reply[key] if isinstance(reply, dict) else reply[0][key]
                            for reply, key in zip(replies, ('faces', 'edges'))]
            components.append(({'bodies': [body]}, faces, edges))
    if part.kind == 'assembly':
        return evaluate_assembly(part, measurement, components)
    faces, edges = components[0][1:] if len(components) == 1 else ([], [])
    adapter = evaluate_rail if part.kind == 'rail' else evaluate_block
    return adapter(part, measurement, faces, edges)
