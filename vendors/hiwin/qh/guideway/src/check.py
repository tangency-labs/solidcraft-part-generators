"""Independent QH specs and measurements; never reads the design tables.

Coordinates: rail along X, width along Y, mounting datum (rail bottom) Z = 0.
A block inserted alone keeps the same datum. A measurement that is not found
fails. Mass is a declared GAP: the chapter states no density.
"""
from dataclasses import dataclass
import math

from runtime.check import Rows, hole_cylinders, run_measure
from .catalogue import BLOCKS, RAILS
from .guideway import LENGTHS, SEALS

TOL = .005
AP = ' (appearance, approximate)'
MASS_GAP = ('DECLARED GAP: chapter 2-5 states no material density; no mass comparison '
            'and no density fitting.')


@dataclass(frozen=True)
class Dimension:
    component: str
    label: str
    expected: float
    source: str
    unit: str = 'mm'


def specifications(part):
    """One entry for each populated printed dimension, including printed masses.

    L is the ordered length: p.100 table 2-5-17 changes it with the dust
    protection. NONE marks a label the table does not print.
    """
    result = []
    block = BLOCKS.get(part.block)
    rail = RAILS[part.size] if part.kind != 'block' else None
    for component, record in [('block', block), ('rail', rail)]:
        if record is None:
            continue
        for label, value in record.items():
            if label in ('key', 'size', 'source', 'page', 'status') or value == 'NONE':
                continue
            unit = {'block_kg': 'kg', 'rail_kg_m': 'kg/m'}.get(label, 'mm')
            source = record['source']+' p.'+record['page']
            expected = float(value)
            if component == 'block' and label == 'L' and part.overall != expected:
                expected = part.overall
                source = 'S100 p.100 table 2-5-17'
            result.append(Dimension(component, label, expected, source, unit))
    if block is not None:
        result.append(Dimension('block', 'end_seal_t', float(SEALS[part.size]['end_seal_t']),
                                'S100 p.100 table 2-5-15'))
    return result


def block_names(i):
    base = f'Block {i}'
    return {'steel': base, 'capA': f'{base} end cap A{AP}', 'capB': f'{base} end cap B{AP}',
            'sealA': f'{base} end seal A{AP}', 'sealB': f'{base} end seal B{AP}',
            'nipple': f'{base} grease nipple{AP}'}


def body_names(part):
    names = ['Rail'] if part.kind != 'block' else []
    for i in range(1, part.count+1):
        names += block_names(i).values()
    return names


def box(bodies, name):
    """(min, max) of a closed body, or None."""
    body = bodies.get(name)
    if not body or not body.get('closed'):
        return None
    bbox = body.get('bbox') or {}
    if bbox.get('min') is None or bbox.get('max') is None:
        return None
    return bbox['min'], bbox['max']


def same(values, tol=TOL):
    """The mean of values that agree, else None."""
    values = list(values)
    if not values or max(values)-min(values) > tol:
        return None
    return sum(values)/len(values)


def horizontal(faces, sign):
    """(point, z) of planar faces whose outward normal is +Z or -Z."""
    result = []
    for face in faces:
        normal = face.get('plane_normal')
        point = face.get('point') or face.get('centroid')
        if normal and point and abs(normal[2]-sign) <= 1e-4:
            result.append((point, point[2]))
    return result


def along(holes, axis):
    index = 'XYZ'.index(axis)
    return [h for h in holes if abs(h['axis'][index]) > .999]


