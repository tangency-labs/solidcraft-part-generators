"""Independent body-bound and cylindrical mounting-interface measurements."""
from math import atan2, dist, pi
import re

from runtime.check import GAP, Rows, run_measure, hole_cylinders, uniq
from .catalogue import parse, DATA
from runtime.table import read_csv


def omission(rows, name, expected, source, reason):
    """Declare unimplemented geometry without inventing a measured value.

    Rows.gap(None) correctly fails missing measurements of implemented geometry.
    These rows describe deliberate omissions instead; numerical measurement rows
    above still fail if bodies or mounting faces are missing.
    """
    if not reason.strip():
        raise ValueError('an omission needs a reason')
    rows.rows.append((GAP, name, f'{expected:.4g}', '-', '', source,
                      'DECLARED GAP: ' + reason))


def mounting_cylinders(faces, upper=False, paired=False):
    """Select coaxial walls by radial order, independent of nominal size.

    The lower rail bore and block mounting wall are the inner cylinders;
    the rail counterbore is the outer cylinder on each measured axis line.
    """
    groups = []
    for hole in hole_cylinders(faces):
        if abs(hole['axis'][2]) <= .999:
            continue
        group = next((g for g in groups
                      if dist(g[0]['origin'][:2], hole['origin'][:2]) < .005), None)
        if group is None:
            groups.append([hole])
        else:
            group.append(hole)
    return [sorted(g, key=lambda h: h['radius'])[-1 if upper else 0]
            for g in groups if not paired or len(g) == 2]


def mounting(rows, faces, part, block=None, box=None, rail_box=None):
    """Measure axes from model faces; never use design parameters as actuals."""
    holes = mounting_cylinders(faces)
    source = 'S7 p.38-43'
    if block is not None:
        d = block['hole_d'] if block['hole'] == 'through' else float(block['M'][1:])
        # The screw clearance below each hole is a wider cylinder; it is appearance.
        rows.eq('block mounting hole count', 4, len(holes), source)
        for i, hole in enumerate(holes):
            rows.num(f'block mounting diameter {i+1}', d, 2*hole['radius'], .005, source, 'Nominal hole; thread helix not modeled')
        xs = uniq([h['origin'][0] for h in holes])
        ys = uniq([h['origin'][1] for h in holes])
        rows.num('block C', block['C'], xs[-1]-xs[0] if len(xs)==2 else None, .005, source)
        rows.num('block B', block['B'], ys[-1]-ys[0] if len(ys)==2 else None, .005, source)
        # Spacing alone accepts a translated pattern, or four cylinders at only
        # two diagonal positions. Require each printed B/C grid intersection.
        for x in xs:
            for y in ys:
                rows.eq('block mounting grid '+str(x)+','+str(y), 1,
                        sum(abs(h['origin'][0]-x)<.005 and
                            abs(h['origin'][1]-y)<.005 for h in holes), source)
        for side, index in (('left', 0), ('right', -1)):
            margin = None
            if len(ys) == 2 and box:
                margin = (ys[0]-box['min'][1] if index == 0
                          else box['max'][1]-ys[-1])
            rows.num('block B1 '+side, block['B1'], margin, .005, source)
            # The plan view centers C on L1: two equal derived end margins.
            end = None
            if len(xs) == 2 and box:
                end = (xs[0]-box['min'][0] if index == 0
                       else box['max'][0]-xs[-1])
            rows.num('block C end margin '+side, (block['L1']-block['C'])/2,
                     end, .005, source, 'Derived from printed L1 and centered C')
        if part.kind == 'set':
            for side in ('left', 'right'):
                actual = None
                if box and rail_box:
                    actual = (rail_box['min'][1]-box['min'][1] if side == 'left'
                              else box['max'][1]-rail_box['max'][1])
                rows.num('assembly N '+side, block['N'], actual, .005, source)
    else:
        r = part.rail
        diameters = [('d', r['d']), ('D', r['D'])] if part.rail_mount == 'R' else [('S nominal diameter', float(r['S'][1:]))]
        for label, diameter in diameters:
            group = mounting_cylinders(faces, upper=label == 'D', paired=part.rail_mount == 'R')
            rows.eq('rail '+label+' hole count', part.holes, len(group), source)
            for i, h in enumerate(group):
                rows.num(f'rail {label} diameter {i+1}', diameter, 2*h['radius'], .005, source)
                rows.num(f'rail {label} centerline {i+1}', 0, h['origin'][1], .005, source)
            xs = uniq([h['origin'][0] for h in group])
            rows.num('rail '+label+' E left', part.end_distance, xs[0] if xs else None, .005, 'S7 p.37')
            rows.num('rail '+label+' E right', part.end_distance, part.rail_length-xs[-1] if xs else None, .005, 'S7 p.37')
            for i in range(1,len(xs)):
                rows.num(f'rail {label} P {i}', r['P'], xs[i]-xs[i-1], .005, 'S7 p.37')


