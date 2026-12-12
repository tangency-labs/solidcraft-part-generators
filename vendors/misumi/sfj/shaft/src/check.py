"""Measure the inserted stock independently of the design tables."""
from math import pi
from runtime.check import Rows, run_measure
from .shaft import TYPES


def evaluate(part, measurement):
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
        rows.num(label, diameter, actual, .002, 'S202 p.202',
                 f'Manufactured {tolerance} bounds {lower:g} to {upper:g} mm; nominal model')
    # These are derived checks of the declared cylindrical stock, not printed
    # volume or mass claims. No density is assumed.
    volume = pi * diameter**2 * part.length / 4
    rows.num('nominal cylindrical stock volume', volume, body.get('volume_mm3'),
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
    result = run_measure(design, [{'command': 'inspect.measure', 'params': {}}], out, 'shaft-stock')
    return evaluate(part, result[0])
