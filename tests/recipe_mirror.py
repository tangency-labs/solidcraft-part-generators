"""Which designs differ from their own mirror image, and by which feature. Offline: the recipe is evaluated point by point, no CAD is built.

    python3 tests/recipe_mirror.py [design ...]        # one line per design and plane

For real ordering codes (codes.txt, read by the design's own code reader) every active feature of the recipe is sampled just inside and
just outside its faces. A point whose mirror image holds other material than the point itself is a difference, and it is counted for the
feature that made it: the later one of the two that decided the point and its image. Threads are left out (a helix is appearance here);
the bores under them count. The planes are named by what they swap: `y` left and right, `x` the two ends, `z` top and bottom, each
through the middle of the body that fits best.
"""
import bisect
import json
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
FUNCTIONS = {name: getattr(math, name) for name in ('sin', 'cos', 'tan', 'asin', 'acos', 'atan', 'atan2', 'sqrt', 'floor', 'ceil', 'pi')}
FUNCTIONS.update(abs=abs, min=min, max=max, round=round, mm=1.0, deg=math.pi / 180, choose=lambda test, a, b: a if test else b,
                 ge=lambda a, b: a >= b - 1e-9, gt=lambda a, b: a > b + 1e-9, le=lambda a, b: a <= b + 1e-9,
                 lt=lambda a, b: a < b - 1e-9, eq=lambda a, b: abs(a - b) < 1e-9, true=True, false=False)
AXES = {'X': (1, 0, 0), 'Y': (0, 1, 0), 'Z': (0, 0, 1)}
PLANES = {'XY': ((1, 0, 0), (0, 1, 0), (0, 0, 1)), 'YZ': ((0, 1, 0), (0, 0, 1), (1, 0, 0)), 'XZ': ((1, 0, 0), (0, 0, 1), (0, 1, 0))}
ARC = 96            # segments of a flattened arc
EPS = 1e-4          # how far beside a face the samples lie
SEAM = 3e-6         # the samples' offset off round numbers, so no point lies on a face
GRID = [(i + .5) / 12 for i in range(12)]
COARSE = [.125, .375, .625, .875]       # for the many small faces of an extrusion profile
HAIR = [[.05 * s * (i == k) for i in range(3)] for k in range(3) for s in (1, -1)]      # less than this is a traced outline's noise, not a side


def minus(a, b):
    return [p - q for p, q in zip(a, b)]


def number(value, names):
    if isinstance(value, bool) or not isinstance(value, str):
        return value
    text = re.sub(r'(?<=[\d.)\s])\s*\b(mm|deg)\b', r'*\1', value.replace('^', '**'))
    text = re.sub(r'(?<=[\d.])(mm|deg)\b', r'*\1', text)
    return eval(re.sub(r'\bif\(', 'choose(', text), {'__builtins__': {}, **FUNCTIONS}, names)


class Section:
    """A closed sketch as line segments: a point is inside when a ray from it crosses an odd number of them."""

    def __init__(self, runs):
        self.runs = runs            # each a straight line (two points) or a flattened arc
        self.segments = [(a, b) for run in runs for a, b in zip(run, run[1:]) if a != b]
        self.low = [min(p[i] for s in self.segments for p in s) for i in (0, 1)]
        self.high = [max(p[i] for s in self.segments for p in s) for i in (0, 1)]
        rows = sorted((min(a[1], b[1]), max(a[1], b[1]), a, b) for a, b in self.segments if a[1] != b[1])
        self.rows, self.starts = rows, [r[0] for r in rows]

    def inside(self, u, v):
        if not (self.low[0] < u < self.high[0] and self.low[1] < v < self.high[1]):
            return False
        odd = False
        for _, top, a, b in self.rows[:bisect.bisect_left(self.starts, v)]:
            if top > v and a[0] + (v - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) > u:
                odd = not odd
        return odd


