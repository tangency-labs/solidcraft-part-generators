"""Independent bronze fit checks from US449, without design-table access.

Shoulder thickness uses a face-to-face measurement. End details remain
declared gaps; this is not a complete catalog check.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .bronze import catalogue


def evaluate(code, measurement, faces, shoulder_distance=None):
    """Measure axial length and coaxial diameters, retaining printed fit bands."""
    spec = catalogue(code)
    source = spec['source'] + ' 2019 US p.' + spec['page']
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed bushing', 1,
            len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    bounds = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    low, high = bounds.get('min'), bounds.get('max')
    length = high[0] - low[0] if low and high else None

    def limits(nominal, prefix):
        return (nominal + float(spec[prefix + '_lower_mm']),
                nominal + float(spec[prefix + '_upper_mm']))

    def interval(label, band, actual):
        lo, hi = band
        rows.num(label, (lo + hi)/2, actual, (hi - lo)/2, source,
                 f'Printed limits {lo:g} to {hi:g} mm.')

    interval('L overall length', limits(float(spec['length_mm']), 'length'), length)
    axial = [c for c in hole_cylinders(faces)
             if abs(c['axis'][0]) > .999
             and math.hypot(c['origin'][1], c['origin'][2]) <= .005]
    radii = sorted({c['radius'] for c in axial})
    rows.at_least('concentric axial surface count', 2, len(radii), source)
    bore = 2*radii[0] if len(radii) >= 2 else None
    outer = 2*radii[1] if len(radii) >= 2 else None
    bore_band = limits(float(spec['bore_mm']), 'bore')
    outer_band = limits(float(spec['outer_mm']), 'outer')
    interval('d bore diameter', bore_band, bore)
    interval('D barrel diameter', outer_band, outer)
    wall = (outer - bore)/2 if bore is not None and outer is not None else None
    rows.num('N radial wall', (sum(outer_band) - sum(bore_band))/4, wall,
             (outer_band[1] - outer_band[0] + bore_band[1] - bore_band[0])/4,
             source, 'Reference wall interval propagated from printed diameter fits.')
    if spec['flange_d_mm']:
        flange = 2*radii[-1] if len(radii) >= 3 else None
        rows.num('H flange diameter', float(spec['flange_d_mm']), flange, 0, source,
                 'Printed nominal H; no tolerance stated. Exact nominal check, not a fit guarantee.')
        interval('t flange thickness', limits(float(spec['flange_t_mm']), 'flange_t'),
                 shoulder_distance)
    # These labels appear in the section views, not in the size table. Keep
    # every omitted feature visible instead of silently passing an envelope.
    details = [
        ('bore end rounds (2)', 'R0.5 to R2 mm'),
        ('inlet guide angle', '15 deg'),
        ('inlet guide axial length', '1 to 2.5 mm'),
    ]
    if spec['type'] == 'SHFZ':
        details += [('flange outer chamfers (2)', 'C0.3 to C0.5 mm'),
                    ('shoulder root round', 'R0.3 to R0.5 mm')]
    else:
        details += [('outside end chamfer', 'C0.3 to C0.5 mm')]
    for label, printed in details:
        rows.rows.append((GAP, label, printed, '-', '', source,
                          'Printed section-view dimension; end treatment not modeled.'))
    return rows


def check(part, design, out):
    code = part if isinstance(part, str) else part.code
    spec = catalogue(code)
    commands = [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': code}},
    ]
    if spec['flange_d_mm']:
        # Pick the exposed annulus between barrel and shoulder perimeters.
        # The rear shoulder face exists at the mid-band t used by the design.
        radius = (float(spec['outer_mm']) + float(spec['outer_upper_mm'])
                  + float(spec['flange_d_mm']))/4
        thickness = float(spec['flange_t_mm']) + (
            float(spec['flange_t_lower_mm']) + float(spec['flange_t_upper_mm']))/2
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': code, 'point': [0, radius, 0]},
            {'type': 'face', 'body': code, 'point': [thickness, radius, 0]},
        ]}})
    result = run_measure(design, commands, out, 'ofb-bronze')
    face_result = result[1]
    if isinstance(face_result, list):
        face_result = face_result[0]
    shoulder_distance = result[2].get('distance_mm') if len(result) > 2 else None
    return evaluate(code, result[0], face_result['faces'], shoulder_distance)
