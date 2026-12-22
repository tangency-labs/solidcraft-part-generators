"""Independent checks of catalog envelopes; unresolved features remain GAPs."""
from runtime.check import GAP, Rows, run_measure, hole_cylinders, uniq
from .catalogue import _EGH, _EGW, block_step
from runtime.table import num


# Read catalog data independently of the design configuration tables.
from pathlib import Path
from runtime.table import read_csv
_MASSES = read_csv(Path(__file__).parent.parent / 'data/masses.csv')
_STEP = next(r for r in read_csv(Path(__file__).parent.parent / 'data/outline_details.csv') if r['key'] == 'h_step')
STEP_RATIO = num(_STEP['run'])/num(_STEP['width'])      # depth of the EGH side step per block width, p.57
RAIL_MASS = {r['size']: num(r['rail_kg_m']) for r in _MASSES}
BLOCK_MASS = {series: {r['size']: (num(r['short_kg']), num(r['long_kg']))
                      for r in _MASSES if r['series'] == series}
              for series in ('EGH', 'EGW')}


def side_steps(faces, lo, hi):
    """(depths of the left step faces, number of right step faces) of an EGH steel body.

    Left and right are as seen from the grease nipple end. The nipple is at -X, so the viewer's left is +Y. A step face
    runs down and in from a side face at 45 degrees, in the upper half; the bottom chamfers lie in the lower half.
    """
    if lo[1] is None or not faces:
        return None, None
    middle, half = (lo[1]+hi[1])/2, (hi[1]-lo[1])/2
    left, right = [], 0
    for face in faces:
        normal, point = face.get('plane_normal'), face.get('centroid')
        if not normal or not point or abs(normal[0]) > 1e-6 or normal[2] >= -.1 or abs(normal[1]) < .1:
            continue
        side = point[1]-middle
        if point[2] <= (lo[2]+hi[2])/2 or abs(side) < .8*half or normal[1]*side <= 0:
            continue
        if side > 0:
            left.append(2*(half-side))
        else:
            right += 1
    return left, right


def minimum_distance(result, index):
    """Two selected faces: SolidCraft replies with ``distance_mm`` at the top level."""
    if index >= len(result):
        return None
    return result[index].get('distance_mm')


def rail_steps(holes):
    """Identify the two counterbore steps without consulting catalog diameters.

    A counterbore has two distinct coaxial walls. An incomplete or ambiguous
    stack supplies neither step: a lone through bore is not a counterbore.
    Split walls have already been consolidated by hole_cylinders.
    """
    stacks = []
    for hole in holes:
        for stack in stacks:
            if all(abs(hole['origin'][a]-stack[0]['origin'][a]) < .005
                   for a in (0, 1)):
                stack.append(hole)
                break
        else:
            stacks.append([hole])
    steps = {'D': [], 'd': []}
    for stack in stacks:
        if len(stack) == 2:
            small, large = sorted(stack, key=lambda h: h['radius'])
            steps['d'].append(small)
            steps['D'].append(large)
    return {key: sorted(value, key=lambda h: h['origin'][0])
            for key, value in steps.items()}


