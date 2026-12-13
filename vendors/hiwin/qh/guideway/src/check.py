"""Independent QH spec inventory and measurements; never reads design tables.

Coordinate convention: rail along X, width along Y, mounting datum Z=0.
Absent measurements fail. Mass is explicitly a GAP because the supplied
chapter gives no density; volume is never used to fit one.
"""
from dataclasses import dataclass
import math

from runtime.check import Rows, hole_cylinders, run_measure
from .catalogue import BLOCKS, RAILS


@dataclass(frozen=True)
class Dimension:
    component: str
    label: str
    expected: float
    source: str
    unit: str = 'mm'


def specifications(part):
    """One row for each populated printed dimension, including printed masses.

    Nominal hole is the printed M diameter for A/C and clearance for B.
    NONE denotes an absent label, never an expected zero measurement.
    """
    result = []
    for component, record in [('block', BLOCKS.get(part.block)),
                              ('rail', RAILS[part.size] if part.kind != 'block' else None)]:
        if record is None:
            continue
        for label, value in record.items():
            if label in ('key', 'size', 'source', 'page', 'status') or value == 'NONE':
                continue
            unit = {'block_kg': 'kg', 'rail_kg_m': 'kg/m'}.get(label, 'mm')
            result.append(Dimension(component, label, float(value),
                                    record['source']+' p.'+record['page'], unit))
    return result


def rail_measurements(measurement, faces, edges=()):
    """Measure rail envelope and hole pattern from bounds and cylinder faces.

    This accepts only a single closed rail body. Bounds cannot accidentally
    certify an assembly's overall envelope as the rail section. Cylinder
    centres are projected to X; split cylindrical faces are deduplicated by
    the shared harness. All holes must be vertical and on the rail midline.
    """
    bodies = measurement.get('bodies', [])
    if len(bodies) != 1 or not bodies[0].get('closed'):
        return {}
    bbox = bodies[0].get('bbox', {})
    lo, hi = bbox.get('min'), bbox.get('max')
    if lo is None or hi is None:
        return {}
    result = {'WR': hi[1]-lo[1], 'HR': hi[2]-lo[2], 'length': hi[0]-lo[0]}
    holes = hole_cylinders(faces)
    if not holes or any(math.hypot(h['axis'][0], h['axis'][1]) > 1e-6 or
                        abs(h['origin'][1]-(hi[1]+lo[1])/2) > .005 for h in holes):
        return result
    diameters = sorted({2*h['radius'] for h in holes})
    if len(diameters) != 2:
        return result
    small = sorted(h['origin'][0] for h in holes if 2*h['radius'] == diameters[0])
    large = sorted(h['origin'][0] for h in holes if 2*h['radius'] == diameters[1])
    if len(small) != len(large) or any(abs(a-b) > .005 for a, b in zip(small, large)):
        return result
    # A pair of cylindrical walls establishes a counterbore only when both
    # radii occupy the same stations. Do not certify d/D from orphan walls.
    # Both radii must describe internal holes with centres inside the rail.
    # A coaxial boss outside the envelope is not a mounting hole.
    if (diameters[0] <= 0 or diameters[1] >= hi[1]-lo[1] or
            any(x-diameters[1]/2 <= lo[0] or x+diameters[1]/2 >= hi[0]
                for x in large)):
        return result
    # Intersecting neighboring counterbores are not separate mounting holes.
    if any(b-a <= diameters[1] for a, b in zip(large, large[1:])):
        return result
    result['d'], result['D'] = diameters
    ends = [small[0]-lo[0], hi[0]-small[-1]]
    if abs(ends[0]-ends[1]) <= .005:
        result['E'] = sum(ends)/2
    pitches = [b-a for a, b in zip(small, small[1:])]
    if pitches and max(pitches)-min(pitches) <= .005:
        result['P'] = sum(pitches)/len(pitches)
    # Cylinder origins are arbitrary points on the axis. Closed circular
    # boundary edges instead establish the actual counterbore shoulder.
    depth = counterbore_depth(edges, small, diameters, lo[2], hi[2],
                              (hi[1]+lo[1])/2)
    if depth is not None:
        result['h'] = depth
    return result