def longitudinal_edges(edges, box):
    """Join collinear boundary fragments only when they cover the steel span.

    Use measured endpoints and lengths, never a requested feature dimension.
    Gaps and overlaps remain invalid evidence rather than being bridged.
    """
    groups = {}
    if not box:
        return []
    for edge in edges:
        a, b, mid = (edge[k] for k in ('start', 'end', 'mid'))
        if (abs(a[0]-b[0]) <= 1e-6 or abs(a[1]-b[1]) > 1e-6
                or abs(a[2]-b[2]) > 1e-6
                or dist(mid, [(x+y)/2 for x, y in zip(a, b)]) > 1e-6
                or abs(edge['length']-dist(a, b)) > 1e-6):
            continue
        key = next((k for k in groups if dist(k, a[1:]) < 1e-6), tuple(a[1:]))
        groups.setdefault(key, []).append(sorted((a[0], b[0])))
    result = []
    for (y, z), intervals in groups.items():
        cursor = box['min'][0]
        valid = True
        for start, end in sorted(intervals):
            if abs(start-cursor) > 1e-6:
                valid = False
            cursor = end
        if valid and abs(cursor-box['max'][0]) < 1e-6:
            a, b = [box['min'][0], y, z], [cursor, y, z]
            result.append(dict(start=a, end=b, mid=[(a[0]+b[0])/2, y, z],
                               length=cursor-a[0]))
    return result


def channel(rows, edges, part, box):
    """Check the offset section's longitudinal vertices independently of recipes.

    N is the block-to-rail datum, measured in mounting(), not channel width.
    The clearance is drawn, not printed; it is a geometry integrity check.
    """
    from .profile import channel_points
    points = channel_points(part.rail['WR'], part.rail['HR'])
    bottom = part.block['H1']
    expected = []
    for a, b in zip(points, points[1:]+points[:1]):
        if a[1] >= bottom:
            expected.append(a)
        if (a[1] < bottom) != (b[1] < bottom):
            t = (bottom-a[1])/(b[1]-a[1])
            expected.append((a[0]+t*(b[0]-a[0]), bottom))
    actual = []
    if box:
        for edge in longitudinal_edges(edges, box):
            a, b = edge['start'], edge['end']
            if (abs(a[1]-b[1]) < 1e-6 and abs(a[2]-b[2]) < 1e-6
                    and abs(a[1]) < part.rail['WR']/2+1
                    and a[2] <= part.rail['HR']+1):
                actual.append((a[1], a[2]))
    source = 'S7 p.43; drawn, not printed; 0.3 mm clearance'
    rows.eq('block channel boundary count', len(expected), len(actual), source)
    for i, point in enumerate(expected):
        rows.eq('block channel vertex '+str(i), 1,
                sum(dist(point, p) < .005 for p in actual), source)


