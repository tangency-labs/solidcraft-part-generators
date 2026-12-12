"""Independent model measurements; omitted labels remain GAPs."""
from runtime.check import GAP, Rows, run_measure, hole_cylinders
from .guideway import BLOCKS

def declared_gap(rows, name, expected, source, reason):
    # An unimplemented probe has no measurement. Keep it visible without
    # passing a fabricated measurement to Rows.gap (which rejects None).
    rows.rows.append((GAP, name, f'{expected:.4g}', '-', '', source,
                      'DECLARED GAP: ' + reason))


def evaluate(part, measurement, faces=None):
    rows = Rows()
    spec = BLOCKS[part.model]
    source = f"{spec['source']}, G99TE24-2410 (2024), printed p.{spec['page']}"
    bodies = measurement.get('bodies', [])
    bbox = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    low, high = bbox.get('min'), bbox.get('max')
    rows.true("single measured body", len(bodies) == 1 and bool(low) and bool(high), source)
    measured = {}
    if low and high:
        measured = dict(zip(('L', 'W', 'body_height'), [b-a for a,b in zip(low, high)]))
        measured.update(H=high[2], H1=low[2])
    square = bool(spec.get('tap_depth'))
    if square:
        holes = [h for h in hole_cylinders(faces or []) if abs(h['axis'][2]) > .999]
        rows.eq('four nominal mounting holes', 4, len(holes), source)
        # Pair by spatial order; the expected centres come from the catalogue,
        # never from the recipe's configuration table.
        holes.sort(key=lambda h: (h['origin'][0], h['origin'][1]))
        expected_centres = [(x, y)
                            for x in ((float(spec['L'])-float(spec['C']))/2,
                                      (float(spec['L'])+float(spec['C']))/2)
                            for y in (-float(spec['B'])/2, float(spec['B'])/2)]
        for index, (x, y) in enumerate(expected_centres):
            hole = holes[index] if index < len(holes) else None
            rows.num(f'nominal_M hole {index+1}', float(spec['nominal_M']),
                     2*hole['radius'] if hole else None, .005, source)
            for axis, expected in enumerate((x, y)):
                rows.num(f'hole {index+1} centre {axis}', expected,
                         hole['origin'][axis] if hole else None, .005, source)
        for label, axis, a, b in [('B', 1, 0, 1), ('C', 0, 0, 2)]:
            actual = abs(holes[b]['origin'][axis]-holes[a]['origin'][axis]) if len(holes) == 4 else None
            rows.num(label, float(spec[label]), actual, .005, source)
    for key in ('H' ,'H1','N','W','B','B1','K2','G','nominal_M','tap_depth','T','H2','H3','C','L1','L','K1','C1','T1'):
        if not spec.get(key):
            continue
        if square and key in ('B', 'C', 'nominal_M'):
            continue
        if key in ('L', 'W', 'H', 'H1'):
            rows.num(key, float(spec[key]), measured.get(key), .005, source)
        else:
            declared_gap(rows, key, float(spec[key]), source, 'Not independently measured; incomplete envelope design')
    declared_gap(rows, 'block mass kg', float(spec['block_kg']), source, 'No catalogue density established; internal rolling system omitted')
    return rows

def check(part, design, out):
    result = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': 'Block'}}], out, 'crg-block')
    faces = result[1]['faces'] if isinstance(result[1], dict) else result[1][0]['faces']
    return evaluate(part, result[0], faces)