def circular_rims(edges):
    """Recover horizontal circular rims from complete, nonoverlapping arcs.

    Three measured points define each arc's circle. Measured arc length must
    agree with its angular sweep. Coverage must be exactly one revolution;
    equal total length alone cannot hide overlapping arcs and missing sectors.
    No catalog dimension participates in reconstruction.
    """
    groups = []
    tau = 2*math.pi
    for edge in edges:
        points = [edge.get(k) for k in ('start', 'mid', 'end')]
        if any(p is None for p in points):
            continue
        a, m, b = points
        if max(p[2] for p in points)-min(p[2] for p in points) > 1e-7:
            continue
        if math.dist(a, b) <= 1e-7:
            cx, cy = (a[0]+m[0])/2, (a[1]+m[1])/2
            radius = math.dist(a, m)/2
            intervals = [(0, tau)]
            sweep = tau
        else:
            ux, uy = m[0]-a[0], m[1]-a[1]
            vx, vy = b[0]-a[0], b[1]-a[1]
            det = 2*(ux*vy-uy*vx)
            if abs(det) < 1e-12:
                continue
            u2, v2 = ux*ux+uy*uy, vx*vx+vy*vy
            cx = a[0]+(u2*vy-v2*uy)/det
            cy = a[1]+(ux*v2-vx*u2)/det
            radius = math.hypot(a[0]-cx, a[1]-cy)
            start, middle, end = [math.atan2(p[1]-cy, p[0]-cx) % tau for p in points]
            sweep = (end-start) % tau
            if (middle-start) % tau > sweep:
                start, sweep = end, tau-sweep
            stop = start+sweep
            intervals = [(start, min(stop, tau))]
            if stop > tau:
                intervals.append((0, stop-tau))
        if radius <= 0 or abs(edge.get('length', 0)-radius*sweep) > 1e-6:
            continue
        circle = (cx, cy, a[2], radius)
        group = next((g for g in groups if all(abs(x-y) <= 1e-7
                     for x, y in zip(g[0], circle))), None)
        if group is None:
            group = [circle, []]
            groups.append(group)
        group[1].extend(intervals)
    rims = []
    for circle, intervals in groups:
        cursor = 0
        valid = True
        for start, stop in sorted(intervals):
            if abs(start-cursor) > 1e-7:
                valid = False
                break
            cursor = stop
        if valid and abs(cursor-tau) <= 1e-7:
            rims.append(circle)
    return rims


def counterbore_depth(edges, stations, diameters, bottom, top, midline):
    """Observe full circular bore rims, independently of the cylinder origins.

    Require four rings per station: small at bottom and shoulder, large at
    shoulder and top. Extra levels, incomplete rings, missing rims or unequal
    shoulders leave depth unavailable. Split arcs require exact circle coverage.
    """
    rings = [(x, z, 2*r) for x, y, z, r in circular_rims(edges)
             if abs(y-midline) <= .005]
    depths = []
    for station in stations:
        levels = []
        for diameter in diameters:
            zs = sorted(z for x, z, d in rings
                        if abs(x-station) <= .005 and abs(d-diameter) <= .005)
            if len(zs) != 2:
                return None
            levels.append(zs)
        small, large = levels
        if (abs(small[0]-bottom) > .005 or abs(large[1]-top) > .005 or
                abs(small[1]-large[0]) > .005 or
                not bottom < small[1] < top):
            return None
        depths.append(top-(small[1]+large[0])/2)
    if not depths or max(depths)-min(depths) > .005:
        return None
    return sum(depths)/len(depths)


def block_measurements(measurement, faces=(), edges=()):
    """Observe the bare block envelope, without confusing H with thickness.

    H is the assembled height above the rail mounting datum. A detached
    block's bounding box cannot establish that datum or the saddle clearance.
    L and W are the overall longitudinal and transverse dimensions only.
    Multiple bodies need explicit component identification before measuring.
    """
    bodies = measurement.get('bodies', [])
    if len(bodies) != 1 or not bodies[0].get('closed'):
        return {}
    bbox = bodies[0].get('bbox', {})
    lo, hi = bbox.get('min'), bbox.get('max')
    if lo is None or hi is None:
        return {}
    result = {'L': hi[0]-lo[0], 'W': hi[1]-lo[1]}
    # Select vertical mounting axes; longitudinal lubrication bores do not
    # belong to this pattern. Require the complete rectangle, without using
    # an expected pitch, diameter or position to select favourable faces.
    holes = [h for h in hole_cylinders(faces)
             if math.hypot(h['axis'][0], h['axis'][1]) <= 1e-6]
    if len(holes) != 4:
        return result
    radii = [h['radius'] for h in holes]
    if min(radii) <= 0 or max(radii)-min(radii) > 1e-6:
        return result
    points = sorted((h['origin'][0], h['origin'][1]) for h in holes)
    left, right = points[:2], points[2:]
    if (abs(left[0][0]-left[1][0]) > 1e-6 or
            abs(right[0][0]-right[1][0]) > 1e-6 or
            abs(left[0][1]-right[0][1]) > 1e-6 or
            abs(left[1][1]-right[1][1]) > 1e-6):
        return result
    x0, y0 = left[0]
    x1, y1 = right[1]
    radius = max(radii)
    if (x1 <= x0 or y1 <= y0 or
            x0-radius <= lo[0] or x1+radius >= hi[0] or
            y0-radius <= lo[1] or y1+radius >= hi[1]):
        return result
    result.update(B=y1-y0, C=x1-x0, nominal_hole=2*radii[0])
    # B1 is the transverse edge offset on both sides. An off-centre pattern
    # can establish its own pitch but cannot establish the symmetric offset.
    offsets = (y0-lo[1], hi[1]-y1)
    if abs(offsets[0]-offsets[1]) <= 1e-6:
        result['B1'] = offsets[0]
    depth = mounting_depth(edges, points, 2*radii[0], lo[2], hi[2])
    if depth is not None:
        result['thread_depth'] = depth
    return result


