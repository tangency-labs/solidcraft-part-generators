"""Independent partial QW measurements, in XYZ (length Y, rail base Z=0).

Unmeasured block dimensions and masses remain explicit GAP rows.
No model is built here; these hooks do not establish complete catalogue fit.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .catalogue import DIMENSIONS


def evaluate_rail(part, measurement, faces):
    if part.kind != 'rail':
        raise ValueError('QW block and assembly measurement is not implemented')
    spec_rows = [r for r in DIMENSIONS if r['model'] == 'QWH'+part.size+'CA']
    spec = {r['label']: r['value'] for r in spec_rows}
    source = 'S129 p.129; S128 p.128 Table 2-7-18'
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed rail', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    bbox = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    lo, hi = bbox.get('min'), bbox.get('max')
    for label, axis, expected in [('WR', 0, float(spec['WR'])),
                                  ('rail length', 1, part.length),
                                  ('HR', 2, float(spec['HR']))]:
        rows.num(label, expected, hi[axis]-lo[axis] if lo and hi else None, .005, source)
    cylinders = [c for c in hole_cylinders(faces) if abs(c['axis'][2]) > .999]
    # The end view labels WB between TWO longitudinal mounting rows.
    # Page 128 explicitly calls the total number of bores 2 x n.
    expected_positions = [(x, y) for x in (-float(spec['WB'])/2, float(spec['WB'])/2)
                          for y in part.rail_holes()]
    by_position = {}
    for cylinder in cylinders:
        key = tuple(round(v, 5) for v in cylinder['origin'][:2])
        by_position.setdefault(key, []).append(cylinder)
    actual = sorted(by_position.items())
    rows.eq('mounting position count (2 x n)', len(expected_positions), len(actual), source)
    measured_centres = []
    for i, (expected_x, expected_y) in enumerate(expected_positions):
        group = sorted(actual[i][1], key=lambda c: c['radius']) if i < len(actual) else []
        rows.eq(f'coaxial bore surfaces {i+1}', 2, len(group), source)
        for index, label in enumerate(('d', 'D')):
            cylinder = group[index] if len(group) == 2 else None
            rows.num(f'{label} diameter {i+1}', float(spec[label]),
                     2*cylinder['radius'] if cylinder else None, .005, source)
            origin = cylinder['origin'] if cylinder else None
            rows.num(f'{label} hole {i+1} centre X', expected_x,
                     origin[0] if origin else None, .005, source)
            y = origin[1]-lo[1] if origin and lo else None
            rows.num(f'{label} hole {i+1} from end', expected_y, y, .005, source)
        measured_centres.append(group[0]['origin'] if len(group) == 2 else None)
    n = len(part.rail_holes())
    # Direct differences of measured centres also expose pitch and row spacing.
    for i in range(n):
        left, right = measured_centres[i], measured_centres[n+i]
        rows.num(f'WB {i+1}', float(spec['WB']),
                 right[0]-left[0] if left and right else None, .005, source)
    for side in range(2):
        for i in range(n-1):
            first, second = measured_centres[side*n+i:side*n+i+2]
            rows.num(f'P row {side+1} interval {i+1}', float(spec['P']),
                     second[1]-first[1] if first and second else None, .005, source)
        first, last = measured_centres[side*n], measured_centres[(side+1)*n-1]
        end = part.rail_holes()[0]
        rows.num(f'E row {side+1} start', end,
                 first[1]-lo[1] if first and lo else None, .005, source)
        rows.num(f'E row {side+1} finish', end,
                 hi[1]-last[1] if last and hi else None, .005, source)
    # No material density is stated by these source pages. A volume-derived
    # mass would invent a material constant; retain the printed mass as a GAP,
    # with no fabricated measured value and no pass credit.
    rows.rows.append((GAP, 'rail mass kg/m', spec['rail_kg_m'], '-', '', source,
                      'DECLARED GAP: no cited material density; mass not calculated'))
    return rows


def evaluate_block(part, measurement):
    """Check block bounds in the assembly datum; expose every remaining label.

    W and L are extents. H and H1 are elevations from the rail base, not
    block thicknesses. The reader must not translate a standalone block to
    Z=0: that would erase the independently measurable assembly clearance.
    """
    if part.kind != 'block':
        raise ValueError('QW block evaluation requires a block code')
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed block', 1,
            len(bodies) if all(b.get('closed') for b in bodies) else 0,
            'S129 p.129; S130 p.130')
    bbox = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    lo, hi = bbox.get('min'), bbox.get('max')
    measured = {
        'W': hi[0]-lo[0] if lo and hi else None,
        'L': hi[1]-lo[1] if lo and hi else None,
        'H': hi[2] if hi else None,
        'H1': lo[2] if lo else None,
    }
    # Rail labels belong to the separate rail checker, not the block body.
    rail_labels = {'WR', 'WB', 'HR', 'D', 'h', 'd', 'P', 'E', 'rail_kg_m'}
    for spec in DIMENSIONS:
        if spec['model'] != part.model or spec['label'] in rail_labels:
            continue
        label = spec['label']
        source = spec['source']+' p.'+spec['page']
        if spec['value'] == '-':
            # The catalogue's dash is not a zero dimension or a pass.
            continue
        if label in measured:
            rows.num(label, float(spec['value']), measured[label], .005, source)
        else:
            reason = ('no cited material density or block material composition'
                      if label == 'block_kg' else
                      'independent feature measurement not implemented')
            rows.rows.append((GAP, label, spec['value'], '-', '', source,
                              'DECLARED GAP: '+reason))
    return rows


def check(part, design, out):
    if part.kind == 'assembly':
        raise ValueError('QW assembly measurement is not implemented')
    if part.kind == 'block':
        result = run_measure(design, [
            {'command': 'inspect.measure', 'params': {}},
        ], out, 'qw-block')
        return evaluate_block(part, result[0])
    result = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': part.code}},
    ], out, 'qw-rail')
    face_result = result[1]
    faces = face_result['faces'] if isinstance(face_result, dict) else face_result[0]['faces']
    return evaluate_rail(part, result[0], faces)
