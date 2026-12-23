"""Evaluate a hinge recipe offline and answer like inspect.measure, model.faces and model.edges. No CAD kernel and nothing from src/check.py.

A body is a list of steps; `column` gives its material along Z over a point (x, y). Every circle a step can leave behind is a candidate: it is
an edge where the four quadrants around it are neither all alike nor split by one plane or one cylinder, and a cylinder is a face where its two
sides differ. So an edge or a face is reported only if the finished solid has it. Any command or axis not listed here raises an error.
"""
import functools
import json
import math

E = 2e-3                     # how far beside a surface the material is probed, mm
NAMES = {'sqrt': math.sqrt}
QUARTER = tuple(math.radians(a) for a in range(0, 360, 10))


def number(text, values):
    return float(eval(str(text).replace('^', '**'), {'__builtins__': {}}, {**NAMES, **values}))


def commands(path):
    return json.loads(path.read_text())['commands']


def parameters(steps, configuration, extra):
    """Defaults, then the configuration row, then what the reader sets."""
    out = {c['params']['name']: c['params']['expression'] for c in steps if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in steps if c['command'] == 'config.row' and c['params']['name'] == configuration)
    out.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    out.update(extra)
    texts = {c['params']['name'] for c in steps if c['command'] == 'parameters.add' and c['params']['unit'] == 'text'}
    return {k: number(v, {}) for k, v in out.items() if k not in texts}


def circle(p, q, r):
    """Center and radius of the circle through three points."""
    d = 2 * (p[0] * (q[1] - r[1]) + q[0] * (r[1] - p[1]) + r[0] * (p[1] - q[1]))
    s = [v[0] ** 2 + v[1] ** 2 for v in (p, q, r)]
    c = ((s[0] * (q[1] - r[1]) + s[1] * (r[1] - p[1]) + s[2] * (p[1] - q[1])) / d,
         (s[0] * (r[0] - q[0]) + s[1] * (p[0] - r[0]) + s[2] * (q[0] - p[0])) / d)
    return c, math.dist(c, p)


class Profile:
    """A closed sketch of lines and arcs, in sketch coordinates (u, v)."""

    def __init__(self):
        self.lines, self.arcs, self.named = [], [], {}

    def at(self, value, values):
        return self.named[value] if isinstance(value, str) else tuple(number(v, values) for v in value)

    def add(self, kind, p, values):
        if kind == 'sketch.line':
            points = [self.at(v, values) for v in p['points']]
            for a, b in zip(points, points[1:]):
                self.lines.append((a, b))
                self.named.update({f'l{len(self.lines)}.start': a, f'l{len(self.lines)}.end': b})
        else:
            a, m, b = (self.at(p[k], values) for k in ('start', 'through', 'end'))
            self.arcs.append((a, m, b, *circle(a, m, b)))
            self.named.update({f'a{len(self.arcs)}.start': a, f'a{len(self.arcs)}.end': b})

    def closed(self):
        ends = sorted((round(p[0], 6), round(p[1], 6)) for s in [(a, b) for a, b in self.lines] + [(a[0], a[2]) for a in self.arcs] for p in s)
        return ends[::2] == ends[1::2] and len(set(ends)) * 2 == len(ends)

    def crossings(self, v):
        """The u values where the horizontal at v crosses the outline, sorted."""
        out = []
        for (u0, v0), (u1, v1) in self.lines:
            if (v0 > v) != (v1 > v):
                out.append(u0 + (v - v0) * (u1 - u0) / (v1 - v0))
        for a, m, b, c, r in self.arcs:
            if abs(v - c[1]) >= r:
                continue
            h, side = math.sqrt(r * r - (v - c[1]) ** 2), lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
            out += [u for u in (c[0] - h, c[0] + h) if side((u, v)) * side(m) > 0]
        out.sort()
        assert len(out) % 2 == 0, 'open outline'
        return out


def minus(spans, lo, hi):
    return [(a, b) for s, e in spans for a, b in ((s, min(e, lo)), (max(s, hi), e)) if a < b]


