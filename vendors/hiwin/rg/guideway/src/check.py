"""Independent catalog checks; unresolved requirements remain explicit GAPs."""
from runtime.check import GAP, Rows, run_measure, hole_cylinders
from runtime.table import read_csv, num
from .catalogue import DATA
import math


def rim_depth(edges, cylinder, top):
    """Shortest material span from measured top and projected circular rims.

    A sloped underside can split a rim into arcs with varying Z. Match their
    XY circles to the measured cylinder and use the highest lower sample.
    Full circles have coincident endpoints and an opposite midpoint.
    """
    from runtime.proof.section import Edge
    x, y, _ = cylinder['origin']
    radius = cylinder['radius']
    upper, lower = False, []
    for edge in edges:
        points = [edge.get(k) for k in ('start', 'mid', 'end')]
        if any(not isinstance(p, (list, tuple)) or len(p) != 3
               or not all(type(v) in (int, float) and math.isfinite(v) for v in p)
               for p in points):
            continue
        a, m, b = points
        if math.dist(a[:2], b[:2]) < 1e-7:
            center = [(a[i]+m[i])/2 for i in (0, 1)]
            r = math.dist(a[:2], m[:2])/2
        else:
            try:
                arc = Edge(a[:2], b[:2], m[:2])
                center, r = arc.c, arc.r
            except (ZeroDivisionError, ValueError):
                continue
        if (r <= 0 or math.dist(center, (x, y)) > 1e-7
                or abs(r-radius) > 1e-7):
            continue
        heights = [p[2] for p in points]
        if all(abs(z-top) < 1e-7 for z in heights):
            upper = True
        elif max(heights) < top-1e-7:
            lower.append(max(heights))
    return top-max(lower) if upper and lower else None


def mounting_rim_depths(part, measurement, faces, edges):
    """Pair measured cylinders with the same stations used by dimension rows."""
    bodies = {b['name']: b for b in measurement.get('bodies', [])}
    depths = []
    b = part.block
    for i in range(part.n_blocks):
        name = f'Block {i+1}'
        box = bodies.get(name, {}).get('bbox')
        center = (box['min'][0]+box['max'][0])/2 if box else 0
        positions = [(center+s*b['C']/2, y*b['B']/2)
                     for s in (-1, 1) for y in (-1, 1)]
        positions += [(center+s*(b['C1'] or b['C'])/2, 0) for s in (-1, 1)]
        remaining = [h for h in hole_cylinders(faces.get(name, []))
                     if abs(h['axis'][2]) > .999]
        for x, y in positions:
            hole = min(remaining, key=lambda h: (h['origin'][0]-x)**2
                       +(h['origin'][1]-y)**2) if remaining else None
            if hole:
                remaining.remove(hole)
            depths.append(rim_depth(edges.get(name, []), hole, box['max'][2])
                          if hole and box else None)
    return depths


def side_depths(box, faces, side):
    """Distinct downward ledges ordered from the outside inward, not by depth."""
    if not box:
        return []
    lo, hi = box['min'], box['max']
    middle = (lo[1]+hi[1])/2
    width = hi[1]-lo[1]
    ledges = {}
    for face in faces:
        normal = face.get('plane_normal')
        point = face.get('centroid') or face.get('point')
        if (normal and point and normal[2] < -.999
                and side*(point[1]-middle) > .3*width
                and lo[2]+.005 < point[2] < hi[2]-.005):
            depth = hi[2]-point[2]
            key = next((z for z in ledges if abs(z-depth) < .005), depth)
            ledges[key] = max(ledges.get(key, 0), side*(point[1]-middle))
    return sorted(ledges, key=lambda z: ledges[z], reverse=True)