def circle(run):
    """Center and radius of a flattened arc or circle."""
    (ax, ay), (bx, by), (cx, cy) = run[0], run[len(run) // 3], run[2 * len(run) // 3]
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    x = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    y = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return x, y, math.hypot(ax - x, ay - y)


def arc_points(start, through, end):
    (ax, ay), (bx, by), (cx, cy) = start, through, end
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return [start, end]
    x = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    y = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    turn = [math.atan2(p[1] - y, p[0] - x) for p in (start, through, end)]
    sweep, middle = (turn[2] - turn[0]) % math.tau, (turn[1] - turn[0]) % math.tau
    if middle > sweep:
        sweep -= math.tau
    r = math.hypot(ax - x, ay - y)
    inner = [(x + r * math.cos(turn[0] + sweep * i / ARC), y + r * math.sin(turn[0] + sweep * i / ARC)) for i in range(1, ARC)]
    return [start, *inner, end]


class Shape:
    """One solid of a feature: `inside(point)`, its box, sample points beside its faces (`skin`), and its flat and round faces (`walls`:
    'flat' or 'round', an even grid of (point, normal) on the face, and a round one's radius, origin and axis)."""

    def __init__(self, inside, low, high, skin, walls):
        self.inside, self.low, self.high, self.skin, self.walls = inside, low, high, skin, walls


def flat(at, n, grid=GRID):
    """An even grid on the parallelogram at(0..1, 0..1)."""
    return 'flat', [(at(u, v), n) for u in grid for v in grid], None


def wall(center, x, y, reach, radius, first=0.0, sweep=math.tau, grid=GRID):
    """An even grid on a round wall: `reach` runs from the start center to the end center, x and y are square to it."""
    samples = []
    for u in grid:
        for v in grid:
            turn = first + sweep * v
            n = [math.cos(turn) * a + math.sin(turn) * b for a, b in zip(x, y)]
            samples.append(([c + u * r + radius * a for c, r, a in zip(center, reach, n)], n))
    size = math.hypot(*reach)
    return 'round', samples, {'radius': radius, 'origin': center, 'axis': [r / size for r in reach]}


def box_shape(low, high):
    low, high = [min(a, b) for a, b in zip(low, high)], [max(a, b) for a, b in zip(low, high)]

    def skin(rng):
        p = [rng.uniform(a, b) for a, b in zip(low, high)]
        axis, side = rng.randrange(3), rng.random() < .5
        p[axis] = high[axis] - EPS if side else low[axis] + EPS
        return p

    def walls():
        for axis in range(3):
            i, j = [k for k in range(3) if k != axis]
            for end in (low, high):
                def at(u, v):
                    p = [0.0] * 3
                    p[axis], p[i], p[j] = end[axis], low[i] + u * (high[i] - low[i]), low[j] + v * (high[j] - low[j])
                    return p
                yield flat(at, [float(k == axis) for k in range(3)])
    return Shape(lambda p: all(a < c < b for a, c, b in zip(low, p, high)), low, high, skin, walls)


def round_shape(base, way, first, last, height):
    """A cylinder or cone from `base` along `way`; the radius goes from `first` to `last`."""
    size = math.hypot(*way) * (1 if height > 0 else -1)
    n, height = [a / size for a in way], abs(height)
    least = min(range(3), key=lambda i: abs(n[i]))
    x = [float(i == least) - n[least] * a for i, a in enumerate(n)]
    x = [a / math.hypot(*x) for a in x]
    y = [n[1] * x[2] - n[2] * x[1], n[2] * x[0] - n[0] * x[2], n[0] * x[1] - n[1] * x[0]]
    wide, tip = max(first, last), [b + height * a for b, a in zip(base, n)]
    spread = [wide * math.sqrt(max(0, 1 - a * a)) for a in n]

    def inside(p):
        d = [a - b for a, b in zip(p, base)]
        at = sum(a * b for a, b in zip(d, n))
        return 0 < at < height and math.dist(d, [at * a for a in n]) < first + (last - first) * at / height

    def skin(rng):
        at = rng.choice((rng.uniform(0, height), rng.uniform(0, height), EPS, height - EPS))
        r, turn = first + (last - first) * at / height, rng.uniform(0, math.tau)
        r = r - EPS if EPS < at < height - EPS else r * math.sqrt(rng.random())
        return [b + at * a + r * math.cos(turn) * c + r * math.sin(turn) * d for b, a, c, d in zip(base, n, x, y)]

    def walls():
        for end, r in ((base, first), (tip, last)):
            yield flat(lambda u, v: [e + r * math.sqrt(u) * (math.cos(math.tau * v) * c + math.sin(math.tau * v) * d) for e, c, d in zip(end, x, y)], n)
        if first == last:
            yield wall(base, x, y, minus(tip, base), first)
    return Shape(inside, [min(a, b) - c for a, b, c in zip(base, tip, spread)], [max(a, b) + c for a, b, c in zip(base, tip, spread)], skin, walls)


def beside(section, rng):
    """A sketch point just inside the outline."""
    for _ in range(20):
        a, b = rng.choice(section.segments)
        t, size = rng.random(), math.dist(a, b)
        n = ((b[1] - a[1]) / size * EPS, (a[0] - b[0]) / size * EPS)
        p = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
        for sign in (1, -1):
            q = (p[0] + sign * n[0], p[1] + sign * n[1])
            if section.inside(*q):
                return q
    return p


def prism_shape(section, frame, start, end):
    origin, x, y, n = frame
    start, end = sorted((start, end))

    def world(u, v, w):
        return [o + u * a + v * b + w * c for o, a, b, c in zip(origin, x, y, n)]

    def inside(p):
        d = [a - o for a, o in zip(p, origin)]
        w = sum(a * b for a, b in zip(d, n))
        return start < w < end and section.inside(sum(a * b for a, b in zip(d, x)), sum(a * b for a, b in zip(d, y)))
    corners = [world(u, v, w) for u in (section.low[0], section.high[0]) for v in (section.low[1], section.high[1]) for w in (start, end)]

    def skin(rng):
        u, v = beside(section, rng)
        return world(u, v, rng.choice((rng.uniform(start, end), rng.uniform(start, end), start + EPS, end - EPS)))

    def walls():
        spots = [(section.low[0] + u * (section.high[0] - section.low[0]), section.low[1] + v * (section.high[1] - section.low[1])) for u in GRID for v in GRID]
        for w in (start, end):
            yield 'flat', [(world(u, v, w), n) for u, v in spots if section.inside(u, v)], None
        reach = minus(world(0, 0, end), world(0, 0, start))
        grid = COARSE if len(section.runs) > 40 else GRID
        for run in section.runs:
            if len(run) == 2 and run[0] != run[1]:
                a, b = world(*run[0], start), world(*run[1], start)
                size = math.dist(a, b)
                side = [(run[1][1] - run[0][1]) / size * p - (run[1][0] - run[0][0]) / size * q for p, q in zip(x, y)]
                yield flat(lambda u, v: [p + u * (q - p) + v * r for p, q, r in zip(a, b, reach)], side, grid)
            elif len(run) > 2:
                cu, cv, r = circle(run)
                first = math.atan2(run[0][1] - cv, run[0][0] - cu)
                steps = [math.atan2(q[1] - cv, q[0] - cu) - math.atan2(p[1] - cv, p[0] - cu) for p, q in zip(run, run[1:])]
                yield wall(world(cu, cv, start), x, y, reach, r, first, sum((d + math.pi) % math.tau - math.pi for d in steps), grid)
    return Shape(inside, [min(c[i] for c in corners) for i in range(3)], [max(c[i] for c in corners) for i in range(3)], skin, walls)


def turned_shape(section):
    """A full turn about X of a sketch on the XY plane."""
    wide = max(abs(section.low[1]), abs(section.high[1]))

    def skin(rng):
        x, r = beside(section, rng)
        turn = rng.uniform(0, math.tau)
        return [x, r * math.cos(turn), r * math.sin(turn)]

    def walls():
        for run in section.runs:
            (xa, ra), (xb, rb) = run[0], run[-1]
            if len(run) == 2 and abs(xa - xb) < 1e-9 and ra != rb:
                yield flat(lambda u, v: [xa, (ra + math.sqrt(u) * (rb - ra)) * math.cos(math.tau * v), (ra + math.sqrt(u) * (rb - ra)) * math.sin(math.tau * v)],
                           [1.0, 0.0, 0.0])
            elif len(run) == 2 and abs(ra - rb) < 1e-9 and ra > 0:
                yield wall([xa, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [xb - xa, 0.0, 0.0], ra)
    return Shape(lambda p: section.inside(p[0], math.hypot(p[1], p[2])), [section.low[0], -wide, -wide], [section.high[0], wide, wide], skin, walls)


class Model:
    """The solids of one configuration row with these parameter values, in recipe order: [(feature, adds, bodies, shape)]."""

    def __init__(self, commands, row=None, values=None):
        self.commands, self.steps, self.bodies = commands, [], []
        self.names = self.parameters(row, values or {})
        self.off = self.suppressed(row)
        self.build()

    def row(self, name):
        rows = {c['params']['name']: c['params'] for c in self.commands if c['command'] == 'config.row'}
        found = rows[name]
        return {**(self.row(found['from']) if found.get('from') else {}), **found['values']}

    def parameters(self, row, values):
        added = {c['params']['name']: c['params'] for c in self.commands if c['command'] == 'parameters.add'}
        raw = {name: p['expression'] for name, p in added.items()}
        if row is not None:
            raw.update({k[6:]: v for k, v in self.row(row).items() if k.startswith('param:')})
        raw.update({k: v for k, v in values.items() if v is not None})
        done = {name: str(raw.pop(name)) for name, p in added.items() if p.get('unit') == 'text'}
        while raw:
            left = {}
            for name, text in raw.items():
                try:
                    value = number(text, done)
                    plain = isinstance(text, (int, float)) or re.fullmatch(r'\s*-?[\d.]+\s*', text)
                    done[name] = value * FUNCTIONS['deg'] if plain and added.get(name, {}).get('unit') == 'deg' else value
                except (NameError, TypeError, SyntaxError):
                    left[name] = text
            if len(left) == len(raw):       # words, such as a type
                done.update(left)
                break
            raw = left
        return done

    def holds(self, condition):
        kind = condition['type']
        if kind == 'always':
            return True
        if kind == 'not':
            return not self.holds(condition['condition'])
        if kind == 'all':
            return all(map(self.holds, condition['conditions']))
        if kind != 'parameter':
            raise ValueError('condition not evaluated here: ' + kind)
        have, want = self.names[condition['parameter']], condition['expression']
        if isinstance(have, str):
            return have == str(want).strip('"')
        return FUNCTIONS[condition['operator']](have, number(want, self.names))

    def suppressed(self, row):
        off = {}
        for c in self.commands:
            p = c['params']
            if c['command'] == 'timeline.suppress':
                off[p['feature']] = p['suppressed']
        if row is not None:
            off.update({k[9:]: v for k, v in self.row(row).items() if k.startswith('suppress:')})
        for c in self.commands:
            for rule in c['params']['rules'] if c['command'] == 'config.rule' else ():
                if rule['effect']['type'] == 'drive_suppression' and self.holds(rule['condition']):
                    off[rule['effect']['feature']] = rule['effect']['value']
        return {name for name, value in off.items() if value}

    def ev(self, value):
        return [self.ev(v) for v in value] if isinstance(value, list) else float(number(value, self.names))

    def frame(self, p):
        plane = p['plane']
        if isinstance(plane, str):
            x, y, n = PLANES[plane]
            shift = self.ev(p.get('offset', 0))
            return [shift * a for a in n], x, y, n
        x, y = self.ev(plane['x_dir']), self.ev(plane['y_dir'])
        return self.ev(plane['origin']), x, y, [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]]

    def build(self):
        self.sketches, self.features, last = {}, {}, None
        for c in self.commands:
            kind, p = c['command'], c['params']
            if kind == 'sketch.create':
                last = p['name']
                self.sketches[last] = dict(create=p, parts=[])
            elif kind.startswith('sketch.') and kind != 'sketch.finish':
                self.sketches[last]['parts'].append((kind, p))
            elif kind.startswith('solid.') and p.get('name') not in self.off and kind != 'solid.thread':
                self.solid(kind, p, p.get('sketch', last))

    def section(self, sketch):
        points, runs, lines, arcs = {}, [], 0, 0

        def at(ref):
            return points[ref] if isinstance(ref, str) else tuple(self.ev(ref))
        for kind, p in sketch['parts']:
            if kind == 'sketch.line':
                path = [at(q) for q in p['points']]
                if p.get('closed'):
                    path.append(path[0])
                for a, b in zip(path, path[1:]):
                    lines += 1
                    points[f'l{lines}.start'], points[f'l{lines}.end'] = a, b
                    runs.append([a, b])
            elif kind == 'sketch.arc.three_point':
                arcs += 1
                a, b = at(p['start']), at(p['end'])
                points[f'a{arcs}.start'], points[f'a{arcs}.end'] = a, b
                runs.append(arc_points(a, at(p['through']), b))
            elif kind == 'sketch.circle.center':
                (x, y), r = self.ev(p['center']), self.ev(p['diameter']) / 2
                runs.append([(x + r * math.cos(math.tau * i / 96), y + r * math.sin(math.tau * i / 96)) for i in range(97)])
            elif kind == 'sketch.fillet':
                for ref in p['points']:
                    self.fillet(runs, at(ref), self.ev(p['radius']))
        return Section(runs)

    @staticmethod
    def fillet(runs, corner, radius):
        """Round a corner between two straight lines; a corner on an arc stays sharp (both its mirror corners do)."""
        touching = [r for r in runs if len(r) == 2 and any(math.dist(q, corner) < 1e-7 for q in r)]
        if len(touching) != 2 or radius <= 0:
            return
        far = [r[0] if math.dist(r[1], corner) < 1e-7 else r[1] for r in touching]
        ways = [[(q[i] - corner[i]) / math.dist(q, corner) for i in (0, 1)] for q in far]
        half = math.acos(max(-1, min(1, sum(a * b for a, b in zip(*ways))))) / 2
        cut, reach = radius / math.tan(half), radius / math.sin(half)
        ends = [tuple(corner[i] + cut * w[i] for i in (0, 1)) for w in ways]
        middle = [ways[0][i] + ways[1][i] for i in (0, 1)]
        size = math.hypot(*middle)
        through = tuple(corner[i] + (reach - radius) * middle[i] / size for i in (0, 1))
        for r, q, e in zip(touching, far, ends):
            r[:] = [q, e]
        runs.append(arc_points(ends[0], through, ends[1]))

    def solid(self, kind, p, sketch):
        if kind == 'solid.pattern.rectangular':
            return self.pattern(p)
        shapes = []
        if kind == 'solid.box':
            low = self.ev(p.get('corner', [0, 0, 0]))
            shapes = [box_shape(low, [a + self.ev(p[k]) for a, k in zip(low, ('length', 'width', 'height'))])]
        elif kind in ('solid.cylinder', 'solid.cone'):
            first = self.ev(p['diameter']) / 2
            last = self.ev(p['top_diameter']) / 2 if kind == 'solid.cone' else first
            way = AXES[p['axis'].upper()] if isinstance(p['axis'], str) else self.ev(p['axis'])
            shapes = [round_shape(self.ev(p.get('base', [0, 0, 0])), way, first, last, self.ev(p['height']))]
        elif kind in ('solid.extrude', 'solid.revolve'):
            drawn = self.sketches[sketch]
            section = self.section(drawn)
            if kind == 'solid.revolve':
                if p['axis'].upper() != 'X' or drawn['create']['plane'] != 'XY' or self.ev(p.get('angle', '360 deg')) < math.tau - 1e-6:
                    raise ValueError('revolve not evaluated here')
                shapes = [turned_shape(section)]
            else:
                reach = self.ev(p['distance'])
                span = (-reach / 2, reach / 2) if p.get('direction') == 'symmetric' else (0, reach)
                shapes = [prism_shape(section, self.frame(drawn['create']), *span)]
        elif kind == 'solid.hole':
            if 'position' in p:
                spots, way = [self.ev(p['position'])], p['direction']
            else:
                origin, x, y, n = self.frame(self.sketches[sketch]['create'])
                marks = [self.ev(q['point']) for k, q in self.sketches[sketch]['parts'] if k == 'sketch.point']
                spots, way = [[o + u * a + v * b for o, a, b in zip(origin, x, y)] for u, v in marks], [-a for a in n]
            for spot in spots:
                shapes.append(round_shape(spot, way, *[self.ev(p['diameter']) / 2] * 2, self.ev(p['depth']) if 'depth' in p else self.through(spot, way, p.get('targets'))))
                if p.get('type') == 'counterbore':
                    shapes.append(round_shape(spot, way, *[self.ev(p['cb_diameter']) / 2] * 2, self.ev(p['cb_depth'])))
        else:
            raise ValueError('not evaluated here: ' + kind)
        adds = p.get('operation', 'cut' if kind == 'solid.hole' else 'add') != 'cut'
        body = p.get('body_name') if adds else None
        if adds and (body or p.get('operation') == 'new' or not self.bodies):
            body = body or p.get('name')
            if body not in self.bodies:
                self.bodies.append(body)
            targets = [body]
        else:
            targets = p.get('targets') or list(self.bodies)
        made = [(p.get('name', kind), adds, targets, shape) for shape in shapes]
        self.features[p.get('name')] = made
        self.steps += made

    def through(self, spot, way, targets):
        """How far a through hole runs: 1 mm past the far side of the bodies it is cut in."""
        i = max(range(3), key=lambda k: abs(way[k]))
        boxes = [b for name, b in self.boxes().items() if targets is None or name in targets]
        return 1 + max(((b[1] if way[i] > 0 else b[0])[i] - spot[i]) * (1 if way[i] > 0 else -1) for b in boxes)

    def pattern(self, p):
        moves = [[0, 0, 0]]
        for i in ('1', '2'):
            if 'dir' + i in p:
                step = self.ev(p['spacing' + i]) if self.ev(p['count' + i]) > 1 else 0
                moves = [[m + k * step * d for m, d in zip(move, p['dir' + i])] for move in moves for k in range(round(self.ev(p['count' + i])))]
        source = [s for name in p.get('features', ()) for s in self.features.get(name, ())]
        if 'bodies' in p:
            source = [s for s in self.steps if set(s[2]) & set(p['bodies'])]
        for i, move in enumerate(moves[1:], 2):
            for name, adds, targets, shape in source:
                if 'bodies' in p:
                    targets = [f'{t} {i}' for t in targets if t in p['bodies']]
                    self.bodies += [t for t in targets if t not in self.bodies]
                self.steps.append((name, adds, targets, moved(shape, move)))

    def held(self, p, decided=False):
        """The bodies that hold the point; with `decided`, also the number of the step that settled it."""
        held, last = set(), -1
        for i, (_, adds, targets, shape) in enumerate(self.steps):
            if all(a < c < b for a, c, b in zip(shape.low, p, shape.high)) and shape.inside(p):
                before = len(held)
                held = held | set(targets) if adds else held - set(targets)
                if len(held) != before:
                    last = i
        return (held, last) if decided else held

    def material(self, p):
        """-> (how many bodies hold the point, the step that decided it)."""
        held, last = self.held(p, decided=True)
        return len(held), last

    def boxes(self):
        out = {}
        for _, adds, targets, shape in self.steps:
            for t in targets if adds else ():
                low, high = out.get(t, (shape.low, shape.high))
                out[t] = [min(a, b) for a, b in zip(low, shape.low)], [max(a, b) for a, b in zip(high, shape.high)]
        return out

    def differences(self, axis, samples=200, seed=1):
        """-> {feature: share of its sample points that differ from their mirror image}, through the middle that fits best: that of the
        whole part or of one of its two largest bodies."""
        boxes = sorted(self.boxes().values(), key=lambda b: -math.prod(h - l for l, h in zip(*b)))
        whole = min(b[0][axis] for b in boxes), max(b[1][axis] for b in boxes)
        middles = sorted({round((low + high) / 2, 6) for low, high in [whole] + [(b[0][axis], b[1][axis]) for b in boxes[:2]]})
        rng, points = random.Random(seed), []
        samples = max(5, min(samples, 1200 // len(self.steps)))
        for _ in range(samples):
            points += [(step[0], [a + SEAM * (i + 1) for i, a in enumerate(step[3].skin(rng))]) for step in self.steps]
        decided = [self.material(p) for _, p in points]

        def compare(middle, count):
            found = Counter()
            for (_, p), (held, last) in zip(points[:count], decided):
                image = list(p)
                image[axis] = 2 * middle - p[axis]
                other, late = self.material(image)
                if other != held and not any(self.material([a + b for a, b in zip(image, by)])[0] == held for by in HAIR):
                    found[self.steps[max(last, late)][0]] += 1
            return found
        best = min(middles, key=lambda m: sum(compare(m, 5 * len(self.steps)).values())) if len(middles) > 1 else middles[0]
        tried = Counter(name for name, _ in points)
        share = {name: min(1, count / tried[name]) for name, count in compare(best, len(points)).items()}
        return {name: value for name, value in share.items() if value > .01}


def moved(shape, by):
    def shift(p, sign=1):
        return [a + sign * b for a, b in zip(p, by)]

    def walls():
        for kind, samples, more in shape.walls():
            yield kind, [(shift(p), n) for p, n in samples], {**more, 'origin': shift(more['origin'])} if more else None
    return Shape(lambda p: shape.inside(shift(p, -1)), shift(shape.low), shift(shape.high), lambda rng: shift(shape.skin(rng)), walls)


def cases(design, limit=5):
    """(label, configuration row, parameter values) for codes of codes.txt that this design's reader accepts, spread over the list. A
    design whose reader cannot run offline is taken at its configuration rows with the recipe's own parameter values."""
    from tests import hiwin_rhai
    commands = json.loads(next(design.glob('*.recipe.json')).read_text())['commands']
    lines = [line.split('#')[0].split() for line in (design.parents[1] / 'codes.txt').read_text().splitlines()]
    found = {}
    try:
        reader = hiwin_rhai.Reader(design)
        for words in lines:
            got = None if not words or words[0].startswith('!') else reader.parse(words[0])
            if got and got[1] is None:
                key = tuple(sorted((k, v) for k, v in got[0]['parameters'].items() if str(v) in ('0', '1', '2', '3', '4', 'True', 'False')))
                found.setdefault((got[0].get('configuration'), key), (words[0], got[0].get('configuration'), got[0]['parameters']))
    except (SyntaxError, KeyError):
        found = {}
    found = list(found.values()) or [(c['params']['name'], c['params']['name'], {}) for c in commands if c['command'] == 'config.row']
    found = found or [('default', None, {})]
    step = max(1, len(found) // limit)
    return commands, found[::step][:limit + 1]


def report(design, limit=5, samples=200):
    """-> {plane: {feature: largest share}} over the sampled codes."""
    commands, picked = cases(design, limit)
    out = {'x': {}, 'y': {}, 'z': {}}
    for _, row, values in picked:
        model = Model(commands, row, values)
        for plane, features in out.items():
            for name, share in model.differences('xyz'.index(plane), samples).items():
                features[name] = max(features.get(name, 0), share)
    return out


def designs():
    return sorted(ROOT.glob('vendors/*/*/*/parametric/*/'))


def main(wanted):
    for design in designs():
        if wanted and design.name not in wanted and not any(w in str(design) for w in wanted):
            continue
        for plane, features in report(design).items():
            names = ', '.join(f'{n} {s:.0%}' for n, s in sorted(features.items(), key=lambda kv: -kv[1])[:6])
            print(f'{design.name:24} {plane}: {names or "same as its mirror image"}', flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