def plus(spans, lo, hi):
    out = []
    for a, b in sorted(spans + [(lo, hi)]):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(b, out[-1][1]))
        else:
            out.append((a, b))
    return out


class Body:
    def __init__(self, name):
        self.name, self.steps = name, []
        self.column = functools.lru_cache(None)(self._column)

    def _column(self, x, y):
        spans = []
        for cut, step in self.steps:
            for lo, hi in step.spans(x, y):
                spans = minus(spans, lo, hi) if cut else plus(spans, lo, hi)
        return spans

    def inside(self, x, y, z):
        return any(a < z < b for a, b in self.column(x, y))


class Box:
    def __init__(self, p, values):
        self.lo = [number(v, values) for v in p['corner']]
        self.hi = [a + number(p[k], values) for a, k in zip(self.lo, ('length', 'width', 'height'))]
        self.circles, self.stations = [], {'y': [self.lo[1], self.hi[1]], 'z': []}

    def spans(self, x, y):
        return [(self.lo[2], self.hi[2])] if self.lo[0] < x < self.hi[0] and self.lo[1] < y < self.hi[1] else []


class Round:
    """A cylinder or cone along Y or Z."""

    def __init__(self, p, values):
        self.axis, self.base = p['axis'].lower(), [number(v, values) for v in p['base']]
        self.h, self.r = number(p['height'], values), number(p['diameter'], values) / 2
        self.top = number(p['top_diameter'], values) / 2 if 'top_diameter' in p else self.r
        assert self.axis in 'yz' and (self.axis == 'z' or self.top == self.r)
        x, y, z = self.base
        start = y if self.axis == 'y' else z
        self.circles = [(self.axis, (x, z if self.axis == 'y' else y), r, self.top == self.r) for r in {self.r, self.top}]
        self.stations = {'y': [], 'z': [], self.axis: [start, start + self.h]}

    def radius(self, z):
        return self.r + (self.top - self.r) * (z - self.base[2]) / self.h

    def spans(self, x, y):
        bx, by, bz = self.base
        if self.axis == 'y':
            if not by < y < by + self.h or abs(x - bx) >= self.r:
                return []
            half = math.sqrt(self.r ** 2 - (x - bx) ** 2)
            return [(bz - half, bz + half)]
        d = math.hypot(x - bx, y - by)
        if d < min(self.r, self.top):
            return [(bz, bz + self.h)]
        if d >= max(self.r, self.top):
            return []
        cut = bz + self.h * (d - self.r) / (self.top - self.r)
        return [(cut, bz + self.h) if self.top > self.r else (bz, cut)]


class Extrusion:
    def __init__(self, profile, plane, distance):
        self.profile, self.distance = profile, distance
        assert profile.closed(), 'open outline'
        frame = (plane['x_dir'], plane['y_dir'])
        self.along = {(((0, 0, 1)), (1, 0, 0)): 'y', ((1, 0, 0), (0, 1, 0)): 'z'}[tuple(map(tuple, frame))]
        self.start = plane['origin'][1 if self.along == 'y' else 2]
        assert not any(v for i, v in enumerate(plane['origin']) if i != (1 if self.along == 'y' else 2))
        points = [p for line in profile.lines for p in line]
        self.stations = {'y': [], 'z': []}
        self.stations[self.along] = [self.start, self.start + distance]
        other = 'z' if self.along == 'y' else 'y'
        self.stations[other] = [p[0 if self.along == 'y' else 1] for p in points]
        flip = (lambda c: (c[1], c[0])) if self.along == 'y' else (lambda c: c)
        self.circles = [(self.along, flip(c), r, True) for *_, c, r in profile.arcs]

    @functools.lru_cache(None)
    def _crossings(self, v):
        return self.profile.crossings(v)

    def spans(self, x, y):
        if self.along == 'y':                            # sketch (u, v) = (z, x)
            if not self.start < y < self.start + self.distance:
                return []
            cuts = self._crossings(x)
            return list(zip(cuts[::2], cuts[1::2]))
        cuts = self._crossings(y)
        return [(self.start, self.start + self.distance)] if any(a < x < b for a, b in zip(cuts[::2], cuts[1::2])) else []