def flange_underside(box, faces, side, rail_width, step_depth):
    """Find a unique flat underside between printed rail and block datums.

    The centroid need not lie in an arbitrary outer fraction of W. Exclude
    the body bottom and the T ledge; never select by the expected T1 height.
    Missing or ambiguous evidence must remain a failing dimension.
    """
    if not box:
        return None
    middle = (box['min'][1]+box['max'][1])/2
    levels = []
    for face in faces:
        n = face.get('plane_normal')
        q = face.get('centroid') or face.get('point')
        if not n or not q or n[2] >= -.999:
            continue
        y = side*(q[1]-middle)
        depth = box['max'][2]-q[2]
        if (rail_width/2 < y < (box['max'][1]-box['min'][1])/2
                and box['min'][2]+.005 < q[2]
                and depth > step_depth+.005):
            if not any(abs(depth-other) < .005 for other in levels):
                levels.append(depth)
    return levels[0] if len(levels) == 1 else None


def flange_depth(box, faces, side):
    """Extrapolate the outward, downward 45 degree plane to full width."""
    if not box:
        return None
    edge = box['min' if side < 0 else 'max'][1]
    depths = []
    for face in faces:
        n, q = face.get('plane_normal'), face.get('centroid')
        if n and q and n[1]*side > .7 and n[2] < -.7:
            z = q[2]-n[1]*(edge-q[1])/n[2]
            depths.append(box['max'][2]-z)
    return sum(depths)/len(depths) if depths else None


def channel_overhangs(measurement, faces=(), rail_width=None):
    """Measure the outer block sides against the rail datum, never the cavity.

    Assemblies use the measured rail sides. A standalone block has no rail:
    its centered datum is the printed WR, explicitly stated in the row note.
    """
    bodies = {b['name']: b for b in measurement.get('bodies', [])}
    box = bodies.get('Block 1', {}).get('bbox')
    rail = bodies.get('Rail', {}).get('bbox')
    if not box or (not rail and rail_width is None):
        return (None, None)
    low, high = (rail['min'][1], rail['max'][1]) if rail else (-rail_width/2, rail_width/2)
    return (low-box['min'][1], box['max'][1]-high)