def side_steps(rows, edges, part, box):
    """Measure T (and T1 on flange blocks) from full-length longitudinal edges near the two sides.

    Left and right are as seen from the grease nipple end. The nipple is at -X, so
    the viewer's left is +Y. Only the left side steps in (pp.38-42); the right one has no ledge.
    """
    detail = next(r for r in read_csv(DATA/'block-details.csv')
                  if r['key'] == part.series+part.size+part.load+part.mount)
    source = detail['source']+' '+detail['page']
    low, opposite = [], []
    outer = {-1: [], 1: []}
    if box:
        middle = (box['min'][1]+box['max'][1])/2
        half = (box['max'][1]-box['min'][1])/2
        for edge in longitudinal_edges(edges, box):
            a, b, mid = (edge[k] for k in ('start', 'end', 'mid'))
            if not (abs(a[0]-b[0]) > .005
                    and dist(mid, [(x+y)/2 for x, y in zip(a, b)]) < 1e-6
                    and abs(edge['length']-dist(a, b)) < 1e-6
                    and abs(a[1]-b[1]) < 1e-6 and abs(a[2]-b[2]) < 1e-6
                    and abs(min(a[0], b[0])-box['min'][0]) < .005
                    and abs(max(a[0], b[0])-box['max'][0]) < .005):
                continue
            offset = a[1]-middle
            if abs(abs(offset)-half) < .005:
                outer[-1 if offset < 0 else 1].append(a[2])
            if -half+.005 < offset < -.9*half:
                low.append(a[2])
            elif .9*half < offset < half-.005:
                opposite.append(a[2])
    # T ends at the horizontal side ledge: its inner and outer longitudinal
    # boundaries share a height. The top corner chamfer adds an inner edge at
    # H and moves the outer top edge below H; neither bounds this ledge.
    # Require a unique paired level rather than selecting by the expected T.
    ledges = {}
    for side, levels in ((-1, low), (1, opposite)):
        levels = uniq(levels)
        ledges[side] = [z for z in levels if any(abs(z-o) < .005 for o in outer[side])]
    left = ledges[1][0] if len(ledges[1]) == 1 else None
    rows.num('block T, left side seen from the nipple end (+Y)', float(detail['T']),
             box['max'][2]-left if left is not None else None, .005, source)
    rows.eq('steps on the right side seen from the nipple end (-Y)', 0,
            len(ledges[-1]) if outer[-1] else None, source)
    if part.series == 'HGW':
        under = [z for z in uniq(opposite) if left is not None and z < left-.005]
        # The flange underside is on the right too: at the plain face, or inside it on a part with a step there.
        plain = [z for z in uniq(low if ledges[-1] else outer[-1]) if left is not None and z < left-.005]
        actual = (box['max'][2]-under[0]
                  if len(under) == 1 and plain and abs(min(plain)-under[0]) < .005
                  else None)
        rows.num('block T1', float(detail['T1']), actual, .005, source)


def circular_levels(edges, origin, diameter):
    """Require complete circular coverage, allowing CAD seam-split arcs.

    All three edge samples must lie on the measured cylinder at one height.
    Arc lengths must agree with their angular sweep; overlaps and missing arcs
    cannot supply the circumference of a boundary.
    """
    radius = diameter/2
    groups = {}
    for edge in edges:
        points = [edge[k] for k in ('start', 'mid', 'end')]
        if any(abs(p[2]-points[0][2]) > .0025 or
               abs(dist(p[:2], origin[:2])-radius) > .0025 for p in points):
            continue
        angles = [atan2(p[1]-origin[1], p[0]-origin[0]) % (2*pi) for p in points]
        start, mid, end = angles
        if dist(points[0], points[2]) < 1e-6:
            if abs(edge['length']-pi*diameter) > .005 or abs((mid-start) % (2*pi)-pi) > .005/radius:
                continue
            intervals = [(0, 2*pi)]
        else:
            sweep = (end-start) % (2*pi)
            if (mid-start) % (2*pi) > sweep:
                start, sweep = end, 2*pi-sweep
            if abs(edge['length']-radius*sweep) > .005:
                continue
            stop = start+sweep
            intervals = ([(start, stop)] if stop <= 2*pi else
                         [(start, 2*pi), (0, stop-2*pi)])
        z = points[0][2]
        key = next((h for h in groups if abs(h-z) < .0025), z)
        groups.setdefault(key, []).extend(intervals)
    levels = []
    for z, intervals in groups.items():
        cursor = 0
        discrepancy = 0
        for start, stop in sorted(intervals):
            discrepancy += abs(start-cursor)*radius
            cursor = max(cursor, stop)
        discrepancy += abs(cursor-2*pi)*radius
        if discrepancy <= .005:
            levels.append(z)
    return uniq(levels)


def relieved_exit(edges, origin, diameter, relief_height=.5):
    """Projected circular coverage where the drawn base relief meets a bore.

    Retain the actual minimum exit height; only the angular coverage is
    projected. The ceiling bounds the drawn size-scaled relief.
    """
    projected = []
    heights = []
    for edge in edges:
        points = [edge[k] for k in ('start', 'mid', 'end')]
        if any(not -.005 <= p[2] <= relief_height or
               abs(dist(p[:2], origin[:2])-diameter/2) > .0025 for p in points):
            continue
        angles = [atan2(p[1]-origin[1], p[0]-origin[0]) % (2*pi) for p in points]
        sweep = (angles[2]-angles[0]) % (2*pi)
        if (angles[1]-angles[0]) % (2*pi) > sweep:
            sweep = 2*pi-sweep
        length = sweep*diameter/2
        variation = sum(abs(a[2]-b[2]) for a, b in zip(points, points[1:]))
        if not length-.005 <= edge['length'] <= length+variation+.005:
            continue
        projected.append(dict(edge, length=length,
                              **{k: [*p[:2], 0] for k, p in zip(('start', 'mid', 'end'), points)}))
        heights.extend(p[2] for p in points)
    return min(heights) if circular_levels(projected, origin, diameter) else None