def flange_threads(faces, top):
    """Tapped flange holes of EGW-SA/CA, by position: diameter, depth below `top`, and whether a wider pocket opens below.

    The bore is the narrowest vertical cylinder on an axis. Its wall is a full
    cylinder from the top face down, so its centroid lies at half the depth.
    A split wall must agree on that depth; otherwise there is no measured depth.
    SolidCraft gives the centroid of a curved wall to about 0.004 mm only, so the depth
    is read from the flat face the bore ends at, when one lies within 0.02 mm.
    """
    levels = [top-f['centroid'][2] for f in faces if top is not None and f.get('centroid')
              and f.get('plane_normal') and abs(f['plane_normal'][2]) > .999999]
    walls = [f for f in faces if f.get('cylinder') and abs(f['cylinder']['axis'][2]) > .999]
    out = []
    for hole in hole_cylinders(walls):
        if any(h['origin'] == hole['origin'] or all(abs(h['origin'][a]-hole['origin'][a]) < .005 for a in (0, 1)) for h in out):
            continue
        stack = [f for f in walls if all(abs(f['cylinder']['origin'][a]-hole['origin'][a]) < .005 for a in (0, 1))]
        radius = min(f['cylinder']['radius'] for f in stack)
        depths = [2*(top-f['centroid'][2]) for f in stack
                  if top is not None and f.get('centroid') and abs(f['cylinder']['radius']-radius) < .005]
        depth = depths[0] if depths and max(depths)-min(depths) < .02 else None
        if depth is not None:
            depth = min((v for v in levels if abs(v-depth) < .02), key=lambda v: abs(v-depth), default=depth)
        out.append(dict(hole, radius=radius, pocket=any(f['cylinder']['radius'] > radius+.005 for f in stack), depth=depth))
    return sorted(out, key=lambda h: (h['origin'][0], h['origin'][1]))