def evaluate(part, measurement, faces, counterbore_depth=None, mounting_depths=(), channel_margins=()):
    """Only body bounds and measured cylinder axes supply actual dimensions."""
    measured = measurement['bodies']
    bodies = {b['name']: b for b in measured}
    rows = Rows()
    block_source = ('S17 p.166 table (1) RGH-CA/HA' if part.series == 'RGH'
                    else 'S17 p.168 table (3) RGW-CC/HC')
    rail_source = ('S17 p.166 table (1)' if part.kind == 'rail' else block_source)+'; rail dimensions'
    expected_names = ({'Rail'} if part.kind != 'block' else set())
    for i in range(part.n_blocks):
        expected_names.update(f'Block {i+1}'+suffix for suffix in (
            '', ' front end envelope (appearance, approximate)',
            ' rear end envelope (appearance, approximate)',
            ' grease fitting (appearance, approximate)'))
    source = 'S17 p.152-153 ordering configuration; p.166/168 body envelopes'
    # Check the raw list before indexing it: duplicate names would otherwise
    # overwrite evidence and let an additional solid escape the dimension rows.
    rows.eq('unique measured body names', len(measured), len(bodies), source)
    rows.true('expected body inventory', set(bodies) == expected_names, source,
              'Includes separately named approximate end components and fittings.')
    for name in sorted(expected_names):
        rows.true(name+' closed solid', bodies.get(name, {}).get('closed') is True,
                  source, 'Missing closure evidence is not a closed solid.')
    if part.kind != 'block':
        box = bodies.get('Rail', {}).get('bbox', {})
        for axis, label, expected in [(0, 'rail length', part.rail_length), (1, 'WR', part.rail['WR']), (2, 'HR', part.rail['HR'])]:
            actual = box['max'][axis]-box['min'][axis] if box else None
            rows.num(label, expected, actual, .005, 'S17 p.165 Table 2-9-29 rail length' if label == 'rail length' else rail_source)
    for i in range(part.n_blocks):
        box = bodies.get(f'Block {i+1}', {}).get('bbox', {})
        for axis, label in [(0, 'L1'), (1, 'W')]:
            rows.num(f'Block {i+1} {label}', part.block[label], box['max'][axis]-box['min'][axis] if box else None, .005, block_source)
        for label, bound in [('H', 'max'), ('H1', 'min')]:
            rows.num(f'Block {i+1} {label}', part.block[label], box[bound][2] if box else None, .005, block_source)
    for i in range(part.n_blocks):
        name = f'Block {i+1}'
        boxes = [bodies.get(name+suffix, {}).get('bbox') for suffix in (
            '', ' front end envelope (appearance, approximate)',
            ' rear end envelope (appearance, approximate)')]
        actual = max(b['max'][0] for b in boxes)-min(b['min'][0] for b in boxes) if all(boxes) else None
        rows.num(name+' L overall end envelope', part.block['L'], actual, .005, 'S17 p.161 Table 2-9-22 dust length' if part.dust else block_source)
        box = boxes[0]
        rail_box = bodies.get('Rail', {}).get('bbox', {})
        if part.kind == 'block':
            for index, side in enumerate(('left', 'right')):
                actual = channel_margins[index] if index < len(channel_margins) else None
                rows.num(name+' N '+side+' rail-side overhang', part.block['N'],
                         actual, .005, block_source+'; standalone block outer side measured against centered printed WR datum (no rail body)')
        else:
            # N is each overhang, not half the difference of nominal widths.
            # Separate sides also detect a displaced block or rail.
            for side, actual in (
                    ('left', rail_box['min'][1]-box['min'][1] if box and rail_box else None),
                    ('right', box['max'][1]-rail_box['max'][1] if box and rail_box else None)):
                rows.num(name+' N '+side+' rail-side overhang', part.block['N'],
                         actual, .005, block_source)
    def omission(label, expected, body, source, reason):
        # Like HNT: volume is evidence of a built body, not a dimension proxy.
        volume = bodies.get(body, {}).get('volume_mm3')
        # An unmodeled dimension remains a declaration even when no body was
        # measured. Required bounds and holes above/below still fail separately.
        rows.rows.append((GAP, label+' (body volume mm3 shown)', f'{expected:.4g}',
                          '-' if volume is None else f'{volume:.4f}', '', source,
                          'DECLARED GAP: '+reason+
                          ' Shown value is body volume, not this dimension.'))

    # No catalog field silently disappears from the proof requirements.
    names = ([] if part.kind == 'block' else ['rails']) + ([part.series.lower()] if part.block else [])
    for name in names:
        for row in read_csv(DATA/(name+'.csv')):
            if row['size'] != part.size: continue
            for key, value in row.items():
                if key in ('size', 'source', 'page', 'status'): continue
                try: expected = float(value)
                except (ValueError, TypeError): continue
                if name == 'rails' and key in ('WR', 'HR', 'D', 'd', 'h', 'P', 'Es') and part.kind != 'block': continue
                if name != 'rails' and key in ('W', 'H', 'H1', 'N'): continue
                if name != 'rails':
                    active = ('ca' if part.series == 'RGH' else 'cc') if part.load == 'C' else ('ha' if part.series == 'RGH' else 'hc')
                    if '_' in key and not key.endswith('_'+active): continue
                    if key == 'l' and part.series == 'RGH': continue
                    if key in ('B', 'B1', 'C1', 'T', 'T1') or key == 'C' or key == 'C_'+active or key == 'L1_'+active or key == 'L_'+active: continue
                if expected is not None:
                    omission(name+' '+key, expected, 'Rail' if name == 'rails' and part.kind != 'block' else 'Block 1', row['source']+' '+row['page'], 'Feature not modeled independently; envelope checks do not prove this field.')
    # The mounting-bolt column is text, so the numeric inventory above cannot
    # discover its two printed dimensions. Hardware is not inserted: declare
    # both requirements without treating the rail's bore as bolt evidence.
    if part.kind != 'block':
        rail_row = next(r for r in read_csv(DATA/'rails.csv') if r['size'] == part.size)
        diameter, length = rail_row['bolt'].removeprefix('M').split('x')
        for label, expected in (('nominal diameter', diameter), ('length', length)):
            rows.rows.append((GAP, 'rail mounting bolt '+label, expected, '-', '',
                              rail_source+'; mounting bolt for rail column',
                              'DECLARED GAP: mounting bolts are not modeled; '
                              'rail holes do not establish hardware dimensions.'))
    source = rail_source
    if part.kind != 'block':
        holes = [h for h in hole_cylinders(faces.get('Rail', [])) if abs(h['axis'][2]) > .999]
        rows.eq('rail cylindrical walls', 2*part.holes, len(holes), source)
        for key, diameter in [('d', part.rail['d']), ('D', part.rail['D'])]:
            ordered = sorted(holes, key=lambda h: (round(h['origin'][0], 3), h['radius']))
            candidates = ordered[(0 if key == 'd' else 1)::2] if len(ordered) == 2*part.holes else []
            rows.eq('rail '+key+' count', part.holes, len(candidates), source)
            for i in range(part.holes):
                hole = candidates[i] if i < len(candidates) else None
                rows.num(f'rail {key} {i+1} diameter', diameter, 2*hole['radius'] if hole else None, .005, source)
                rows.num(f'rail {key} {i+1} center X', part.end_distance+i*part.rail['P'], hole['origin'][0] if hole else None, .005, 'S17 p.165 Table 2-9-29 hole pitch and end distance')
                rows.num(f'rail {key} {i+1} center Y', 0, hole['origin'][1] if hole else None, .005, source)
        # Measure P and both end distances directly, rather than claiming that
        # checking centers against parameters also proves the length rule.
        # The smaller measured walls are the through bores. Rank by radius
        # before longitudinal ordering, so a displaced bore cannot swap roles
        # with its counterbore. No expected diameter selects this evidence.
        ranked = sorted(holes, key=lambda h: h['radius'])
        through = sorted(ranked[:part.holes], key=lambda h: h['origin'][0])
        if len(holes) not in (part.holes, 2*part.holes):
            through = []
        complete = len(through) == part.holes and part.holes >= 2
        box = bodies.get('Rail', {}).get('bbox', {})
        for i in range(part.holes-1):
            actual = through[i+1]['origin'][0]-through[i]['origin'][0] if complete else None
            rows.num(f'rail P interval {i+1}', part.rail['P'], actual, .005,
                     'S17 p.165 Table 2-9-29')
        for label, expected, actual in [
                ('E first', part.end_distance,
                 through[0]['origin'][0]-box['min'][0] if complete and box else None),
                ('E last', part.end_distance,
                 box['max'][0]-through[-1]['origin'][0] if complete and box else None)]:
            rows.num('rail '+label, expected, actual, .005,
                     'S17 p.165 Table 2-9-29; L = (n-1)P + 2E')
        rows.num('rail h counterbore depth', part.rail['h'], counterbore_depth, .005, source)
    source = block_source
    for i in range(part.n_blocks):
        name = f'Block {i+1}'
        holes = [h for h in hole_cylinders(faces.get(name, [])) if abs(h['axis'][2]) > .999]
        rows.eq(name+' mounting hole count', 6, len(holes), source)
        box = bodies.get(name, {}).get('bbox', {})
        center = (box['min'][0]+box['max'][0])/2 if box else 0
        b = part.block
        expected = [(center+sign*b['C']/2, y*b['B']/2) for sign in (-1, 1) for y in (-1, 1)]
        expected += [(center+sign*(b['C1'] or b['C'])/2, 0) for sign in (-1, 1)]
        # Pair positions independently of the expected pattern: do not echo parameters.
        outer = [h for h in holes if abs(h['origin'][1]) > .005]
        inner = [h for h in holes if abs(h['origin'][1]) <= .005]
        def span(group, axis, count):
            return max(h['origin'][axis] for h in group)-min(h['origin'][axis] for h in group) if len(group) == count else None
        width = box['max'][1]-box['min'][1] if box else None
        pitch_b = span(outer, 1, 4)
        for label, spec, actual in [
                ('B', b['B'], pitch_b),
                ('B1', b['B1'], (width-pitch_b)/2 if width is not None and pitch_b is not None else None),
                ('C', b['C'], span(outer, 0, 4)),
                ('C1' if b['C1'] else 'C center row', b['C1'] or b['C'], span(inner, 0, 2))]:
            rows.num(name+' '+label, spec, actual, .005, source)
        # B1 labels both edge margins. An averaged margin cannot detect a
        # translated hole pattern with the correct B pitch.
        complete_outer = len(outer) == 4 and bool(box)
        for side, actual in (
                ('left', min(h['origin'][1] for h in outer)-box['min'][1]
                 if complete_outer else None),
                ('right', box['max'][1]-max(h['origin'][1] for h in outer)
                 if complete_outer else None)):
            rows.num(name+' B1 '+side+' edge margin', b['B1'], actual,
                     .005, source)
        for j in range(6):
            index = i*6+j
            actual = mounting_depths[index] if index < len(mounting_depths) else None
            label = f'{name} hole {j+1} nominal bore depth'
            citation = block_source+('; l (nominal bore depth)' if part.series == 'RGH'
                                     else '; T1 (nominal bore depth)')
            if part.series == 'RGW' and j >= 4:
                rows.num(f'{name} hole {j+1} opens into the rail channel',
                         b['H']-part.rail['HR']-.3, actual, .005,
                         'S17 p.168 printed H and HR; drawn clearance 0.3 mm, not printed; diagnostic opening depth',
                         'Missing matched bore rims or cylinder.' if actual is None else '')
            else:
                if part.series == 'RGW':
                    # T1 is the required nominal thread engagement, not the
                    # entire opening through a sloped flange.
                    # Round away kernel float noise (10 measures 9.999999999999996);
                    # 1e-9 mm is far below any printed tolerance.
                    rows.at_least(label, b['M_depth'],
                                  None if actual is None else round(actual, 9), citation,
                                  'Missing matched bore rims or cylinder.' if actual is None else
                                  'Full printed T1 must fit in the bore material.')
                else:
                    rows.num(label, b['M_depth'], actual, .005, citation)
        if part.series == 'RGW':
            omission(name+' center hole thread depth', 0, name,
                     'S17 p.168 end view', 'The catalog prints no center hole thread depth.')
            omission(name+' center hole wider lower bore', 0, name,
                     'S17 p.168 end view', 'Wider lower bore diameter is not printed; omitted.')
        remaining = list(holes)
        for j, (x, y) in enumerate(expected):
            hole = min(remaining, key=lambda h: (h['origin'][0]-x)**2+(h['origin'][1]-y)**2) if remaining else None
            if hole: remaining.remove(hole)
            for label, value, actual in [('M nominal diameter', float(b['M'][1:]), 2*hole['radius'] if hole else None), ('center X', x, hole['origin'][0] if hole else None), ('center Y', y, hole['origin'][1] if hole else None)]:
                rows.num(f'{name} hole {j+1} {label}', value, actual, .005, source)
    supplement = read_csv(DATA/'supplement.csv')
    if part.kind != 'block':
        # Rail mass is shared across both block series and load classes.
        rail_row = next(r for r in supplement if r['size'] == part.size)
        omission('RGR rail_kg_m', num(rail_row['rail_kg_m']), 'Rail',
                 rail_row['source']+' '+rail_row['page'],
                 'Mass not represented: roller tracks and internal reliefs are omitted. '
                 'No cited density or mass match is claimed.')
    if part.block:
        block_row = next(r for r in supplement if r['size'] == part.size
                         and r['series'] == part.series and r['load'] == part.load)
        for i in range(part.n_blocks):
            body = f'Block {i+1}'
            for side, sign in (('left', -1), ('right', 1)):
                depths = side_depths(bodies.get(body, {}).get('bbox'), faces.get(body, []), sign)
                rows.num(body+' T '+side+' side step', num(block_row['T']),
                         (depths[0] if depths else None), .005, block_row['source']+' '+block_row['page'])
                if part.series == 'RGW':
                    rows.num(body+' T1 '+side+' flange underside', part.block['M_depth'],
                             flange_underside(bodies.get(body, {}).get('bbox'),
                                              faces.get(body, []), sign, part.rail['WR'],
                                              num(block_row['T'])),
                             .005, block_source)
            for key in ('block_kg',):
                omission(body+' '+key, num(block_row[key]), body,
                         block_row['source']+' '+block_row['page'],
                         'Mass not represented: roller tracks and internal reliefs are omitted; '
                         'block end components are approximate envelopes with no material split. '
                         'No cited density or mass match is claimed.')
    if part.block:
        detail = next(r for r in supplement if r['size'] == part.size
                      and r['series'] == part.series and r['load'] == part.load)
        source = detail['source']+' '+detail['page']
        for i in range(part.n_blocks):
            name = f'Block {i+1}'
            box = bodies.get(name, {}).get('bbox')
            center = (box['min'][0]+box['max'][0])/2 if box else None
            mounting = [h for h in hole_cylinders(faces.get(name, []))
                        if abs(h['axis'][2]) > .999 and abs(h['origin'][1]) > .005]
            for side, end in ((-1, 'front'), (1, 'rear')):
                cylinders = hole_cylinders(faces.get(name+f' {end} end envelope (appearance, approximate)', []))
                # K1 starts at the outer mounting-hole row; K2 starts at
                # the steel body's end face. Use measured datums, not the
                # nominal C/L1 values already checked elsewhere.
                mounting_x = [h['origin'][0] for h in mounting]
                hole_datum = (min(mounting_x) if side < 0 else max(mounting_x)) if len(mounting_x) == 4 else None
                body_datum = box['min' if side < 0 else 'max'][0] if box else None
                for axis, label, datum in ((2, 'K1', hole_datum),
                                           (1, 'K2', body_datum)):
                    group = [h for h in cylinders if abs(h['axis'][axis]) > .999]
                    rows.eq(f'{name} {label} {end} axis count', 1, len(group), source)
                    origin = group[0]['origin'] if len(group) == 1 else None
                    actual = side*(origin[0]-datum) if origin and datum is not None else None
                    rows.num(f'{name} {label} {end}', num(detail[label]), actual, .005, source)
                    if axis == 1:
                        rows.num(f'{name} H3 {end}', num(detail['H3']),
                                 box['max'][2]-origin[2] if origin and box else None, .005, source)
            grease = bodies.get(name+' grease fitting (appearance, approximate)', {}).get('bbox')
            rows.num(name+' G', num(detail['G']),
                     grease['max'][0]-grease['min'][0] if grease else None, .005, source)
            # G is dimensioned from the front end face, not just the fitting's
            # own bounds. Measure the end envelope datum too: a displaced
            # end face must fail even when the fitting has not moved.
            front = bodies.get(name+' front end envelope (appearance, approximate)', {}).get('bbox')
            rows.num(name+' G front projection', num(detail['G']),
                     front['min'][0]-grease['min'][0]
                     if front and grease else None, .005, source)
            rows.num(name+' H2', num(detail['H2']),
                     box['max'][2]-(grease['max'][2]+grease['min'][2])/2 if box and grease else None,
                     .005, source)
    return rows


