"""Independent catalog feature checks. X=0 is the left end in the product-table section view.

Only printed fit dimensions pass/fail. Approximate shoulders and omitted internal
features are GAP rows. The checker never reads recipe parameters or reader tables.
"""
import math
from runtime.check import GAP, Rows, run_measure

TOL = .005
BODIES = ('Inner ring', 'Outer ring')


def circles(edges):
    """Closed coaxial edges in a section normal to X; measure opposite points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ('start', 'mid', 'end')]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        radii = [math.hypot(p[1], p[2]) for p in points]
        xs = [p[0] for p in points]
        if max(xs) - min(xs) > 1e-5 or max(radii) - min(radii) > 1e-5:
            continue
        if math.dist(points[0], points[1]) < 1e-5:
            continue
        out.append((xs[0], 2 * radii[0]))
    return out


def bounds(part):
    v = part.values
    # Shoulder diameters are appearance: no bounding-box PASS for the inner ring.
    return {'Inner ring': (0, v['B'], None), 'Outer ring': (0, v['B'], v['D'])}


def expected(part):
    v = part.values
    inner, outer = [], []
    for side, x, sign in (('left (x = 0)', 0, 1), ('right (x = B)', v['B'], -1)):
        inner += [(f'd bore at {side}', x + sign*v['r12'], v['d'], False),
                  (f'r1,2 (printed minimum) bore corner at {side}', x, v['d'] + 2*v['r12'], False),
                  (f'd1/d2 shoulder at {side}', x, v['shoulder_inner'], True)]
        outer += [(f'D outside at {side}', x + sign*v['r12'], v['D'], False),
                  (f'r1,2 (printed minimum) outside corner at {side}', x, v['D'] - 2*v['r12'], False),
                  (f'D1/D2 shoulder at {side}', x, v['shoulder_outer'], True)]
    return {'Inner ring': inner, 'Outer ring': outer}



def evaluate(part, measurement, edges):
    rows = Rows()
    src = f'{part.source} SKF catalog pp.{part.page}-{part.dim_page}'
    bodies = {b.get('name'): b for b in measurement.get('bodies', [])}
    closed = sorted(str(n) for n, b in bodies.items() if b.get('closed'))
    rows.eq('closed rings', ', '.join(sorted(BODIES)), ', '.join(closed), src)
    for body, (left, right, diameter) in bounds(part).items():
        box = bodies.get(body, {}).get('bbox', {})
        lo, hi = box.get('min'), box.get('max')
        rows.num(body + ': left axial end', left, lo[0] if lo else None, TOL, src)
        rows.num(body + ': right axial end', right, hi[0] if hi else None, TOL, src)
        if diameter is None:
            continue
        for i, axis in ((1, 'Y'), (2, 'Z')):
            rows.num(body + ': outside along ' + axis, diameter, hi[i] - lo[i] if lo and hi else None, TOL, src)
    for body, wanted in expected(part).items():
        found = circles(edges.get(body, []))
        for name, x, diameter, appearance in wanted:
            measured = min((d for at, d in found if abs(at - x) <= TOL), key=lambda d: abs(d - diameter), default=None)
            if appearance:
                rows.rows.append((GAP, body + ': ' + name, str(diameter), str(measured), '', src, 'SKF marks this shoulder approximate; never checked'))
            else:
                rows.num(body + ': ' + name, diameter, measured, TOL, src, f'circle at x = {x:g}')
    rows.rows.append((GAP, 'Internal geometry', 'not dimensioned', '-', '', src, 'Rolling elements, cage, seals and raceways omitted; appearance, approximate; never checked'))
    rows.rows.append((GAP, 'Corner shape', 'printed minimum', '-', '', src, 'Straight chamfers represent minimum dimensions; actual rounding and tolerance not checked'))
    return rows


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}}]
    commands += [{'command': 'model.edges', 'params': {'body': name}} for name in BODIES]
    result = run_measure(design, commands, out, 'dracbb-ball-bearing')
    edges = {name: (reply[0] if isinstance(reply, list) else reply).get('edges', []) for name, reply in zip(BODIES, result[1:])}
    return evaluate(part, result[0], edges)
