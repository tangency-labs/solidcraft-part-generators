"""End stations recovered from exact three-point model edges, without design tables."""
import math


def axial_circles(edges):
    """Return (axial station, radius) for circles centered on the X axis."""
    circles = set()
    for edge in edges:
        points = [edge.get(k) for k in ('start', 'mid', 'end')]
        if any(p is None for p in points):
            continue
        a, b, c = points
        if max(p[0] for p in points) - min(p[0] for p in points) > 1e-6:
            continue
        if math.dist(a, c) < 1e-9:
            # A full circle is one edge: start and end coincide, mid is opposite.
            if math.hypot(a[1]+b[1], a[2]+b[2])/2 <= .005 and math.dist(a, b) > 1e-6:
                circles.add((a[0], math.dist(a, b)/2))
            continue
        # Circumcenter in the YZ plane; do not assume a centered circle.
        u, v = b[1]-a[1], b[2]-a[2]
        s, t = c[1]-a[1], c[2]-a[2]
        det = 2*(u*t-v*s)
        if abs(det) < 1e-12:
            continue
        y = a[1] + ((u*u+v*v)*t-(s*s+t*t)*v)/det
        z = a[2] + (u*(s*s+t*t)-s*(u*u+v*v))/det
        if math.hypot(y, z) > .005:
            continue
        circles.add((a[0], math.hypot(a[1]-y, a[2]-z)))
    return sorted(circles)


def bronze_straight(rows, spec, edges, bore, outer, length):
    """Measure both quarter-round tangent stations, left chamfer and right guide."""
    from .end_details import details
    circles = axial_circles(edges)
    bands = {d['dimension']: d for d in details(spec['type'])}
    source = 'S449 2019 US p.449'

    def check(label, actual, suffix='', unit=None):
        d = bands[label]
        lo, hi = float(d['lower']), float(d['upper'])
        rows.num(label+suffix, (lo+hi)/2, actual, max((hi-lo)/2, .005), source,
                 'Measured from end-specific tangent circles.' if unit is None else unit)

    def at(x):
        return [r for station, r in circles if abs(station-x) < .005]

    def along(radius):
        return [x for x, r in circles if abs(r-radius) < .005]

    if None in (bore, outer, length):
        bore_stations = outer_stations = []
        left = right = []
    else:
        bore_stations, outer_stations = along(bore/2), along(outer/2)
        left, right = at(0), at(length)
    for side, values, stations in [(' left', left, bore_stations),
                                   (' right', right, bore_stations)]:
        r = min(values)-bore/2 if values else None
        x = (min(stations) if side == ' left' else length-max(stations)) if stations else None
        check('bore end rounds (2)', r, side+' radial')
        check('bore end rounds (2)', x, side+' axial')
        rows.num('quarter round tangent agreement'+side, 0,
                 r-x if r is not None and x is not None else None, .005, source)
    c = outer/2-max(left) if left else None
    cx = min(outer_stations) if outer_stations else None
    check('outside end chamfer', c, ' radial')
    check('outside end chamfer', cx, ' axial')
    rows.num('outside chamfer angle', 45,
             math.degrees(math.atan2(c, cx)) if c is not None and cx else None, .005, source)
    axial = length-max(outer_stations) if outer_stations else None
    radial = outer/2-max(right) if right else None
    check('inlet guide axial length', axial)
    check('inlet guide angle', math.degrees(math.atan2(radial, axial))
          if radial is not None and axial else None)
