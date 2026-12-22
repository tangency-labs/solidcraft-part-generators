"""Independent checks for the straight envelope and printed fit limits, not design tables.

Printed end treatments use independent edge measurements.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .straight import catalogue
from .end_details import details


def evaluate(code, measurement, faces, edges=()):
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
    def fitted(label, dimension, prefix, actual):
        nominal = float(spec[dimension])
        lo = nominal + float(spec[prefix + '_lower_mm'])
        hi = nominal + float(spec[prefix + '_upper_mm'])
        rows.num(label, (lo + hi)/2, actual, (hi - lo)/2, source,
                 f'Printed limits {lo:g} to {hi:g} mm; no nominal-size allowance.')
    fitted('L overall length', 'length_mm', 'length', spans[0])
    for axis in (1, 2):
        fitted('D outside diameter axis ' + str(axis), 'outer_mm', 'outer', spans[axis])
    cylinders = [c for c in hole_cylinders(faces)
                 if abs(c['axis'][0]) > .999
                 and math.hypot(c['origin'][1], c['origin'][2]) <= .005]
    rows.at_least('two concentric axial cylindrical surfaces', 2,
                  len({c['radius'] for c in cylinders}), source)
    for index, cylinder in enumerate(cylinders):
        for axis in (1, 2):
            rows.num('cylinder ' + str(index) + ' center axis ' + str(axis), 0,
                     cylinder['origin'][axis], .005, source)
    bore = float(spec['bore_mm'])
    # Select the smaller coaxial surface: the outer cylinder is also returned
    # by model.faces. A missing bore must fail rather than use a design value.
    radii = sorted({c['radius'] for c in cylinders})
    actual_bore = 2*radii[0] if len(radii) >= 2 else None
    fitted('d bore diameter', 'bore_mm', 'bore', actual_bore)
    actual_outer = 2*radii[-1] if len(radii) >= 2 else None
    fitted('D cylindrical outside diameter', 'outer_mm', 'outer', actual_outer)
    wall = None if actual_bore is None or actual_outer is None else (actual_outer-actual_bore)/2
    wall_low = (float(spec['outer_mm']) + float(spec['outer_lower_mm'])
                - bore - float(spec['bore_upper_mm']))/2
    wall_high = (float(spec['outer_mm']) + float(spec['outer_upper_mm'])
                 - bore - float(spec['bore_lower_mm']))/2
    rows.num('N radial wall', (wall_low + wall_high)/2, wall,
             (wall_high - wall_low)/2, source,
             'Nominal N with interval propagated from printed d F7 and D m6 limits.')
    if spec['type'] == 'MPBZU':
        guide = [r for r in radii if bore/2 + .05 < r < float(spec['outer_mm'])/2]
        rows.num('inlet guide diameter deviation from nominal D', -.04,
                 2*guide[0]-float(spec['outer_mm']) if len(guide) == 1 else None,
                 .01, 'S443 2019 US p.443',
                 'Measured coaxial guide cylinder; axial depth is appearance, approximate.')
        ends = [f['centroid'][0] for f in faces if f.get('cylinder') and f.get('centroid')
                and abs(f['cylinder']['axis'][0]) > .999
                and bore/2 + .05 < f['cylinder']['radius'] < float(spec['outer_mm'])/2]
        rows.true('inlet guide on the right end as drawn, not on the left',
                  bool(ends) and bool(low) and min(ends) > (low[0]+high[0])/2, 'S443 2019 US p.443',
                  'The middle of the guide cylinder lies beyond the middle of the bushing.')
    from .end_measure_straight import measure_ends
    measure_ends(rows, spec, edges, actual_bore, actual_outer, spans[0])
    if spec['type'] == 'MPBZU':
        rows.rows.append((GAP, 'inlet guide axial depth', 'not printed', '-', '', source,
                          'No axial depth is printed.'))
    rows.rows.append((GAP, 'surface roughness', 'printed finish',
                      '-', '', source,
                      'Manufacturing finish is not geometry; no surface texture measurement is available.'))
    # No density is assumed: these pages do not supply an independent mass.
    return rows


def check(part, design, out, *, measure=None):
    code = part if isinstance(part, str) else part.code
    result = (measure or run_measure)(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': code}},
        {'command': 'model.edges', 'params': {'body': code}},
    ], out, 'ofb-straight')
    face_result = result[1]
    if isinstance(face_result, list):
        face_result = face_result[0]
    edge_result = result[2][0] if isinstance(result[2], list) else result[2]
    return evaluate(code, result[0], face_result['faces'], edge_result.get('edges', []))
