"""Independent feature checks against the catalog's printed letters.

Axis X, first face x=0. Roller envelope diameters have no printed axial boundary. No expected
value is read from a recipe or a code reader table. Appearance rows never PASS.
"""
import math
from runtime.check import Rows, run_measure

TOL = .005


def circles(edges):
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ('start', 'mid', 'end')]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        xs = [p[0] for p in points]
        radii = [math.hypot(p[1], p[2]) for p in points]
        if max(xs) - min(xs) > 1e-5 or max(radii) - min(radii) > 1e-5:
            continue
        if math.dist(points[0], points[1]) < 1e-5:
            continue
        found = (xs[0], 2 * radii[0])
        if all(math.dist(found, other) > 1e-4 for other in out):
            out.append(found)
    return out


def expected(part):
    """(name, axial position or None, diameter); None measures a roller envelope anywhere along the part."""
    v = part.values
    b, d, D, r = v['C'], v['Fw'], v['D'], v['r']
    points = [('Fw roller envelope diameter', None, d)]
    for side, x, direction in [('first', 0, 1), ('last', b, -1)]:
        points += [(f'D outside, {side} end of chamfer', x+direction*r, D),
                   (f'r (printed minimum) cup outside corner, {side} face', x, D-2*r)]
    return {'Main': points}


def evaluate(part, measurement, edges):
    rows = Rows()
    src = f'{part.source} SKF catalog pp.{part.page}, {part.dim_page}'
    width_name = {'HK': 'C', 'K': 'U', 'AXK': 'Dw', 'AS': '1 mm thickness'}.get(part.kind, 'B')
    wanted = expected(part)
    bodies = {b.get('name'): b for b in measurement.get('bodies', [])}
    closed = sorted(str(n) for n, b in bodies.items() if b.get('closed'))
    rows.eq('closed bodies', ', '.join(sorted(wanted)), ', '.join(closed), src)
    boxes = [b['bbox'] for b in bodies.values() if b.get('bbox')]
    if boxes:
        low = [min(b['min'][i] for b in boxes) for i in range(3)]
        high = [max(b['max'][i] for b in boxes) for i in range(3)]
        rows.num('Assembly first face x=0', 0, low[0], TOL, src)
        rows.num('Assembly ' + width_name + ' overall width', part.values['B'], high[0]-low[0], TOL, src)
        for axis, label in [(1, 'Y'), (2, 'Z')]:
            rows.num('Assembly outside envelope ' + label, part.values['D'], high[axis]-low[axis], TOL, src)
    else:
        rows.eq('Assembly measured envelope present', True, False, src)
    for body, points in wanted.items():
        box = bodies.get(body, {}).get('bbox')
        if not points:
            continue
        if box:
            rows.num(body + ': first face x=0', 0, box['min'][0], TOL, src)
            rows.num(body + ': ' + width_name + ' at last face', part.values['B'], box['max'][0], TOL, src)
            diameter = part.values['d1'] if body == 'Inner ring' else part.values['D']
            for axis, label in [(1, 'Y'), (2, 'Z')]:
                rows.num(body + ': radial envelope ' + label, diameter,
                         box['max'][axis]-box['min'][axis], TOL, src)
                rows.num(body + ': centered on axis ' + label, 0,
                         (box['max'][axis]+box['min'][axis])/2, TOL, src)
        else:
            rows.eq(body + ': measured envelope present', True, False, src)
        got = circles(edges.get(body, []))
        for name, x, diameter in points:
            found = min((d for at, d in got if (x is None and -TOL <= at <= part.values['B']+TOL)
                         or (x is not None and abs(at - x) <= TOL)),
                        key=lambda d: abs(d - diameter), default=None)
            note = 'roller envelope; axial position is not printed' if x is None else f'circle at x={x:g}'
            rows.num(body + ': ' + name, diameter, found, TOL, src, note)
        rows.rows.append(('GAP', body + ': extra profile circles', 'not printed', '-', '', src,
                          'The catalog does not specify a complete profile-circle inventory; never checked.'))
    rows.rows.append(('GAP', 'End-face openings', 'not printed', '-', '', src,
                      'Roller envelope diameters do not specify end-face openings; cup lips and cage end profiles are not dimensioned.'))
    rows.rows.append(('GAP', 'Appearance and omitted details', 'not printed', '-', '', src, 'Cup lips, needles, cage, seals, raceways and lubrication holes; annular appearance only. Straight chamfers at the printed minimum; actual corner shape, size and tolerance are not checked.'))
    return rows


def check(part, design, out):
    names = list(expected(part))
    commands = [{'command': 'inspect.measure', 'params': {}}]
    commands += [{'command': 'model.edges', 'params': {'body': name}} for name in names]
    result = run_measure(design, commands, out, 'hk-needle-bearing')
    edges = {name: (reply[0] if isinstance(reply, list) else reply).get('edges', [])
             for name, reply in zip(names, result[1:])}
    return evaluate(part, result[0], edges)
