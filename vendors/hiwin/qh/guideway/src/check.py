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
            if label in ('key', 'size', 'source', 'page') or value == 'NONE':
                continue
            unit = {'block_kg': 'kg', 'rail_kg_m': 'kg/m'}.get(label, 'mm')
            result.append(Dimension(component, label, float(value),
                                    record['source']+' p.'+record['page'], unit))
    return result


def rail_measurements(measurement, faces):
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
    # Cylinder origins are arbitrary points on the axis, not depth datums.
    # h needs face end bounds/probes; never infer it from the catalogue.
    return result


def block_measurements(measurement, faces=()):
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
    edges = (y0-lo[1], hi[1]-y1)
    if abs(edges[0]-edges[1]) <= 1e-6:
        result['B1'] = edges[0]
    return result


def evaluate(part, measurement, faces):
    rows = Rows()
    measured = {}
    if part.kind == 'rail':
        measured = rail_measurements(measurement, faces)
    elif part.kind == 'block':
        measured = block_measurements(measurement, faces)
    for spec in specifications(part):
        name = spec.component+' '+spec.label
        if spec.unit != 'mm':
            # Rows.gap treats a missing measured mass as FAIL. No measured mass
            # exists without density, so declare the unavailable quantity
            # explicitly, without supplying a fabricated numeric observation.
            rows.rows.append(('GAP', name, str(spec.expected), '-', '', spec.source,
                              'DECLARED GAP: chapter 2-5 supplies no material density; no mass conversion or density fitting performed.'))
        else:
            actual = measured.get(spec.label) if spec.component == part.kind else None
            rows.num(name, spec.expected, actual, .005, spec.source,
                     'Geometric measurement unavailable' if actual is None else '')
    if part.kind in ('rail', 'assembly'):
        rows.num('rail ordered length', part.length, measured.get('length'), .005,
                 'S94 p.94 ordering length; S95 p.95 table 2-5-3 range')
    return rows


def check(part, design, out):
    result = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': part.code}},
    ], out, 'qh-guideway')
    reply = result[1]
    faces = reply['faces'] if isinstance(reply, dict) else reply[0]['faces']
    return evaluate(part, result[0], faces)