def check(part, design, out):
    block_source = ('S15 p.57 table (1) EGH-SA/CA' if part.series == 'EGH' else
                    'S15 p.59 table (3) EGW-SB/CB' if part.mount == 'B' else
                    'S15 p.58 table (2) EGW-SA/CA')
    rail_source = 'S15 p.57 table (1) rail dimensions'
    commands = [{'command': 'inspect.measure', 'params': {}}]
    if part.kind != 'block':
        commands.append({'command': 'model.faces', 'params': {'body': 'Rail'}})
    if part.block:
        commands.extend({'command': 'model.faces', 'params': {'body': f'Block {i+1}'}}
                        for i in range(part.n_blocks))
    # Face-to-face measurements use printed values only to locate the faces.
    # The distance returned by the kernel is the measured value, not the probe.
    depth_index = len(commands)
    if part.kind != 'block':
        r = part.rail
        for j in range(part.holes):
            x = part.end_distance+j*r['P']
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                {'type': 'face', 'body': 'Rail', 'point': [x+r['D']/2+1, 0, r['HR']]},
                {'type': 'face', 'body': 'Rail', 'point': [x+(r['D']+r['d'])/4, 0, r['HR']-r['h']]}]}})
    mounting_depth_indices = []
    if part.block and part.series == 'EGH':
        for i in range(part.n_blocks):
            centre = 0 if part.kind == 'block' else (
                part.rail_length/2 + (i-(part.n_blocks-1)/2)*block_step(part.series[2], part.size, part.block['L'], part.n_blocks, part.rail_length))
            x = centre if part.load == 'S' else centre-part.block['C']/2
            xs = [centre] if part.load == 'S' else [x, centre+part.block['C']/2]
            indices = []
            for bore_x in xs:
                for y in (-part.block['B']/2, part.block['B']/2):
                    indices.append(len(commands))
                    commands.append({'command': 'inspect.measure', 'params': {'items': [
                        {'type': 'face', 'body': f'Block {i+1}',
                         'point': [bore_x, y+float(part.block['M'][1:])/2+.25, part.block['H']]},
                        {'type': 'face', 'body': f'Block {i+1}',
                         'point': [bore_x, y, part.block['H']-part.block['M_depth']]}]}})
            mounting_depth_indices.append(indices)
    flange_indices = {}
    if part.block and part.series == 'EGW':
        for i in range(part.n_blocks):
            center = 0 if part.kind == 'block' else (
                part.rail_length/2 + (i-(part.n_blocks-1)/2)*block_step(part.series[2], part.size, part.block['L'], part.n_blocks, part.rail_length))
            flange_indices[i] = len(commands)
            raw = _EGW[part.size]
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                {'type': 'face', 'body': f'Block {i+1}',
                 'point': [center, part.block['W']/2-part.block['W']*1.2771/93.2313-.1, part.block['H']]},
                {'type': 'face', 'body': f'Block {i+1}',
                 'point': [center, part.block['W']/2-part.block['W']*1.2771/93.2313-.1, part.block['H']-num(raw['T1'])]}]}})
    port_indices = {}
    if part.block:
        for i in range(part.n_blocks):
            for side in (-1, 1):
                port_indices[i, side] = len(commands)
                commands.append({'command': 'model.faces', 'params': {
                    'body': f'Block {i+1} End {side} (appearance, approximate)'}})
    result = run_measure(design, commands, out, 'eg-envelope')
    bodies = {b['name']: b for b in result[0]['bodies']}
    rows = Rows()
    if part.kind != 'block':
        bounds = bodies.get('Rail', {}).get('bbox', {})
        lo, hi = bounds.get('min', [None]*3), bounds.get('max', [None]*3)
        for axis, label, expected in [(0, 'Rail length', part.rail_length), (1, 'WR', part.rail['WR']), (2, 'HR', part.rail['HR'])]:
            actual = None if lo[axis] is None else hi[axis]-lo[axis]
            rows.num(label, expected, actual, .005,
                     'S15 p.56 Table 2-2-22 and Eq.2.2' if axis == 0 else rail_source)
    if part.block:
        for i in range(part.n_blocks):
            bounds = bodies.get(f'Block {i+1}', {}).get('bbox', {})
            lo, hi = bounds.get('min', [None]*3), bounds.get('max', [None]*3)
            # H and H1 are measured from the rail base in the assembly
            # drawing, not from the world's origin. A missing rail datum must
            # fail rather than silently substituting its nominal location.
            base = (0 if part.kind == 'block' else
                    bodies.get('Rail', {}).get('bbox', {}).get('min', [None]*3)[2])
            height = None if hi[2] is None or base is None else hi[2]-base
            clearance = None if lo[2] is None or base is None else lo[2]-base
            for label, expected, actual in [('H', part.block['H'], height), ('H1', part.block['H1'], clearance), ('W', part.block['W'], None if lo[1] is None else hi[1]-lo[1]), ('L1', part.block['L1'], None if lo[0] is None else hi[0]-lo[0])]:
                rows.num(f'Block {i+1} {label}', expected, actual, .005, block_source)
    # Keep unmodeled printed features visible as declared gaps. Measurements
    # of implemented geometry must still fail when the kernel returns no value.
    if part.kind != 'block':
        reply = result[1] if len(result) > 1 else {}
        if isinstance(reply, list):
            reply = reply[0] if reply else {}
        holes = [h for h in hole_cylinders(reply.get('faces', [])) if abs(h['axis'][2]) > .999]
        rail_bounds = bodies.get('Rail', {}).get('bbox', {})
        rail_lo = rail_bounds.get('min', [None]*3)
        rail_hi = rail_bounds.get('max', [None]*3)
        rail_center_y = ((rail_lo[1]+rail_hi[1])/2
                         if rail_lo[1] is not None and rail_hi[1] is not None else None)
        # Identify coaxial counterbore steps by relative size, then check
        # every measured diameter and axis against the catalog independently.
        steps = rail_steps(holes)
        for label in ('D', 'd'):
            expected = part.rail[label]
            group = steps[label]
            rows.eq('Rail '+label+' count', part.holes, len(group), rail_source)
            for i in range(part.holes):
                h = group[i] if len(group) == part.holes else None
                rows.num(f'Rail {label} {i+1} diameter', expected,
                         2*h['radius'] if h else None, .005, rail_source)
                rows.num(f'Rail {label} {i+1} center Y', 0,
                         h['origin'][1]-rail_center_y
                         if h and rail_center_y is not None else None, .005, rail_source)
                rows.num(f'Rail {label} {i+1} position E+iP',
                         part.end_distance+i*part.rail['P'],
                         h['origin'][0]-rail_lo[0]
                         if h and rail_lo[0] is not None else None, .005, 'S15 p.56 Eq.2.2')
        # Explicit printed pitch and both end distances, measured from the
        # small-bore axes and the rail's measured bounding faces.
        axes = [h['origin'][0] for h in steps['d']]
        for j in range(part.holes-1):
            rows.num(f'Rail P interval {j+1}', part.rail['P'],
                     axes[j+1]-axes[j] if len(axes) == part.holes else None,
                     .005, 'S15 p.56 Table 2-2-22')
        bounds = bodies.get('Rail', {}).get('bbox', {})
        for side in (0, 1):
            actual = None
            if len(axes) == part.holes and bounds:
                actual = (axes[0]-bounds['min'][0] if side == 0
                          else bounds['max'][0]-axes[-1])
            rows.num(f'Rail E end {side+1}', part.end_distance, actual,
                     .005, 'S15 p.56 Eq.2.2')
        for j in range(part.holes):
            index = depth_index+j
            suffix = '' if j == 0 else f' bore {j+1}'
            rows.num('Rail h'+suffix, part.rail['h'],
                     minimum_distance(result, index),
                     .005, rail_source)
        rows.gap('Rail mass kg/m (model volume mm3 shown)', RAIL_MASS[part.size],
                 bodies.get('Rail', {}).get('volume_mm3'), rail_source+' Weight',
                 'No cited material density is available; raceway material removal is not modeled. Envelope volume cannot establish catalog rail mass')
    if part.block:
        offset = 2 if part.kind != 'block' else 1
        for i in range(part.n_blocks):
            label = f'Block {i+1} '
            reply = result[offset+i] if len(result) > offset+i else {}
            if isinstance(reply, list):
                reply = reply[0] if reply else {}
            holes = [h for h in hole_cylinders(reply.get('faces', []))
                     if abs(h['axis'][2]) > .999]
            tapped_flange = part.series == 'EGW' and part.mount == 'A'
            if tapped_flange:
                block_top = bodies.get(f'Block {i+1}', {}).get('bbox', {}).get('max', [None]*3)[2]
                holes = flange_threads(reply.get('faces', []), block_top)
            rows.eq(label+'mounting hole count', part.block['n_holes'], len(holes), block_source)
            nominal = part.block.get('hole_d', float(part.block['M'][1:]))
            # Emit every expected bore even when the kernel finds none. A
            # missing interface must retain its dimension row as a failure.
            for j in range(part.block['n_holes']):
                hole = holes[j] if j < len(holes) else None
                rows.num(label+f'mounting diameter {j+1}', nominal,
                         2*hole['radius'] if hole else None, .005, block_source)
            if tapped_flange:
                # The drawn thread ends at the flange underside T1, where the clearance pocket begins.
                for j in range(part.block['n_holes']):
                    hole = holes[j] if j < len(holes) else None
                    rows.num(label+f'thread depth T1 hole {j+1}', part.block['M_depth'],
                             hole['depth'] if hole else None, .005, block_source)
                rows.eq(label+'tapped holes open into a pocket', part.block['n_holes'],
                        sum(h['pocket'] for h in holes), block_source)
            centre = 0 if part.kind == 'block' else (
                part.rail_length/2 + (i-(part.n_blocks-1)/2)*block_step(part.series[2], part.size, part.block['L'], part.n_blocks, part.rail_length))
            expected_xs = [centre] if part.load == 'S' else [
                centre-part.block['C']/2, centre+part.block['C']/2]
            expected_points = sorted((x, y) for x in expected_xs
                                     for y in (-part.block['B']/2, part.block['B']/2))
            # Pair each measured axis with the nearest unmatched nominal axis.
            # Lexicographic sorting is unstable when nominally equal X values
            # differ by kernel rounding, reversing the two Y positions.
            remaining = [(h['origin'][0], h['origin'][1]) for h in holes]
            actual_points = []
            for expected in expected_points:
                if not remaining:
                    break
                nearest = min(range(len(remaining)), key=lambda j: sum(
                    (remaining[j][a]-expected[a])**2 for a in (0, 1)))
                actual_points.append(remaining.pop(nearest))
            for j, expected in enumerate(expected_points):
                for axis, name in enumerate(('X', 'Y')):
                    rows.num(label+f'mounting center {j+1} {name}', expected[axis],
                             actual_points[j][axis] if j < len(actual_points) else None,
                             .005, block_source)
            ys = uniq([h['origin'][1] for h in holes])
            xs = uniq([h['origin'][0] for h in holes])
            bounds = bodies.get(f'Block {i+1}', {}).get('bbox', {})
            lo, hi = bounds.get('min', [None]*3), bounds.get('max', [None]*3)
            rows.num(label+'B', part.block['B'], ys[-1]-ys[0] if len(ys) == 2 else None, .005, block_source)
            if part.series == 'EGH':
                left, right = side_steps(reply.get('faces', []), lo, hi)
                rows.num(label+'side step depth, left side seen from the nipple end (+Y)', part.block['W']*STEP_RATIO,
                         left[0] if left is not None and len(left) == 1 else None, .005, block_source+' front view')
                rows.eq(label+'steps on the right side seen from the nipple end (-Y)', 0, right, block_source+' front view')
            for side in (0, 1):
                actual = None
                if len(ys) == 2 and lo[1] is not None:
                    actual = ys[0]-lo[1] if side == 0 else hi[1]-ys[-1]
                rows.num(label+f'B1 side {side+1}', part.block['B1'], actual, .005, block_source)
            # Assemblies have an actual rail datum. Using its nominal width
            # here would hide a displaced rail even when every envelope passes.
            if part.kind != 'block':
                rail_bounds = bodies.get('Rail', {}).get('bbox', {})
                rail_lo = rail_bounds.get('min', [None]*3)[1]
                rail_hi = rail_bounds.get('max', [None]*3)[1]
            else:
                rail_lo, rail_hi = None, None
            for side, actual in enumerate((
                    rail_lo-lo[1] if rail_lo is not None and lo[1] is not None else None,
                    hi[1]-rail_hi if rail_hi is not None and hi[1] is not None else None)):
                suffix = '' if side == 0 else ' side 2'
                if part.kind == 'block':
                    rows.rows.append((GAP, label+'N'+suffix,
                                      f"{part.block['N']:.4g}", '-', '', block_source,
                                      'DECLARED GAP: Standalone block has no measured rail datum; '
                                      'nominal rail width cannot verify this assembly dimension'))
                else:
                    rows.num(label+'N'+suffix, part.block['N'], actual, .005,
                             block_source)
            if part.block['C'] is not None:
                rows.num(label+'C', part.block['C'], xs[-1]-xs[0] if len(xs) == 2 else None, .005, block_source)
            ends = [bodies.get(f'Block {i+1} End {side} (appearance, approximate)', {}).get('bbox', {})
                    for side in (-1, 1)]
            start = ends[0].get('min', [None]*3)[0]
            end = ends[1].get('max', [None]*3)[0]
            rows.num(label+'L', part.block['L'], end-start if start is not None and end is not None else None, .005, block_source)
            # Printed fitting datums use measured cap and steel faces.
            grease = bodies.get(f'Block {i+1} Grease (appearance, approximate)', {}).get('bbox', {})
            grease_lo = grease.get('min', [None]*3)
            grease_hi = grease.get('max', [None]*3)
            raw = (_EGH if part.series == 'EGH' else _EGW)[part.size]
            rows.num(label+'G', num(raw['G']),
                     start-grease_lo[0] if start is not None and grease_lo[0] is not None else None,
                     .005, block_source)
            rows.num(label+'grease attachment', 0,
                     start-grease_hi[0] if start is not None and grease_hi[0] is not None else None,
                     .005, block_source)
            rows.num(label+'H2', num(raw['H2']),
                     hi[2]-(grease_lo[2]+grease_hi[2])/2
                     if hi[2] is not None and grease_lo[2] is not None and grease_hi[2] is not None else None,
                     .005, block_source)
            for side in (-1, 1):
                index = port_indices[i, side]
                reply = result[index] if len(result) > index else {}
                if isinstance(reply, list):
                    reply = reply[0] if reply else {}
                ports = hole_cylinders(reply.get('faces', []))
                for axis, dimension in ((1, 'K2'), (2, 'K1')):
                    group = [port for port in ports if abs(port['axis'][axis]) > .999]
                    rows.eq(label+dimension+f' axis count side {side}', 1, len(group), block_source)
                    origin = group[0]['origin'] if len(group) == 1 else None
                    reference = (lo[0] if side == -1 else hi[0]) if axis == 1 else (
                        (xs[0] if side == -1 else xs[-1]) if len(xs) == len(expected_xs) else None)
                    key = 'K2' if axis == 1 else 'K1_sa' if part.load == 'S' else 'K1_ca'
                    rows.num(label+dimension+f' side {side}', num(raw[key]),
                             side*(origin[0]-reference) if origin and reference is not None else None,
                             .005, block_source)
                    if axis == 1:
                        rows.num(label+'H3'+f' side {side}', num(raw['H3']),
                                 hi[2]-origin[2] if origin and hi[2] is not None else None,
                                 .005, block_source)
                    else:
                        rows.num(label+f'top port center Y side {side}', 0,
                                 origin[1] if origin else None, .005, block_source)
            # A correct span alone permits both faces to shift together.
            # Anchor each printed length to the independently measured mounting
            # pattern, retaining a failure when either face or axis is absent.
            mounting_center = (xs[0]+xs[-1])/2 if len(xs) == len(expected_xs) else None
            for dimension, faces in (('L1', (lo[0], hi[0])), ('L', (start, end))):
                for side, face in enumerate(faces):
                    actual = None
                    if mounting_center is not None and face is not None:
                        actual = 2*(mounting_center-face if side == 0 else face-mounting_center)
                    rows.num(label+dimension+f' centered span side {side+1}',
                             part.block[dimension], actual, .005, block_source)
        if part.series == 'EGW':
            for i, index in flange_indices.items():
                rows.num(f'Block {i+1} T1', num(_EGW[part.size]['T1']),
                         minimum_distance(result, index),
                         .005, block_source)
        raw = (_EGH if part.series == 'EGH' else _EGW)[part.size]
        for block_index in range(part.n_blocks):
            gap_prefix = 'Block ' if block_index == 0 else f'Block {block_index+1} '
            for label in ('T',):
                if label == 'T1' and part.series == 'EGH':
                    continue
                key = ('K1_sa' if part.load == 'S' else 'K1_ca') if label == 'K1' else label
                # No geometric measurement exists for this omitted feature. Keep
                # the printed value, but never count the declaration as a pass.
                rows.rows.append((GAP, gap_prefix+label, f'{num(raw[key]):.4g}',
                                  '-', '', block_source,
                                  'DECLARED GAP: Feature not modeled in the recipe; '
                                  'no independent geometric measurement is available'))
        if part.series == 'EGH':
            for i, indices in enumerate(mounting_depth_indices):
                for j, index in enumerate(indices):
                    # Retain the original first-bore label for existing reports.
                    suffix = '' if j == 0 else f' bore {j+1}'
                    rows.num(f'Block {i+1} mounting depth l'+suffix,
                             part.block['M_depth'],
                             minimum_distance(result, index),
                             .005, block_source)
        for block_index in range(part.n_blocks):
            mass_label = ('Block mass kg (model steel volume mm3 shown)' if block_index == 0
                          else f'Block {block_index+1} mass kg (model steel volume mm3 shown)')
            rows.gap(mass_label, BLOCK_MASS[part.series][part.size][part.load == 'C'],
                     bodies.get(f'Block {block_index+1}', {}).get('volume_mm3'), block_source+' Weight',
                     'No cited material densities are available; plastic end caps and seals are excluded, and raceway and recirculation voids are not modeled')
    return rows