def rail_measurements(bodies, faces):
    """Envelope from bounds; holes from cylinders; counterbore floors from planes."""
    bounds = box(bodies, 'Rail')
    if not bounds:
        return {}
    lo, hi = bounds
    result = {'WR': hi[1]-lo[1], 'HR': hi[2]-lo[2], 'length': hi[0]-lo[0]}
    holes = along(hole_cylinders(faces.get('Rail', [])), 'Z')
    midline = (lo[1]+hi[1])/2
    if not holes or any(abs(h['origin'][1]-midline) > TOL for h in holes):
        return result
    diameters = sorted({round(2*h['radius'], 4) for h in holes})
    if len(diameters) != 2:
        return result
    small, large = (sorted(h['origin'][0] for h in holes if round(2*h['radius'], 4) == d)
                    for d in diameters)
    if len(small) != len(large) or any(abs(a-b) > TOL for a, b in zip(small, large)):
        return result
    result['d'], result['D'] = diameters
    result['holes'] = len(small)
    ends = same([small[0]-lo[0], hi[0]-small[-1]])
    if ends is not None:
        result['E'] = ends
    pitch = same(b-a for a, b in zip(small, small[1:]))
    if pitch is not None:
        result['P'] = pitch
    # Each hole needs its own counterbore floor. The reported face point may be
    # the area centroid, which for a whole or split ring lies inside the bore,
    # so only the outer counterbore radius bounds its distance from the axis.
    floors = horizontal(faces.get('Rail', []), 1)
    depths = []
    for x in small:
        depth = same(hi[2]-z for point, z in floors
                     if z < hi[2]-TOL
                     and math.hypot(point[0]-x, point[1]-midline) <= diameters[1]/2+TOL)
        if depth is None:
            break
        depths.append(depth)
    depth = same(depths)
    if depth is not None and len(depths) == len(small):
        result['h'] = depth
    return result


def mounting_pattern(faces):
    """The four mounting holes: the smallest vertical cylinders of the steel body."""
    holes = along(hole_cylinders(faces), 'Z')
    if not holes:
        return None
    radius = min(h['radius'] for h in holes)
    holes = [h for h in holes if h['radius']-radius <= 1e-4]
    if len(holes) != 4:
        return None
    points = sorted((h['origin'][0], h['origin'][1]) for h in holes)
    left, right = sorted(points[:2], key=lambda p: p[1]), sorted(points[2:], key=lambda p: p[1])
    if (same([left[0][0], left[1][0]]) is None or same([right[0][0], right[1][0]]) is None
            or same([left[0][1], right[0][1]]) is None or same([left[1][1], right[1][1]]) is None):
        return None
    return dict(diameter=2*radius, x0=left[0][0], x1=right[0][0], y0=left[0][1], y1=left[1][1],
                points=points)


def near_hole(pattern, point, radius):
    return any(math.hypot(point[0]-x, point[1]-y) <= radius+1e-3 for x, y in pattern['points'])


def steel_measurements(bounds, faces, datum):
    """Dimensions of the steel block body."""
    lo, hi = bounds
    width = hi[1]-lo[1]
    middle = (lo[1]+hi[1])/2
    result = {'L1': hi[0]-lo[0], 'W': width, 'H': hi[2]-datum, 'H1': lo[2]-datum}
    pattern = mounting_pattern(faces)
    if pattern:
        result.update(nominal_hole=pattern['diameter'], C=pattern['x1']-pattern['x0'],
                      B=pattern['y1']-pattern['y0'],
                      mounting_center_x=(pattern['x0']+pattern['x1']-lo[0]-hi[0])/2)
        edge = same([pattern['y0']-lo[1], hi[1]-pattern['y1']])
        if edge is not None:
            result['B1'] = edge

        # Require a floor at every hole. Counting faces alone can accept
        # duplicate or split faces at one hole while another floor is absent.
        floors = horizontal(faces, 1)
        depths = [same(hi[2]-z for point, z in floors
                       if z < hi[2]-TOL
                       and math.hypot(point[0]-x, point[1]-y)
                       <= pattern['diameter']/2+1e-3)
                  for x, y in pattern['points']]
        if all(depth is not None for depth in depths):
            depth = same(depths)
            if depth is not None:
                result['thread_depth'] = depth
    # Downward faces above the underside: the side step at T, the flange
    # underside at T1 and, inside a wider cylinder around a hole, the relief
    # roof at T2. The roof can lie above the side step, so split them first.
    down = [(point, z) for point, z in horizontal(faces, -1)
            if lo[2]+TOL < z < hi[2]-TOL and abs(point[1]-middle) > .3*width]
    if pattern:
        relief = max(h['radius'] for h in along(hole_cylinders(faces), 'Z'))
        if relief > pattern['diameter']/2+TOL:
            roofs = [(point, z) for point, z in down if near_hole(pattern, point, relief-.01)]
            down = [face for face in down if face not in roofs]
            # Each mounting hole needs its own relief roof. A surviving roof
            # elsewhere cannot establish the printed T2 at a missing relief.
            depths = [same(hi[2]-z for point, z in roofs
                           if math.hypot(point[0]-x, point[1]-y) <= relief+1e-3)
                      for x, y in pattern['points']]
            if all(depth is not None for depth in depths):
                depth = same(depths)
                if depth is not None:
                    result['T2'] = depth
    if faces:
        result['right_depths'] = sorted({round(hi[2]-z, 6) for point, z in down
                                         if point[1] < middle})
    if down:
        # Left is as seen from the grease nipple end. The nipple is at -X, so
        # the viewer's left is +Y: only that side steps in below T (p.103).
        left = [z for point, z in down if point[1] > middle]
        under = min(z for _, z in down)
        if left:
            step = max(left)
            result['T'] = hi[2]-step
            if step-under > TOL:
                result['T1'] = hi[2]-under
    return result


