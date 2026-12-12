"""Measure the inserted stock independently of the design tables."""
from math import pi, acos, sqrt
from runtime.check import Rows, run_measure
from .shaft import TYPES, FLATS, DEPTHS


def evaluate(part, measurement, flat_width=None, flat_depth=None, second_depth=None):
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed shaft', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, 'S202 p.202')
    body = bodies[0] if bodies else {}
    bounds = body.get('bbox', {})
    lo, hi = bounds.get('min', [None]*3), bounds.get('max', [None]*3)
    spans = [None if a is None or b is None else b-a for a,b in zip(lo,hi)]
    spec = part.spec
    tolerance = TYPES[part.part_type]['tolerance']
    lower, upper = [float(spec[tolerance+'_'+s]) for s in ('lower','upper')]
    diameter = float(part.size)
    for label, actual in zip(('Y diameter', 'Z diameter'), spans[1:]):
        # Nominal geometry is a modelling convention; the manufactured tolerance
        # is retained independently rather than shifting the model to its midpoint.
        expected = diameter
        if label == 'Z diameter' and part.flat_length == part.length and part.flat_start == 0:
            expected -= float(DEPTHS[part.size]['depth'])
        rows.num(label, expected, actual, .002, 'S202 p.202',
                 f'Manufactured {tolerance} bounds {lower:g} to {upper:g} mm; nominal model')
    # These are derived checks of the declared cylindrical stock, not printed
    # volume or mass claims. No density is assumed.
    volume = pi * diameter**2 * part.length / 4
    if part.flat_at is not None:
        flat = FLATS[part.size]
        width, axial = float(flat['width']), float(flat['flat_length'])
        radius, half = diameter/2, width/2
        # Exact circular segment removed on each side by the two planar cuts.
        segment = radius**2 * acos(half/radius) - half*sqrt(radius**2-half**2)
        volume -= 2*segment*axial
        rows.num('SC wrench width W', width, flat_width, .002, 'S203 p.203 wrench flats table')
        actual_volume = body.get('volume_mm3')
        inferred = None if actual_volume is None else (pi*radius**2*part.length-actual_volume)/(2*segment)
        rows.num('SC axial length l1 (from removed volume)', axial, inferred, .002,
                 'S203 p.203 wrench flats table', 'Two circular segments; W separately measured between planar faces.')
        rows.rows.append(('GAP', 'SC axial position', f'{part.flat_at:g}', '-', '',
                          'S203 p.203', 'DECLARED GAP: Axial position probe not implemented; volume alone cannot establish position.'))
    if part.flat_length is not None:
        radius = diameter/2
        depth = float(DEPTHS[part.size]['depth'])
        chord = radius-depth
        segment = radius**2*acos(chord/radius)-chord*sqrt(radius**2-chord**2)
        count = 2 if part.flat_end is not None else 1
        volume -= count*segment*part.flat_length
        prefix = 'WFC' if part.flat_end is not None else 'FC'
        rows.num(prefix + ' depth h', depth, flat_depth, .002, 'S203 p.203 set screw flat table')
        measured_volume = body.get('volume_mm3')
        inferred = None if measured_volume is None else (pi*radius**2*part.length-measured_volume)/(count*segment)
        length_label = 'WFC mean axial length (from total removed volume)' if count == 2 else 'FC axial length (from removed volume)'
        rows.num(length_label, part.flat_length, inferred, .002,
                 'S203 p.203', 'Depth independently measured between flat and opposite cylindrical tangent.')
        if part.flat_end is not None:
            for location in ('left', 'right'):
                rows.rows.append(('GAP', 'WFC ' + location + ' individual length', str(part.flat_length), '-', '',
                                  'S203 p.203', 'DECLARED GAP: total removed volume establishes only combined length.'))
            rows.num('WFC second depth h', depth, second_depth, .002, 'S203 p.203 set screw flat table')
            rows.rows.append(('GAP', 'WFC position E', str(part.flat_end), '-', '',
                              'S203 p.203', 'DECLARED GAP: axial position probe not implemented.'))
            rows.rows.append(('GAP', 'WFC relative orientation', 'random', '-', '',
                              'S203 p.203', 'DECLARED GAP: coplanar depiction is appearance only.'))
        rows.rows.append(('GAP', prefix + ' position A' , str(part.flat_start), '-', '',
                          'S203 p.203', 'DECLARED GAP: axial position probe not implemented.'))
    rows.num('nominal shaft volume' , volume, body.get('volume_mm3'),
             volume * 1e-6, 'Derived from D and L, S202 p.202',
             'Numerical integration allowance 1 ppm; end chamfers explicitly omitted.')
    for axis, expected in enumerate((0, -diameter/2, -diameter/2)):
        rows.num('stock datum ' + 'XYZ'[axis], expected, lo[axis], .002,
                 'Recipe convention: start face X=0, centre Y=Z=0')
    # A nominal model does not demonstrate a manufactured tolerance interval.
    # Preserve both printed limits as omissions rather than reporting a pass.
    for label, deviation in (('lower', lower), ('upper', upper)):
        rows.gap('D ' + tolerance + ' ' + label + ' limit', diameter + deviation,
                 spans[1], 'S202 p.202',
                 'Nominal diameter only; manufactured diameter tolerance is not modelled.')
    if part.precision:
        band = .03 if part.length < 200 else .05 if part.length < 500 else .1
        rows.num('L (LKC)', part.length, spans[0], band, 'S203 p.203')
    else:
        rows.num('L nominal geometry', part.length, spans[0], .002, 'S202 p.202')
        rows.gap('general L tolerance', part.length, spans[0], 'S202 p.202 referring to p.198',
                 'General tolerance page is outside the supplied source set.')
    # C is a maximum, not a unique dimension. The omission is explicit.
    rows.gap('end chamfer C maximum', float(spec['c_max']), 0 if bodies else None, 'S202 p.202',
             'Chamfer geometry is not modelled; only an upper bound is printed.')
    return rows


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}}]
    if part.flat_at is not None:
        flat = FLATS[part.size]
        x = part.flat_at + float(flat['flat_length'])/2
        half = float(flat['width'])/2
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': part.code, 'point': [x, 0, z]}
            for z in (-half, half)]}})
    if part.flat_length is not None:
        x = part.flat_start + part.flat_length/2
        diameter = float(part.size)
        depth = float(DEPTHS[part.size]['depth'])
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': part.code, 'point': [x, 0, z]}
            for z in (-diameter/2, diameter/2-depth)]}})
        if part.flat_end is not None:
            x = part.length-part.flat_end-part.flat_length/2
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                {'type': 'face', 'body': part.code, 'point': [x, 0, z]}
                for z in (-diameter/2, diameter/2-depth)]}})
    result = run_measure(design, commands, out, 'shaft-stock')
    width = result[1].get('distance_mm') if len(result) > 1 else None
    depth = None
    if part.flat_length is not None and width is not None:
        depth = float(part.size)-width
    second = None
    if part.flat_end is not None and len(result) > 2:
        distance = result[2].get('distance_mm')
        if distance is not None:
            second = float(part.size)-distance
    return evaluate(part, result[0], width, depth, second)
