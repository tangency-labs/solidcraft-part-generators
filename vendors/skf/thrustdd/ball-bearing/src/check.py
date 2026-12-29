"""Thrust washer fit measurements, independently read from the printed table.

Housing washer thickness, center washer location and outside diameter are
scaled appearance. No absolute location of a drawn-only face passes a check.
"""
from runtime.check import GAP, Rows, run_measure
import math

TOL = .005
BODIES = ('Shaft washer', 'Left housing washer', 'Right housing washer')


def circles(edges):
    out = []
    for edge in edges:
        p = [edge.get(k) for k in ('start', 'mid', 'end')]
        if not all(isinstance(v, (list, tuple)) and len(v) == 3 for v in p):
            continue
        xs = [v[0] for v in p]
        radii = [math.hypot(v[1], v[2]) for v in p]
        if max(xs)-min(xs) < 1e-5 and max(radii)-min(radii) < 1e-5 and math.dist(p[0], p[1]) > 1e-5:
            out.append((xs[0], 2*radii[0]))
    return out


def circle(rows, label, found, x, diameter, src):
    got = min((d for at, d in found if abs(at-x) <= TOL), key=lambda d: abs(d-diameter), default=None)
    rows.num(label, diameter, got, TOL, src, f'circle at x = {x:g}')


def evaluate(part, measurement, edges):
    rows, v = Rows(), part.values
    src = f'{part.source} SKF catalog pp.{part.page}-{part.dim_page}'
    bodies = {b.get('name'): b for b in measurement.get('bodies', [])}
    rows.eq('closed washers', ', '.join(sorted(BODIES)), ', '.join(sorted(str(n) for n, b in bodies.items() if b.get('closed'))), src)
    boxes = [b['bbox'] for b in bodies.values() if b.get('bbox')]
    low = min(b['min'][0] for b in boxes) if boxes else None
    high = max(b['max'][0] for b in boxes) if boxes else None
    rows.num('H, outside housing face to outside housing face', v['H'], high-low if low is not None else None, TOL, src)
    rows.num('Left outside housing face at origin', 0, low, TOL, src)
    for name in BODIES:
        box = bodies.get(name, {}).get('bbox', {})
        lo, hi = box.get('min'), box.get('max')
        found = circles(edges.get(name, []))
        if name == 'Shaft washer':
            rows.num('B, shaft washer thickness', v['B'], hi[0]-lo[0] if lo and hi else None, TOL, src)
            radius, diameter = v['r34'], v['d']
        else:
            for axis in (1, 2):
                rows.num(name + f': D along axis {axis}', v['D'], hi[axis]-lo[axis] if lo and hi else None, TOL, src)
            radius, diameter = v['r12'], v['D']
        # Locate the printed chamfer within this washer, relative to its actual ends.
        # This does not turn an unprinted washer thickness or position into a PASS.
        if lo and hi:
            for side, x, sign in (('left', lo[0], 1), ('right', hi[0], -1)):
                corner = diameter + (2*radius if name == 'Shaft washer' else -2*radius)
                circle(rows, name + ': ' + ('d bore' if name == 'Shaft washer' else 'D outside') + ' at ' + side, found, x+sign*radius, diameter, src)
                circle(rows, name + ': ' + ('r3,4 (printed minimum) bore corner' if name == 'Shaft washer' else 'r1,2 (printed minimum) outside corner') + ' at ' + side, found, x, corner, src)
    for label, why in (
        ('D1 housing washer bore', 'Catalog approximation; never checked'),
        ('Housing washer thickness', 'Scaled from section against H and B, rounded down to 0.1 mm; never checked'),
        ('Shaft washer outside', 'Scaled against D only (same drawing line), rounded down to 0.1 mm; never checked'),
        ('Shaft washer axial location', 'Symmetric placement from drawing, not a printed dimension; never checked'),
        ('Internal geometry', 'Balls, cages and raceways omitted; appearance, approximate; never checked'),
        ('Housing bore corner', 'Our choice, not a printed dimension; never checked'),
        ('Corner shape', 'Straight chamfers at printed minima; actual rounding and tolerances not checked')):
        rows.rows.append((GAP, label, '-', '-', '', src, why))
    return rows


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}}]
    commands += [{'command': 'model.edges', 'params': {'body': n}} for n in BODIES]
    result = run_measure(design, commands, out, 'thrustdd-ball-bearing')
    edges = {n: (r[0] if isinstance(r, list) else r).get('edges', []) for n, r in zip(BODIES, result[1:])}
    return evaluate(part, result[0], edges)