def hole_depths(rows, edges, faces, part, block=None, *, rail_bore=False):
    """Measure depths between circular boundary edges of each cylindrical hole.

    Circular coverage is measured from edge samples and arc lengths, including
    seam-split boundaries. Missing or overlapping boundary data fails.
    """
    source = 'S7 p.38-43'
    if block is None and part.rail_mount == 'R' and not rail_bore:
        # The lower clearance bore and upper counterbore have separate walls.
        # Checking h alone would miss a blind or vertically displaced d bore.
        hole_depths(rows, edges, faces, part, rail_bore=True)
    if rail_bore:
        diameter = part.rail['d']
        bottom, top = 0, part.rail['HR']-part.rail['h']
        expected = top-bottom
        label = 'rail d bore depth'
    elif block is not None:
        diameter = block['hole_d'] if block['hole'] == 'through' else float(block['M'][1:])
        expected = block['M_depth']
        # Square blocks: thread depth l. Flange blocks: A through the flange (T1), B and C through the boss (T2).
        label = 'block mounting depth ' + ('l' if part.series != 'HGW' else 'T1' if part.mount == 'A' else 'T2')
        bottom, top = block['H']-expected, block['H']
    else:
        diameter = part.rail['D'] if part.rail_mount == 'R' else float(part.rail['S'][1:])
        expected = part.rail['h'] if part.rail_mount == 'R' else part.rail['hT']
        label = 'rail h' if part.rail_mount == 'R' else 'rail hT'
        top = part.rail['HR'] if part.rail_mount == 'R' else expected
        bottom = top-expected
    holes = mounting_cylinders(faces, upper=block is None and not rail_bore
                                and part.rail_mount == 'R',
                                paired=block is None and part.rail_mount == 'R')
    rows.eq(label+' axis count', 4 if block is not None else part.holes, len(holes), source)
    for i, hole in enumerate(holes):
        levels = circular_levels(edges, hole['origin'], 2*hole['radius'])
        # Both rail styles open through the drawn base relief. Require full
        # projected coverage; a lone blind-end circle is insufficient.
        if (rail_bore or (block is None and part.rail_mount == 'T')) and len(levels) == 1:
            exit_z = relieved_exit(edges, hole['origin'], 2*hole['radius'],
                                   .501*part.rail['HR']/22)
            if exit_z is not None:
                levels = [exit_z, *levels]
        actual = levels[-1]-levels[0] if len(levels) == 2 else None
        rows.num(label+' '+str(i+1), expected, actual, .005, source,
                 'Nominal cylindrical extent between measured circular boundaries')
        # Depth alone cannot distinguish a correctly placed bore from a shifted
        # one. Anchor both boundaries to the printed rail/block height datum.
        for datum, expected_z, actual_z in (
                ('bottom', bottom, levels[0] if len(levels) == 2 else None),
                ('top', top, levels[-1] if len(levels) == 2 else None)):
            rows.num(label+' '+str(i+1)+' '+datum+' Z', expected_z, actual_z,
                     .005, source, 'Boundary level relative to the rail base Z=0')


def rail_datums(rows, part, box):
    """Anchor the rail envelope to the datum used by E, HR and block H.

    Correct extents alone allow a displaced body to pass while its mounting
    cylinders remain at the expected coordinates. These are coordinate datum
    checks derived from the printed dimensions, not additional catalog values.
    """
    for axis, label, expected in ((0, 'start X', 0),
                                  (1, 'left Y', -part.rail['WR']/2),
                                  (2, 'base Z', 0)):
        rows.num('rail datum '+label, expected,
                 box['min'][axis] if box else None, .005, 'S7 p.37-43',
                 'Derived datum: E from the rail end, WR centered on holes, HR from the rail base')


def measured_faces(name, result):
    """Reject missing topology evidence before diagnosing missing features."""
    payload = result
    if isinstance(payload, list) and len(payload) == 1:
        payload = payload[0]
    faces = payload.get('faces') if isinstance(payload, dict) else None
    if not isinstance(faces, list) or not faces:
        raise ValueError(f'No measured faces for existing HG body {name}; '
                         'cannot determine whether its features are missing')
    return faces


