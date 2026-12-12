"""Independent printed-dimension inventory; never read parametric tables.

Measurements use catalogue labels qualified by component, e.g. block.H.
Absent geometric measurements fail. Mass remains an explicit GAP until a
catalogue material and independent density source have been established.
"""
import csv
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


def requirements(part):
    """Yield (component.label, printed value, citation) for this ordering code."""
    row = BLOCKS[part.model] if part.model else next(
        r for name, r in BLOCKS.items() if name == f'CGH{part.size}CA')
    if part.kind != 'rail':
        for label in BLOCK_LABELS:
            if row.get(label):
                yield 'block.' + label, float(row[label]), row['source'] + ' p.' + row['page']
    if part.kind != 'block':
        rail = BOTTOM[str(part.size)] if part.mounting == 'T' else row
        labels = ('WR', 'HR', 'thread_d', 'thread_pitch', 'depth', 'P', 'E') if part.mounting == 'T' else RAIL_LABELS
        for label in labels:
            yield 'rail.' + label, float(rail[label]), rail['source'] + ' p.' + rail['page']
        yield 'rail.L', part.length, 'CG144 p.144 equation 2.1'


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


def rail_measurements(measurement, faces, mounting):
    """Extract rail X width, Y length, Z height and vertical mounting axes.

    No design parameters or catalogue dimensions are used for extraction.
    A single rail body is required. Cylinder groups use measured radii, so a
    wrong diameter cannot be silently replaced by its expected value.
    Axial depths require separate face probes and are deliberately absent.
    """
    bodies = measurement.get('bodies', [])
    if len(bodies) != 1 or not bodies[0].get('closed'):
        return {}, []
    bounds = bodies[0].get('bbox', {})
    lo, hi = bounds.get('min'), bounds.get('max')
    if lo is None or hi is None:
        return {}, []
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


def evaluate_rail(part, measurement, faces):
    """Check every station, both ends and both diameters of top rail holes."""
    if part.kind != 'rail':
        raise ValueError('rail measurement adapter requires a rail-only code')
    measured, stations = rail_measurements(measurement, faces, part.mounting)
    rows = evaluate(part, measured)
    source = 'CG144 p.144 table 2-8-25 and equation 2.1'
    spec = BOTTOM[str(part.size)] if part.mounting == 'T' else BLOCKS[f'CGH{part.size}CA']
    pitch, end = float(spec['P']), float(spec['E'])
    count = round((part.length-2*end)/pitch)+1
    rows.eq('rail mounting station count', count, len(stations), source)
    for i in range(count):
        station = stations[i] if i < len(stations) else (None, None)
        rows.num(f'rail hole {i+1} from first end', end+i*pitch, station[0], 1e-6, source)
        rows.num(f'rail hole {i+1} on centreline', 0, station[1], 1e-6, source)
    last = measured['rail.L']-stations[-1][0] if stations else None
    rows.num('rail last end distance', end, last, 1e-6, source)
    if part.mounting == 'R':
        counterbores = [c for c in hole_cylinders(faces, tol=1e-7)
                        if abs(c['axis'][2]) > 1-1e-9
                        and abs(2*c['radius']-float(spec['D'])) < 1e-6]
        rows.eq('rail counterbore count', count, len(counterbores), source)
        positions = sorted((c['origin'][1], c['origin'][0]) for c in counterbores)
        bodies = measurement.get('bodies', [])
        bounds = bodies[0]['bbox'] if len(bodies) == 1 else None
        for i in range(count):
            y, x = positions[i] if i < len(positions) else (None, None)
            rows.num(f'rail counterbore {i+1} from first end', end+i*pitch,
                     y-bounds['min'][1] if y is not None and bounds else None, 1e-6, source)
            rows.num(f'rail counterbore {i+1} on centreline', 0,
                     x-(bounds['min'][0]+bounds['max'][0])/2 if x is not None and bounds else None,
                     1e-6, source)
    return rows


def check(part, design, out):
    """Measure inserted rails; block and assembly adapters remain unfinished."""
    if part.kind != 'rail':
        return evaluate(part, {})
    replies = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': part.code}},
    ], out, 'cg-rail')
    reply = replies[1]
    faces = reply['faces'] if isinstance(reply, dict) else reply[0]['faces']
    return evaluate_rail(part, replies[0], faces)