def patterned_names(measurement, count):
    """Identify pattern instances by seed family and measured longitudinal order.

    Pattern-generated body names are opaque. The checker uses the names returned
    by SolidCraft, never an assumed instance suffix or recipe coordinates.
    Geometry checks still measure every instance independently.
    """
    suffixes = ('', ' front end envelope (appearance, approximate)',
                ' rear end envelope (appearance, approximate)',
                ' grease fitting (appearance, approximate)')
    groups = {suffix: [] for suffix in suffixes}
    for body in measurement['bodies']:
        name = body['name']
        if name == 'Rail':
            continue
        family = next((s for s in suffixes[1:] if s.strip() in name), '')
        groups[family].append(body)
    aliases = {'Rail': 'Rail'}
    for suffix, bodies in groups.items():
        if len(bodies) != count:
            raise ValueError(f'Expected {count} patterned bodies for Block{suffix}; got {len(bodies)}')
        bodies.sort(key=lambda b: (b['bbox']['min'][0]+b['bbox']['max'][0])/2)
        for i, body in enumerate(bodies):
            aliases[f'Block {i+1}'+suffix] = body['name']
    if len(set(aliases.values())) != len(aliases):
        raise ValueError('Patterned body names are not unique')
    return aliases


def check(part, design, out):
    names = (['Rail'] if part.kind != 'block' else []) + [f'Block {i+1}'+suffix for i in range(part.n_blocks) for suffix in ('', ' front end envelope (appearance, approximate)', ' rear end envelope (appearance, approximate)', ' grease fitting (appearance, approximate)')]
    aliases = {}
    if part.n_blocks == 100:
        discovery = run_measure(design, [{'command': 'inspect.measure', 'params': {}}],
                                out, 'rg-instances')
        aliases = patterned_names(discovery[0], part.n_blocks)
    commands = [{'command': 'inspect.measure', 'params': {}}]
    commands += [{'command': 'model.faces', 'params': {'body': name}} for name in names]
    if part.kind != 'block':
        r = part.rail
        floor = [part.end_distance+(r['d']+r['D'])/4, 0, r['HR']-r['h']]
        top = [part.end_distance+r['D']/2+1, 0, r['HR']]
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': 'Rail', 'point': q} for q in (floor, top)]}})
    # RGH blind floors are flat faces; RGW rims come from edge listings.
    for i in range(part.n_blocks):
        if part.series == 'RGW':
            commands.append({'command': 'model.edges', 'params': {'body': f'Block {i+1}'}})
            continue
        b = part.block
        center = 0 if part.kind == 'block' else (part.rail_length/2 + (i-(part.n_blocks-1)/2)*(b['L']+10))
        positions = [(center+x*b['C']/2, y*b['B']/2) for x in (-1, 1) for y in (-1, 1)]
        positions += [(center+x*(b['C1'] or b['C'])/2, 0) for x in (-1, 1)]
        for j, (x, y) in enumerate(positions):
            depth = b['M_depth']
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                {'type': 'face', 'body': f'Block {i+1}', 'point': point} for point in (
                    [x, y, b['H']-depth],
                    [x, y+float(b['M'][1:])/2+1, b['H']])]}})
    for command in commands:
        params = command['params']
        if 'body' in params:
            params['body'] = aliases.get(params['body'], params['body'])
        for item in params.get('items', []):
            item['body'] = aliases.get(item['body'], item['body'])
    result = run_measure(design, commands, out, 'rg')
    reverse = {actual: canonical for canonical, actual in aliases.items()}
    result[0]['bodies'] = [dict(body, name=reverse.get(body['name'], body['name']))
                           for body in result[0]['bodies']]
    faces = {}
    for name, reply in zip(names, result[1:]):
        faces[name] = reply['faces'] if isinstance(reply, dict) else reply[0]['faces']
    offset = 1+len(names)
    rail_depth = result[offset].get('distance_mm') if part.kind != 'block' else None
    offset += int(part.kind != 'block')
    depths = ([reply.get('distance_mm') for reply in result[offset:offset+6*part.n_blocks]])
    if part.series == 'RGW':
        edges = {f'Block {i+1}': reply.get('edges', [])
                 for i, reply in enumerate(result[offset:offset+part.n_blocks])}
        depths = mounting_rim_depths(part, result[0], faces, edges)
    return evaluate(part, result[0], faces, rail_depth,
                    depths,
                    channel_overhangs(result[0], rail_width=part.rail['WR']) if part.kind == 'block' else ())