def side_face(bodies, faces, names):
    """The face of the end caps that the side ports open in: '-Y', '+Y' or 'unknown'.

    A cylinder's origin may lie anywhere on its axis, so the centroid of the
    port wall decides, against the middle of its cap.
    """
    sides = set()
    for cap in ('capA', 'capB'):
        bounds = box(bodies, names[cap])
        walls = [f for f in faces.get(names[cap], [])
                 if f.get('cylinder') and along([f['cylinder']], 'Y')]
        if not bounds or not walls:
            return 'unknown'
        middle = (bounds[0][1]+bounds[1][1])/2
        for wall in walls:
            point = wall.get('centroid')
            if not point or abs(point[1]-middle) <= TOL:
                return 'unknown'
            sides.add('-Y' if point[1] < middle else '+Y')
    return sides.pop() if len(sides) == 1 else 'unknown'


def block_measurements(i, bodies, faces, datum, rail_bounds=None):
    """Every dimension of block i that its built bodies show."""
    names = block_names(i)
    steel = box(bodies, names['steel'])
    if not steel:
        return {}
    lo, hi = steel
    result = steel_measurements(steel, faces.get(names['steel'], []), datum)
    center = (lo[0]+hi[0])/2
    seal_a, seal_b = box(bodies, names['sealA']), box(bodies, names['sealB'])
    if seal_a and seal_b:
        result['L'] = seal_b[1][0]-seal_a[0][0]
        thickness = same([seal_a[1][0]-seal_a[0][0], seal_b[1][0]-seal_b[0][0]])
        if thickness is not None:
            result['end_seal_t'] = thickness
    nipple = box(bodies, names['nipple'])
    if nipple and seal_a:
        result['G'] = seal_a[0][0]-nipple[0][0]
    axis = along(hole_cylinders(faces.get(names['nipple'], [])), 'X')
    if len(axis) == 1:
        result['H2'] = hi[2]-axis[0]['origin'][2]
    top, side = [], []
    for cap in ('capA', 'capB'):
        cylinders = hole_cylinders(faces.get(names[cap], []))
        top += along(cylinders, 'Z')
        side += along(cylinders, 'Y')
    if 'C' in result and len(top) == 2:
        value = same(abs(h['origin'][0]-center)-result['C']/2 for h in top)
        if value is not None:
            result['K1'] = value
    if len(side) == 2:
        value = same(abs(h['origin'][0]-center)-result['L1']/2 for h in side)
        if value is not None:
            result['K2'] = value
        height = same(hi[2]-h['origin'][2] for h in side)
        if height is not None:
            result['H3'] = height
    result['side_face'] = side_face(bodies, faces, names)
    if rail_bounds:
        rail_lo, rail_hi = rail_bounds
        overhang = same([rail_lo[1]-lo[1], hi[1]-rail_hi[1]])
        if overhang is not None:
            result['N'] = overhang
    return result


