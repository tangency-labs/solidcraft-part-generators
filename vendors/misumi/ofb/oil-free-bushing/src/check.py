"""Independent checks for the nominal straight envelope, not design tables.

This is not yet a complete catalog checker: end treatments and fits need
independent transcription and corresponding geometry before registration.
"""
from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .straight import catalogue


def evaluate(code, measurement, faces):
    spec = catalogue(code)
    source = spec['source'] + ' 2019 US p.' + spec['page']
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed bushing', 1,
            len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    body = bodies[0] if len(bodies) == 1 else {}
    bounds = body.get('bbox', {})
    low, high = bounds.get('min'), bounds.get('max')
    spans = [b-a for a, b in zip(low, high)] if low and high else [None]*3
    rows.num('L overall length', float(spec['length_mm']), spans[0], .005, source)
    for axis in (1, 2):
        rows.num('D outside diameter axis ' + str(axis), float(spec['outer_mm']),
                 spans[axis], .005, source)
    cylinders = [c for c in hole_cylinders(faces) if abs(c['axis'][0]) > .999]
    rows.eq('two axial cylindrical surfaces', 2, len(cylinders), source)
    for index, cylinder in enumerate(cylinders):
        for axis in (1, 2):
            rows.num('cylinder ' + str(index) + ' center axis ' + str(axis), 0,
                     cylinder['origin'][axis], .005, source)
    bore = float(spec['bore_mm'])
    # Select the smaller coaxial surface: the outer cylinder is also returned
    # by model.faces. A missing bore must fail rather than use a design value.
    radii = sorted({c['radius'] for c in cylinders})
    actual_bore = 2*radii[0] if len(radii) >= 2 else None
    rows.num('d bore diameter', bore, actual_bore, .005, source)
    wall = None if actual_bore is None or spans[1] is None else (spans[1]-actual_bore)/2
    rows.num('N radial wall', float(spec['wall_mm']), wall, .005, source)
    # Rows.gap treats a missing measurement as FAIL. These declared omissions
    # have no honest measurement, so emit explicit GAP tuples without inventing one.
    rows.rows.append((GAP, 'guide and end treatments', 'printed ranges', '-', '', source,
                      'Not modeled; nominal envelope does not establish end-treatment compliance.'))
    rows.rows.append((GAP, 'fit deviations and surface roughness', 'F7/m6 and printed finish',
                      '-', '', source,
                      'Fit limits not yet independently transcribed; manufacturing finish is not geometry.'))
    # No density is assumed: these pages do not supply an independent mass.
    return rows


def check(part, design, out):
    code = part if isinstance(part, str) else part.code
    result = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': code}},
    ], out, 'ofb-straight')
    face_result = result[1]
    if isinstance(face_result, list):
        face_result = face_result[0]
    return evaluate(code, result[0], face_result['faces'])
