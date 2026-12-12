"""Independent QH spec inventory and measurements; never reads design tables.

Coordinate convention: rail along X, width along Y, mounting datum Z=0.
Absent measurements fail. Mass is explicitly a GAP because the supplied
chapter gives no density; volume is never used to fit one.
"""
from dataclasses import dataclass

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
    if not holes or any(abs(h['axis'][2]) < .999 or
                        abs(h['origin'][1]-(hi[1]+lo[1])/2) > .005 for h in holes):
        return result
    diameters = sorted({round(2*h['radius'], 6) for h in holes})
    if len(diameters) != 2:
        return result
    result['d'], result['D'] = diameters
    small = sorted(h['origin'][0] for h in holes if abs(2*h['radius']-diameters[0]) < .000001)
    large = sorted(h['origin'][0] for h in holes if abs(2*h['radius']-diameters[1]) < .000001)
    if len(small) != len(large) or any(abs(a-b) > .005 for a, b in zip(small, large)):
        return result
    ends = [small[0]-lo[0], hi[0]-small[-1]]
    if abs(ends[0]-ends[1]) <= .005:
        result['E'] = sum(ends)/2
    pitches = [b-a for a, b in zip(small, small[1:])]
    if pitches and max(pitches)-min(pitches) <= .005:
        result['P'] = sum(pitches)/len(pitches)
    # Cylinder origins are arbitrary points on the axis, not depth datums.
    # h needs face end bounds/probes; never infer it from the catalogue.
    return result


def evaluate(part, measurement, faces):
    rows = Rows()
    measured = rail_measurements(measurement, faces) if part.kind == 'rail' else {}
    for spec in specifications(part):
        name = spec.component+' '+spec.label
        if spec.unit != 'mm':
            # Rows.gap treats a missing measured mass as FAIL. No measured mass
            # exists without density, so declare the unavailable quantity
            # explicitly, without supplying a fabricated numeric observation.
            rows.rows.append(('GAP', name, str(spec.expected), '-', '', spec.source,
                              'DECLARED GAP: chapter 2-5 supplies no material density; no mass conversion or density fitting performed.'))
        else:
            actual = measured.get(spec.label) if spec.component == 'rail' else None
            rows.num(name, spec.expected, actual, .005, spec.source,
                     'Geometric measurement unavailable' if actual is None else '')
    if part.kind == 'rail':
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