def build(steps, values):
    """Body name -> Body."""
    bodies, sketches, profile = {}, {}, None
    for command in steps:
        kind, p = command['command'], command['params']
        if kind in ('parameters.add', 'component.create', 'config.row', 'config.configure', 'sketch.finish'):
            continue
        if kind == 'sketch.create':
            profile = Profile()
            sketches[p['name']] = (profile, p['plane'])
        elif kind in ('sketch.line', 'sketch.arc.three_point'):
            profile.add(kind, p, values)
        elif kind in ('solid.extrude', 'solid.box', 'solid.cylinder', 'solid.cone'):
            solid = (Extrusion(*sketches[p['sketch']], number(p['distance'], values)) if kind == 'solid.extrude'
                     else Box(p, values) if kind == 'solid.box' else Round(p, values))
            if p['operation'] == 'new':
                assert p['body_name'] not in bodies
                bodies[p['body_name']] = Body(p['body_name'])
                targets = [p['body_name']]
            else:
                assert p['operation'] in ('cut', 'join')
                targets = p['targets']
            for name in targets:
                bodies[name].steps.append((p['operation'] == 'cut', solid))
        else:
            raise ValueError('not evaluated here: ' + kind)
    return bodies


def _unique(values):
    out = []
    for v in sorted(values):
        if not out or v - out[-1] > 1e-6:
            out.append(v)
    return out


def _runs(flags):
    """Index runs of a closed ring of flags; the whole ring is one run."""
    n = len(flags)
    if all(flags):
        return [list(range(n)) + [0]]
    out, first = [], flags.index(False)
    for i in range(first, first + n):
        if flags[i % n]:
            if not flags[(i - 1) % n]:
                out.append([])
            out[-1].append(i % n)
    return [r for r in out if len(r) > 2]


def _corner(a, b, c, d):
    return not (a == b == c == d or a == b and c == d or a == c and b == d)


def _place(axis, center, r, angle, station):
    a, b = center[0] + r * math.cos(angle), center[1] + r * math.sin(angle)
    return (a, station, b) if axis == 'y' else (a, b, station)


