"""Independent feature checks against the catalog's printed letters.

Axis X, first face x=0. Circle positions name each end explicitly. No expected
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
    """(name, axial position, diameter) per body, from the source letter list."""
    v = part.values
    b, d, D, r = v['B'], v['d'], v['D'], v['r']
    inner, outer = [], []
    for side, x, direction in [('first', 0, 1), ('last', b, -1)]:
        inner += [(f'd bore, {side} end of chamfer', x+direction*r, d),
                  (f'r (printed minimum) bore corner, {side} face', x, d+2*r)]
        outer += [(f'D outside, {side} end of chamfer', x+direction*r, D),
                  (f'r (printed minimum) outside corner, {side} face', x, D-2*r)]
    return {'Inner ring': inner, 'Outer ring': outer, 'Balls and cage': []}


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
            for axis, label in [(1, 'Y'), (2, 'Z')]:
                if body != 'Inner ring':
                    rows.num(body + ': radial envelope ' + label, part.values['D'],
                             box['max'][axis]-box['min'][axis], TOL, src)
                rows.num(body + ': centered on axis ' + label, 0,
                         (box['max'][axis]+box['min'][axis])/2, TOL, src)
        else:
            rows.eq(body + ': measured envelope present', True, False, src)
        got = circles(edges.get(body, []))
        for name, x, diameter in points:
            found = min((d for at, d in got if abs(at - x) <= TOL),
                        key=lambda d: abs(d - diameter), default=None)
            rows.num(body + ': ' + name, diameter, found, TOL, src, f'circle at x={x:g}')
        rows.rows.append(('GAP', body + ': extra profile circles', 'not printed', '-', '', src,
                          'The catalog does not specify a complete profile-circle inventory; never checked.'))
    for letter, body in (('d1', 'Inner ring'), ('D1', 'Outer ring')):
        rows.rows.append(('GAP', body + ': ' + letter + ' shoulder diameter',
                          str(part.values[letter]), '-', '', src,
                          'Printed approximately equal (pp.335, 337); appearance only, never checked.'))
    rows.rows.append(('GAP', 'Appearance and omitted details', 'not printed', '-', '', src, 'Balls, cage, raceways and rolling-set inset are appearance only; straight chamfers at the printed minimum; actual corner shape, size and tolerance are not checked.'))
    return rows


def check(part, design, out):
    names = list(expected(part))
    commands = [{'command': 'inspect.measure', 'params': {}}]
    commands += [{'command': 'model.edges', 'params': {'body': name}} for name in names]
    result = run_measure(design, commands, out, 'drdgbb-ball-bearing')
    edges = {name: (reply[0] if isinstance(reply, list) else reply).get('edges', [])
             for name, reply in zip(names, result[1:])}
    return evaluate(part, result[0], edges)