def measured_edges(name, result):
    """Require boundary evidence before measuring depths and side steps."""
    payload = result
    if isinstance(payload, list) and len(payload) == 1:
        payload = payload[0]
    edges = payload.get('edges') if isinstance(payload, dict) else None
    if not isinstance(edges, list) or not edges:
        raise ValueError(f'No measured edges for existing HG body {name}; '
                         'cannot measure depths or side steps')
    return edges


def steel_instances(bodies):
    """Order measured steel bodies along X, including patterned name suffixes.

    Names identify the steel family only. Instance order comes from measured
    bounds; no requested spacing or nominal envelope supplies a missing body.
    """
    steel = [b for name, b in bodies.items()
             if re.search(r'_Block[0-9]+(?:[^0-9].*)?$', name)]
    return sorted(steel, key=lambda b: (b['bbox']['min'][0], b['name']))


def check(part, design, out):
    result = run_measure(design, [{'command': 'inspect.measure', 'params': {}}], out, 'hg-envelope')
    bodies = {b['name']: b for b in result[0]['bodies']}
    rows = Rows()
    steel = steel_instances(bodies)
    steel_names = {b['name'] for b in steel}
    selected = [(n,b) for n,b in bodies.items() if n.endswith('_Rail') or '(appearance, approximate)' in n or n in steel_names]
    face_results = run_measure(design, [{'command':'model.faces','params':{'body':n}} for n,b in selected], out, 'hg-mounting') if selected else []
    if len(face_results) != len(selected):
        raise ValueError('Incomplete HG face measurement responses')
    faces = {n: measured_faces(n, v) for (n,b),v in zip(selected,face_results)}
    edge_results = run_measure(design, [{'command':'model.edges','params':{'body':n}} for n,b in selected], out, 'hg-depths') if selected else []
    if len(edge_results) != len(selected):
        raise ValueError('Incomplete HG edge measurement responses')
    edges = {n: measured_edges(n, v) for (n,b),v in zip(selected,edge_results)}
    rail = next((b for n, b in bodies.items() if n.endswith('_Rail')), None)
    if part.kind != 'block':
        rail_datums(rows, part, rail['bbox'] if rail else None)
        for axis, key, expected in [(0, 'length', part.rail_length), (1, 'WR', part.rail['WR']), (2, 'HR', part.rail['HR'])]:
            box = rail['bbox'] if rail else None
            actual = box['max'][axis]-box['min'][axis] if box else None
            rows.num('rail '+key, expected, actual, .005, 'S7 p.37-43')
        mounting(rows, faces.get(rail['name'],[]) if rail else [], part)
        hole_depths(rows, edges.get(rail['name'],[]) if rail else [], faces.get(rail['name'],[]) if rail else [], part)
    if part.kind != 'rail':
        rows.eq('steel block instance count', part.n_blocks, len(steel), 'S7 p.22-23; ordered block count')
        for i in range(part.n_blocks):
            first_row = len(rows.rows)
            block = steel[i] if i < len(steel) else None
            box = block['bbox'] if block else None
            for key, expected, actual in [
                ('L1', part.block['L1'], box['max'][0]-box['min'][0] if box else None),
                ('W', part.block['W'], box['max'][1]-box['min'][1] if box else None),
                ('H', part.block['H'], box['max'][2] if box else None),
                ('H1', part.block['H1'], box['min'][2] if box else None)]:
                rows.num('block '+str(i+1)+' '+key, expected, actual, .005, 'S7 p.38-42')
            # End envelopes are separate appearance bodies. Measure their union
            # with the steel body, rather than substituting the requested L.
            ends = [body['bbox'] for side in (-1, 1)
                    for name, body in end_envelopes(box, bodies, side)]
            overall = ([box] if box else []) + ends
            length = (max(b['max'][0] for b in overall)-min(b['min'][0] for b in overall)
                      if box and len(ends) == 2 else None)
            rows.num('block '+str(i+1)+' L', part.block['L'], length, .005,
                     'S7 p.38-42', 'Overall end envelopes; end shape is appearance, approximate')
            channel(rows, edges.get(block['name'], []) if block else [], part, box)
            side_steps(rows, edges.get(block['name'], []) if block else [], part, box)
            auxiliary(rows, part, box, bodies, faces)
            mounting(rows, faces.get(block['name'],[]) if block else [], part, part.block, box,
                     rail['bbox'] if rail else None)
            hole_depths(rows, edges.get(block['name'],[]) if block else [], faces.get(block['name'],[]) if block else [], part, part.block)
            identify_block_rows(rows, first_row, i + 1)
    catalogue_gaps(rows, part)
    omission(rows, 'catalog outline', 0, 'S7 p.38-43', 'Block chamfers and end-cap detail remain simplified; full drawing agreement is not established.')
    return rows


