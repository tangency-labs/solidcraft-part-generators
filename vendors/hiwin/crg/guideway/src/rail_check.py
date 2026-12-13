"""Independent rail measurement requirements; not an insertion implementation."""
from runtime.check import Rows, hole_cylinders
from .guideway import RAILS, standard_rail_layout
from .check import declared_gap


def evaluate(request, measurement, faces=(), counterbore_depths=()):
    """Check a bare rail at X=0..L, Y=+-WR/2, Z=0..HR.

    Counterbore depths must be measured from top material to the annular
    shoulder, in increasing X order. Cylinder origins cannot measure depth:
    their location along the axis is arbitrary in the geometry kernel.
    Cover-strip height HC remains a GAP; this probe checks bare rails only.
    """
    if request.kind != 'rail':
        raise ValueError('p.173: bare-rail measurements require a rail code')
    layout = standard_rail_layout(request)
    spec = RAILS[request.size]
    src = f"{spec['source']}, G99TE24-2410 (2024), printed p.{spec['page']}"
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.true('one closed rail', len(bodies) == 1 and bodies[0].get('closed') is True, src)
    bounds = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    lo, hi = bounds.get('min'), bounds.get('max')
    width, height = float(spec['WR']), float(spec['HR'])
    for axis, label, low, high in ((0, 'L', 0., layout.length),
                                   (1, 'WR', -width/2, width/2),
                                   (2, 'HR', 0., height)):
        rows.num(label, high-low, hi[axis]-lo[axis] if lo and hi else None, .005, src)
        rows.num(label+' minimum datum', low, lo[axis] if lo else None, .005, src)
        rows.num(label+' maximum datum', high, hi[axis] if hi else None, .005, src)
    holes = hole_cylinders(faces)
    # Do not discard extra or incorrectly oriented cylinders.
    rows.eq('rail cylindrical walls', 2*len(layout.centers), len(holes), src)
    for label in ('d', 'D'):
        expected_radius = float(spec[label])/2
        group = sorted((hole for hole in holes
                        if abs(hole['radius']-expected_radius) <= .005),
                       key=lambda hole: hole['origin'][0])
        rows.eq(label+' wall count', len(layout.centers), len(group), src)
        for index, x in enumerate(layout.centers):
            hole = group[index] if index < len(group) else None
            rows.num(f'{label} {index+1}', 2*expected_radius,
                     2*hole['radius'] if hole else None, .005, src)
            for axis, expected in ((0, x), (1, 0.)):
                rows.num(f'{label} {index+1} center {axis}', expected,
                         hole['origin'][axis] if hole else None, .005, src)
                direction = hole['axis'] if hole else None
                drift = (height*direction[axis]/abs(direction[2])
                         if direction and abs(direction[2]) > 1e-12 else None)
                rows.num(f'{label} {index+1} axis drift {axis}', 0., drift, .005, src)
        for index in range(len(layout.centers)-1):
            actual = (group[index+1]['origin'][0]-group[index]['origin'][0]
                      if len(group) == len(layout.centers) else None)
            rows.num(f'{label} P {index+1}', layout.pitch, actual, .005, src)
        for side, index, bound in (('start', 0, lo), ('end', -1, hi)):
            actual = (abs(group[index]['origin'][0]-bound[0])
                      if bound and len(group) == len(layout.centers) else None)
            rows.num(f'{label} E {side}', layout.end, actual, .005, src)
    rows.eq('counterbore depth measurements', len(layout.centers), len(counterbore_depths), src)
    for index in range(len(layout.centers)):
        rows.num(f'h {index+1}', float(spec['h']),
                 counterbore_depths[index] if index < len(counterbore_depths) else None,
                 .005, src)
    declared_gap(rows, 'HC', float(spec['HC']), src,
                 'Cover strip is not modeled; bare rail HR cannot measure HC')
    declared_gap(rows, 'rail mass kg/m', float(spec['rail_kg_m']), src,
                 'No stated, cited material density; raceway profile not modeled')
    return rows