def faces_and_edges(body):
    circles, stations = {}, {'y': [], 'z': []}
    rims = [(step.axis, step.base[:2], step.radius(z), False) for _, step in body.steps if isinstance(step, Round) and step.top != step.r
            for _, other in body.steps for z in other.stations['z'] if step.base[2] <= z <= step.base[2] + step.h]
    for _, step in body.steps:
        for axis, center, r, is_cylinder in step.circles + (rims if step is body.steps[0][1] else []):
            key = (axis, round(center[0], 6), round(center[1], 6), round(r, 6))
            circles[key] = circles.get(key, False) or is_cylinder
        for axis in 'yz':
            stations[axis] += step.stations[axis]
    stations = {k: _unique(v) for k, v in stations.items()}
    faces, edges = [], []
    for (axis, *center, r), is_cylinder in circles.items():
        s = stations[axis]
        between = [(a + b) / 2 for a, b in zip(s, s[1:])]
        differ = lambda angle, at: body.inside(*_place(axis, center, r - E, angle, at)) != body.inside(*_place(axis, center, r + E, angle, at))
        if is_cylinder and any(all(differ(a + .01, at) for a in QUARTER[i:i + 3]) for at in between for i in range(0, len(QUARTER) - 3, 3)):
            unit = [0, 1, 0] if axis == 'y' else [0, 0, 1]
            origin = [center[0], 0, center[1]] if axis == 'y' else [*center, 0]
            faces.append({'cylinder': {'axis': unit, 'origin': origin, 'radius': r}})
        for at in s:
            flags = []
            for angle in QUARTER:
                flags.append(any(_corner(*(body.inside(*_place(axis, center, r + i, angle + .01, at + j)) for i in (-E, E) for j in (-h, h)))
                                 for h in (.4 * E, 2.5 * E)))      # a cone needs one flat and one steep pair of probes
            for run in _runs(flags) if any(flags) else ():
                points = [list(_place(axis, center, r, QUARTER[run[i]], at)) for i in (0, len(run) // 2, -1)]
                edges.append(dict(zip(('start', 'mid', 'end'), points)))
    return faces, edges + straight(body, stations)


def straight(body, stations):
    """Edges along X, where the leaf ends."""
    lo, hi = bounds(body)
    xs = [lo[0] + (hi[0] - lo[0]) * (i + .37) / 60 for i in range(60)]
    out = []
    for y in stations['y']:
        for z in stations['z']:
            flags = []
            for x in xs:
                a, b, c, d = (body.inside(x, y + i, z + j) for i in (-E, E) for j in (-E, E))
                flags.append([a, b, c, d].count(True) in (1, 3))
            runs = [r for r in _runs(flags + [False]) if len(r) > 2]
            out += [{'start': [xs[r[0]], y, z], 'mid': [xs[r[len(r) // 2]], y, z], 'end': [xs[r[-1]], y, z]} for r in runs]
    return out


def coordinates(body):
    """The x, y and z values the steps are made of: every place where the material can begin or end along an axis."""
    xs, ys, zs = {0.}, {0.}, {0.}
    for _, step in body.steps:
        if isinstance(step, Extrusion):
            points = [p for line in step.profile.lines for p in line]
            (xs if step.along == 'y' else ys).update(p[1] for p in points)
            (zs if step.along == 'y' else xs).update(p[0] for p in points)
        elif isinstance(step, Box):
            for s, a, b in zip((xs, ys, zs), step.lo, step.hi):
                s.update((a, b))
        ys.update(step.stations['y'])
        for axis, center, r, _ in step.circles:
            xs.update((center[0] - r, center[0] + r))
            if axis == 'y':
                zs.update((center[1] - r, center[1] + r))
    return tuple(map(_unique, (xs, ys, zs)))


def bounds(body):
    """The box around the material."""
    xs, ys, zs = coordinates(body)
    mid = lambda v: [a + E for a in v[:-1]] + [(a + b) / 2 for a, b in zip(v, v[1:])] + [b - E for b in v[1:]]
    grid = [(x, y, body.column(x, y)) for x in _unique(mid(xs)) for y in _unique(mid(ys))]
    full = [(x, y, spans) for x, y, spans in grid if spans]
    snap = lambda v, own: min(own, key=lambda c: abs(c - v))
    lo = [min(f[0] for f in full), min(f[1] for f in full), min(f[2][0][0] for f in full)]
    hi = [max(f[0] for f in full), max(f[1] for f in full), max(f[2][-1][1] for f in full)]
    return tuple([snap(v, own) for v, own in zip(corner, (xs, ys, zs))] for corner in (lo, hi))


def volume(body, step=.3):
    """Midpoint sum of the columns between the coordinates of the steps, so that no straight wall is cut across."""
    xs, ys, _ = coordinates(body)
    cells = lambda v: [(a + (b - a) * (i + .5) / n, (b - a) / n) for a, b in zip(v, v[1:]) for n in [math.ceil((b - a) / step)] for i in range(n)]
    ys = cells(ys)
    return sum((e - s) * dx * dy for x, dx in cells(xs) for y, dy in ys for s, e in body._column(x, y))


def mirrored(faces, edges, box):
    """The same replies for the mirror image in x."""
    turn = lambda p: [-p[0], *p[1:]]
    return ([{'cylinder': dict(f['cylinder'], origin=turn(f['cylinder']['origin']))} if 'cylinder' in f else
             {'plane_normal': turn(f['plane_normal']), 'centroid': turn(f['centroid'])} for f in faces],
            [{k: turn(p) for k, p in e.items()} for e in edges],
            {'min': [-box['max'][0], *box['min'][1:]], 'max': [-box['min'][0], *box['max'][1:]]})
