"""Independent rail envelope and mounting pattern checks, in XYZ (length Y).

This hook is not a complete QW checker: blocks, section details, counterbore
floor depth and mass still need independent measurement. No model is built here.
"""
from runtime.check import Rows, hole_cylinders, run_measure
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
    expected_positions = part.rail_holes()
    for label in ('d', 'D'):
        # Sort the actual cylinders spatially; never select by expected radius.
        # Each through bore has a larger coaxial counterbore.
        by_position = {}
        for c in cylinders:
            key = tuple(round(v, 5) for v in c['origin'][:2])
            by_position.setdefault(key, []).append(c)
        actual = sorted(by_position.items(), key=lambda item: item[0][1])
        rows.eq(label+' hole count', len(expected_positions), len(actual), source)
        for i, expected in enumerate(expected_positions):
            group = actual[i][1] if i < len(actual) else []
            group = sorted(group, key=lambda c: c['radius'])
            cylinder = group[0 if label == 'd' else -1] if len(group) == 2 else None
            rows.num(f'{label} diameter {i+1}', float(spec[label]),
                     2*cylinder['radius'] if cylinder else None, .005, source)
            if label == 'd':
                origin = cylinder['origin'] if cylinder else None
                rows.num(f'hole {i+1} centre X', 0, origin[0] if origin else None, .005, source)
                y = origin[1]-lo[1] if origin and lo else None
                rows.num(f'hole {i+1} from end', expected, y, .005, source)
    return rows


def check(part, design, out):
    if part.kind != 'rail':
        raise ValueError('QW block and assembly measurement is not implemented')
    result = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': part.code}},
    ], out, 'qw-rail')
    face_result = result[1]
    faces = face_result['faces'] if isinstance(face_result, dict) else face_result[0]['faces']
    return evaluate_rail(part, result[0], faces)