def placement_ok(part, bodies):
    """Every block sits within the rail length and no two blocks overlap."""
    rail = box(bodies, 'Rail')
    if not rail:
        return False
    spans = []
    for i in range(1, part.count+1):
        boxes = [box(bodies, name) for name in block_names(i).values()]
        if not all(boxes):
            return False
        spans.append((min(b[0][0] for b in boxes), max(b[1][0] for b in boxes)))
    spans.sort()
    inside = spans[0][0] >= rail[0][0]-TOL and spans[-1][1] <= rail[1][0]+TOL
    return inside and all(a[1] < b[0] for a, b in zip(spans, spans[1:]))


def evaluate(part, measurement, faces):
    """faces maps a body name to its model.faces list."""
    rows = Rows()
    bodies = {b['name']: b for b in measurement.get('bodies', [])}
    expected_bodies = body_names(part)
    source = 'S103 p.103'
    rows.eq('closed bodies', len(expected_bodies),
            sum(1 for name in expected_bodies if box(bodies, name)), source)
    rows.eq('bodies in the part', len(expected_bodies), len(measurement.get('bodies', [])), source)
    rail = rail_measurements(bodies, faces) if part.kind != 'block' else {}
    rail_bounds = box(bodies, 'Rail')
    datum = rail_bounds[0][2] if rail_bounds else 0.0
    blocks = {i: block_measurements(i, bodies, faces, datum, rail_bounds)
              for i in range(1, part.count+1)}
    for spec in specifications(part):
        if spec.component == 'rail':
            targets = [('rail '+spec.label, rail)]
        else:
            side = ', left side seen from the nipple end (+Y)' if spec.label == 'T' else ''
            targets = [(f'block {i} {spec.label}{side}', blocks[i]) for i in blocks]
        for name, observed in targets:
            if spec.unit != 'mm':
                rows.rows.append(('GAP', name, str(spec.expected), '-', '', spec.source, MASS_GAP))
            elif spec.label == 'N' and part.kind == 'block':
                rows.rows.append(('GAP', name, str(spec.expected), '-', '', spec.source,
                                  'DECLARED GAP: N is measured from the rail side; '
                                  'a block alone has no rail. Checked on the assembly codes.'))
            else:
                actual = observed.get(spec.label)
                rows.num(name, spec.expected, actual, TOL, spec.source,
                         'Geometric measurement unavailable' if actual is None else '')
    for i, observed in blocks.items():
        rows.num(f'block {i} mounting pattern centered along L1', 0,
                 observed.get('mounting_center_x'), TOL,
                 BLOCKS[part.block]['source']+' p.'+BLOCKS[part.block]['page'],
                 'Symmetric mounting pattern in the catalog top view; not an additional printed dimension.')
    # On a flange block the underside at T1 is on both sides; anything else is a step.
    under = next((spec.expected for spec in specifications(part)
                  if spec.component != 'rail' and spec.label == 'T1'), None)
    for i, observed in blocks.items():
        depths = observed.get('right_depths')
        steps = None if depths is None else sum(
            1 for depth in depths if under is None or abs(depth-float(under)) > TOL)
        rows.eq(f'block {i} steps on the right side seen from the nipple end (-Y)', 0, steps, source)
    for i, observed in blocks.items():
        rows.eq(f'block {i} side ports on the right face seen from the nipple end (-Y)', '-Y',
                observed.get('side_face', 'unknown'), 'S103 p.103')
    if part.kind != 'block':
        rows.num('rail ordered length', part.length, rail.get('length'), TOL,
                 'S94 p.94 ordering length; S95 p.95 table 2-5-3 range')
        rows.eq('rail mounting holes', part.holes, rail.get('holes'), source+'; L = 2E + (n-1)P')
    if part.kind == 'assembly':
        rows.true('blocks within the rail and apart', placement_ok(part, bodies), 'S94 p.94')
    return rows


def check(part, design, out):
    names = body_names(part)
    commands = [{'command': 'inspect.measure', 'params': {}}]
    commands += [{'command': 'model.faces', 'params': {'body': name}} for name in names]
    result = run_measure(design, commands, out, 'qh-guideway')
    faces = {}
    for name, reply in zip(names, result[1:]):
        faces[name] = reply['faces'] if isinstance(reply, dict) else reply[0]['faces']
    return evaluate(part, result[0], faces)