def mounting_depth(edges, points, diameter, bottom, top):
    """Observe nominal blind mounting depth, not a thread's helical detail.

    Each of the four mounting axes needs a closed rim at the top and a
    second at the same blind depth. Through holes, incomplete arcs, duplicate
    rims and unequal bottoms do not establish the printed nominal depth.
    Cylinder origins have no role in locating the blind bottoms.
    """
    rings = [(x, y, z) for x, y, z, r in circular_rims(edges)
             if abs(2*r-diameter) <= 1e-6]
    depths = []
    for x, y in points:
        levels = sorted(z for cx, cy, z in rings
                        if abs(cx-x) <= 1e-6 and abs(cy-y) <= 1e-6)
        if (len(levels) != 2 or abs(levels[1]-top) > 1e-6 or
                not bottom+1e-6 < levels[0] < top-1e-6):
            return None
        depths.append(top-levels[0])
    if len(depths) != 4 or max(depths)-min(depths) > 1e-6:
        return None
    return sum(depths)/len(depths)


def assembly_measurements(measurement, count):
    """Identify a rail by geometric containment, without catalog dimensions.

    The rail alone reaches the lowest Z datum. Every separate block must lie
    within its length and overhang both sides. Ambiguous or fused components
    cannot establish component dimensions. Faces need body-specific queries
    before mounting patterns can be checked in an assembly.
    """
    bodies = measurement.get('bodies', [])
    if len(bodies) != count+1 or any(not b.get('closed') for b in bodies):
        return None
    bounds = [b.get('bbox', {}) for b in bodies]
    if any('min' not in b or 'max' not in b for b in bounds):
        return None
    datum = min(b['min'][2] for b in bounds)
    candidates = [i for i, b in enumerate(bounds) if abs(b['min'][2]-datum) <= .005]
    if len(candidates) != 1:
        return None
    index = candidates[0]
    rail_body = bodies[index]
    lo, hi = bounds[index]['min'], bounds[index]['max']
    observations = []
    intervals = []
    for i, body in enumerate(bodies):
        if i == index:
            continue
        a, b = bounds[i]['min'], bounds[i]['max']
        if not (lo[0] <= a[0] < b[0] <= hi[0] and
                a[1] < lo[1] < hi[1] < b[1] and lo[2] < a[2] < hi[2] < b[2]):
            return None
        observed = block_measurements({'bodies': [body]})
        observed.update(H=b[2]-lo[2], H1=a[2]-lo[2])
        offsets = (lo[1]-a[1], b[1]-hi[1])
        if abs(offsets[0]-offsets[1]) <= .005:
            observed['N'] = sum(offsets)/2
        observations.append((a[0], observed))
        intervals.append((a[0], b[0]))
    # All blocks straddle the same rail, so intersecting longitudinal
    # intervals imply intersecting solids. Such an assembly cannot establish
    # installed dimensions, even when each bounding box looks plausible.
    intervals.sort()
    if any(left[1] > right[0] for left, right in zip(intervals, intervals[1:])):
        return None
    observations.sort(key=lambda item: item[0])
    return (rail_measurements({'bodies': [rail_body]}, []),
            [item[1] for item in observations])


def evaluate(part, measurement, faces, edges=()):
    rows = Rows()
    measured = {}
    if part.kind == 'rail':
        measured = rail_measurements(measurement, faces, edges)
    elif part.kind == 'block':
        measured = block_measurements(measurement, faces, edges)
    assembly = assembly_measurements(measurement, part.count) if part.kind == 'assembly' else None
    pending = []
    for spec in specifications(part):
        if part.kind == 'assembly' and spec.component == 'block':
            for i in range(part.count):
                observed = assembly[1][i] if assembly else {}
                pending.append((spec, 'block '+str(i+1)+' '+spec.label, observed))
        else:
            observed = assembly[0] if assembly and spec.component == 'rail' else measured
            pending.append((spec, spec.component+' '+spec.label, observed))
    for spec, name, observed in pending:
        if spec.unit != 'mm':
            # Rows.gap treats a missing measured mass as FAIL. No measured mass
            # exists without density, so declare the unavailable quantity
            # explicitly, without supplying a fabricated numeric observation.
            rows.rows.append(('GAP', name, str(spec.expected), '-', '', spec.source,
                              'DECLARED GAP: chapter 2-5 supplies no material density; no mass conversion or density fitting performed.'))
        else:
            actual = observed.get(spec.label)
            rows.num(name, spec.expected, actual, .005, spec.source,
                     'Geometric measurement unavailable' if actual is None else '')
    if part.kind in ('rail', 'assembly'):
        rows.num('rail ordered length', part.length,
                 (assembly[0] if assembly else measured).get('length'), .005,
                 'S94 p.94 ordering length; S95 p.95 table 2-5-3 range')
    return rows


def check(part, design, out):
    result = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': part.code}},
        {'command': 'model.edges', 'params': {'body': part.code}},
    ], out, 'qh-guideway')
    reply = result[1]
    faces = reply['faces'] if isinstance(reply, dict) else reply[0]['faces']
    edge_reply = result[2]
    edges = edge_reply['edges'] if isinstance(edge_reply, dict) else edge_reply[0]['edges']
    return evaluate(part, result[0], faces, edges)