def catalogue_gaps(rows, part):
    """Keep each unmeasured printed datum visible, including its expected value.

    These are GAP rows, never substitutions of design parameters for measurements.
    """
    if part.kind != 'rail':
        key = part.series + part.size + part.load + part.mount
        detail = next(r for r in read_csv(DATA/'block-details.csv') if r['key'] == key)
        source = detail['source'] + ' ' + detail['page']
        omission(rows, 'block mass kg', float(detail['mass_kg']), source,
                 'Printed mass includes balls, seals and end caps; with the raceways not modeled, a complete-component mass comparison is not possible.')
    if part.kind != 'block':
        key = 'HGR' + part.size + part.rail_mount
        detail = next(r for r in read_csv(DATA/'rail-masses.csv') if r['key'] == key)
        source = detail['source'] + ' ' + detail['page']
        omission(rows, 'rail mass kg/m', float(detail['mass_kg_m']), source,
                 'Rail profile is drawn-only, appearance approximate. Mass is a GAP: no material density is assumed.')


def end_envelopes(box, bodies, side):
    """Locate an end by its shared steel face, independent of pattern suffixes.

    Use measured steel bounds rather than the expected catalog length. A
    displaced or duplicated end must remain missing or ambiguous evidence.
    """
    if box is None:
        return []
    steel_face = box['min' if side < 0 else 'max'][0]
    touching = 'max' if side < 0 else 'min'
    return [(name, body) for name, body in bodies.items()
            if f'_End{side} (appearance, approximate)' in name
            and abs(body['bbox'][touching][0]-steel_face) < .005]


def auxiliary(rows, part, box, bodies, faces):
    """Measure printed accessory datums from cylinder axes and body bounds."""
    detail = next(r for r in read_csv(DATA/'block-details.csv')
                  if r['key'] == part.series+part.size+part.load+part.mount)
    source = detail['source']+' '+detail['page']
    center = (box['min'][0]+box['max'][0])/2 if box else None
    for side in (-1, 1):
        ends = end_envelopes(box, bodies, side)
        rows.eq(f'block end envelope count {side}', 1, len(ends), source)
        cylinders = [h for name, body in ends for h in hole_cylinders(faces.get(name, []))]
        for axis, label, reference in ((2, 'K1', part.block['C']/2),
                                       (1, 'K2', part.block['L1']/2)):
            group = [h for h in cylinders if abs(h['axis'][axis]) > .999]
            rows.eq(f'block {label} axis count {side}', 1, len(group), source)
            origin = group[0]['origin'] if len(group)==1 else None
            actual = side*(origin[0]-center)-reference if origin and center is not None else None
            rows.num(f'block {label} {side}', float(detail[label]), actual, .005, source)
            if axis == 1:
                rows.num(f'block H3 {side}', float(detail['H3']),
                         box['max'][2]-origin[2] if origin and box else None, .005, source)
    grease = [b['bbox'] for n,b in bodies.items()
              if '_Grease (appearance, approximate)' in n and center is not None
              and abs(b['bbox']['max'][0]-(center-part.block['L']/2)) < .005]
    bounds = grease[0] if len(grease)==1 else None
    rows.eq('block grease envelope count', 1, len(grease), source)
    rows.num('block G', float(detail['G']),
             bounds['max'][0]-bounds['min'][0] if bounds else None, .005, source)
    rows.num('block H2', float(detail['H2']),
             box['max'][2]-(bounds['max'][2]+bounds['min'][2])/2 if bounds and box else None,
             .005, source)


def identify_block_rows(rows, first, number):
    """Keep repeated component measurements distinguishable in CI spec reports.

    Envelope rows already carry their instance number. All interface and
    accessory rows must carry it too, including missing-feature failures.
    Preserve the result, expected value, actual value, tolerance and citation.
    """
    prefix = f'block {number} '
    for index in range(first, len(rows.rows)):
        status, name, *evidence = rows.rows[index]
        if not name.startswith(prefix):
            name = prefix + name.removeprefix('block ')
        rows.rows[index] = (status, name, *evidence)
