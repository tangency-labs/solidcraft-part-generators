"""The volume of every body of a recipe, computed from the recipe alone (used by tools/mass-compare). No CAD is built and nothing is written.

    Model(commands, row, sent).volumes()      # {body name: mm3}
    model.values                              # the resolved parameters, mm and radians

`commands` is the recipe's command list, `row` the configuration row and `sent` the parameters the code reader sends (runtime/row_reader.py).
Each solid of the recipe answers one question: over which lengths does a straight line run inside it? Parallel lines through the body's
bounding box, spread evenly over its smallest side, are added, cut and intersected in the recipe's order, and their length inside the
body times the area each stands for is the volume. With the default 3000 lines the result is good to about 1 %, mostly far better:
enough to compare with a printed mass, never a check row.

Curved outlines are polygons of 48 sides per turn that keep the area. A cosmetic thread is its plain cylinder, as in the design. What is
not exact is named in `Model.notes`, which tools/mass-compare prints beside the line; a command, a parameter of a command or an expression this
file does not know raises Unsupported, never a guess."""
from __future__ import annotations
import math
import re
from collections import Counter
from functools import lru_cache

LINES = 3000
SIDES = 48                    # polygon sides per turn
FAR = 1e9
NEAR = 1e-9
AXES = {'X': (1.0, 0.0, 0.0), 'Y': (0.0, 1.0, 0.0), 'Z': (0.0, 0.0, 1.0)}
PLANES = {                    # sketch plane -> its x, y and normal
    'XY': (AXES['X'], AXES['Y'], AXES['Z']),
    'YZ': (AXES['Y'], AXES['Z'], AXES['X']),
    'XZ': (AXES['X'], (0.0, 0.0, -1.0), AXES['Y']),
}
TAP_DRILL = {'M3': 2.5, 'M4': 3.3, 'M5': 4.2, 'M6': 5.0, 'M8': 6.8, 'M10': 8.5}    # ISO coarse: nominal minus pitch
SILENT = {                    # commands that change no volume here, or that `resolve` and `_timeline` read
    'solid.thread', 'sketch.finish', 'browser.visibility', 'component.create', 'config.activate', 'config.configure', 'config.row', 'config.rule',
    'parameters.add', 'parameters.change', 'timeline.suppress',
}
SOLID = 'name comment operation targets body_name sketch '
KNOWN = {command: set(names.split()) for command, names in {
    'sketch.create': 'name plane offset', 'sketch.line': 'points closed ids', 'sketch.arc.three_point': 'start through end id',
    'sketch.arc.center_point': 'start end center clockwise id', 'sketch.circle.center': 'center diameter', 'sketch.point': 'point',
    'sketch.fillet': 'points radius', 'solid.box': SOLID + 'corner length width height', 'solid.cylinder': SOLID + 'base axis diameter height',
    'solid.cone': SOLID + 'base axis diameter top_diameter height', 'solid.sphere': SOLID + 'center radius diameter',
    'solid.extrude': SOLID + 'distance direction', 'solid.revolve': SOLID + 'axis angle', 'solid.pipe': SOLID + 'path path_sketch diameter',
    'solid.sweep': SOLID + 'path path_sketch',
    'solid.hole': SOLID + 'position direction diameter thread depth type cb_diameter cb_depth cs_diameter cs_angle',
    'solid.pattern.rectangular': SOLID + 'features bodies dir1 count1 spacing1 dir2 count2 spacing2',
    'solid.pattern.circular': SOLID + 'features axis count angle',
}.items()}


class Unsupported(ValueError):
    """The recipe uses something this file cannot measure."""


# ---- parameters ----

FUNCTIONS = {
    'sqrt': math.sqrt, 'sin': math.sin, 'cos': math.cos, 'tan': math.tan, 'asin': math.asin, 'acos': math.acos, 'atan': math.atan,
    'atan2': math.atan2, 'floor': math.floor, 'ceil': math.ceil, 'abs': abs, 'min': min, 'max': max, 'pi': math.pi,
    'if_': lambda test, yes, no: yes if test else no,
    'eq': lambda a, b: abs(a - b) < NEAR, 'ne': lambda a, b: abs(a - b) >= NEAR,
    'gt': lambda a, b: a > b, 'ge': lambda a, b: a >= b, 'lt': lambda a, b: a < b, 'le': lambda a, b: a <= b,
    'and_': lambda *tests: all(tests), 'or_': lambda *tests: any(tests), 'not_': lambda test: not test,
}


@lru_cache(maxsize=None)
def _compiled(text):
    text = text.strip().replace('^', '**')
    text = re.sub(r'(\d+(?:\.\d+)?) ?deg\b', lambda found: f'({found[1]}*{math.pi / 180!r})', text)
    text = re.sub(r'\) ?deg\b', f')*{math.pi / 180!r}', text)
    text = re.sub(r'(?<=[\d)]) ?mm\b', '', text)
    text = re.sub(r'\b(if|and|or|not)\(', r'\1_(', text)
    text = re.sub(r'(?<![\w.])0+(?=\d)', '', text)
    return compile(text, text, 'eval')


def number(value, values):
    """The number a recipe value stands for: a number, or an expression of parameters."""
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(eval(_compiled(value), {'__builtins__': {}}, {**FUNCTIONS, **values}))
    except NameError:                                                # `resolve` may still find it
        raise
    except (SyntaxError, TypeError, ValueError, ArithmeticError) as error:
        raise Unsupported(f'expression {value!r}: {error}') from None


def resolve(commands, row, sent=None):
    """-> (parameter values, {feature: suppressed}) of one configuration row with the parameters the code reader sends."""
    texts, raw, rows, off, late = set(), {}, {}, {}, set()
    for command in commands:
        made = command['params']
        if command['command'] == 'parameters.add':
            raw[made['name']] = made['expression']
            if made.get('unit') == 'text':
                texts.add(made['name'])
        elif command['command'] == 'parameters.change':              # {name, expression}, or many in `changes`; the last one stays
            changes = made['changes'] if 'changes' in made else {made['name']: made['expression']}
            if rows:                                                 # only a step to the values of another row: that row's own cells decide
                if not any(all(cells.get('param:' + name) == value for name, value in changes.items()) for cells in rows.values()):
                    raise Unsupported('parameters.change after a configuration row')
                late |= set(changes)
                continue
            raw.update(changes)
        elif command['command'] == 'config.row':
            rows[made['name']] = {**rows.get(made.get('from'), {}), **made.get('values', {})}
        elif command['command'] == 'timeline.suppress':
            off[made['feature']] = made['suppressed']
    if rows and str(row) not in rows:
        raise Unsupported(f'no configuration row {row!r}')
    chosen = rows.get(str(row), {})
    if any('param:' + name not in chosen for name in late):
        raise Unsupported('parameters.change after a configuration row, of a parameter this row does not set')
    raw.update({name[6:]: value for name, value in chosen.items() if name.startswith('param:')})
    raw.update(sent or {})

    values, waiting, missing = {}, {name for name in raw if name not in texts}, None
    while waiting:
        solved = set()
        for name in waiting:
            try:
                values[name] = number(raw[name], values)
                solved.add(name)
            except NameError as error:
                missing = error
        if not solved:
            raise Unsupported(f'parameters {sorted(waiting)[:4]}: {missing}')
        waiting -= solved

    for column in {column for made in rows.values() for column in made if column.startswith('suppress:')}:
        off[column[9:]] = str(chosen.get(column, False)).lower() == 'true'

    def holds(test):
        kind = test['type']
        if kind == 'always':
            return True
        if kind == 'not':
            return not holds(test['condition'])
        if kind in ('all', 'any'):
            return (all if kind == 'all' else any)(holds(item) for item in test['conditions'])
        name = test['parameter']
        if name in texts:
            same = str(raw[name]) == str(test['expression'])
            if test['operator'] not in ('eq', 'ne'):
                raise Unsupported(f'text rule {test["operator"]}')
            return same == (test['operator'] == 'eq')
        a, b = values[name], number(test['expression'], values)
        return {'eq': abs(a - b) < NEAR, 'ne': abs(a - b) >= NEAR, 'gt': a > b + NEAR, 'ge': a >= b - NEAR,
                'lt': a < b - NEAR, 'le': a <= b + NEAR}[test['operator']]

    for command in commands:
        if command['command'] == 'config.rule':
            for rule in command['params']['rules']:
                effect = rule['effect']
                if effect['type'] == 'drive_suppression':
                    if holds(rule['condition']):
                        off[effect['feature']] = effect['value']
                elif effect['type'] not in ('allow_parameter_values', 'parameter_range'):      # these two only refuse a value
                    raise Unsupported(f'rule effect {effect["type"]}')
    return values, off


# ---- vectors and spans (sorted lists of (from, to) along a line) ----

def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def less(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def unit(a):
    size = math.sqrt(dot(a, a))
    return tuple(x / size for x in a)


def along(point, direction, distance):
    return tuple(p + d * distance for p, d in zip(point, direction))


def union(spans):
    out = []
    for low, high in sorted(spans):
        if out and low <= out[-1][1]:
            out[-1] = (out[-1][0], max(high, out[-1][1]))
        else:
            out.append((low, high))
    return out


def minus(spans, cuts):
    """`cuts` as `union` returns them: sorted, none touching the next."""
    out = []
    for start, end in spans:
        for low, high in cuts:
            if high <= start:
                continue
            if low >= end:
                break
            if low > start:
                out.append((start, low))
            start = high
        if start < end:
            out.append((start, end))
    return out


def meet(spans, others):
    return [(max(a, c), min(b, d)) for a, b in spans for c, d in others if max(a, c) < min(b, d)]


def _slab(start, step, low, high):
    """Where start + t * step lies between low and high: (t0, t1) or None."""
    if abs(step) < 1e-12:
        return (-FAR, FAR) if low < start < high else None
    a, b = (low - start) / step, (high - start) / step
    return min(a, b), max(a, b)


def _roots(a, b, c):
    if abs(a) < 1e-12:
        return [] if abs(b) < 1e-12 else [-c / b]
    inside = b * b - 4 * a * c
    if inside <= 0:
        return []
    root = math.sqrt(inside)
    return sorted(((-b - root) / (2 * a), (-b + root) / (2 * a)))


# ---- solids: `box` is (low corner, high corner), `spans(start, step)` where the line runs inside ----

class Box:
    def __init__(self, low, high):
        self.box = low, high

    def spans(self, start, step):
        low, high = -FAR, FAR
        for i in range(3):
            found = _slab(start[i], step[i], self.box[0][i], self.box[1][i])
            if not found:
                return []
            low, high = max(low, found[0]), min(high, found[1])
        return [(low, high)] if low < high else []


class Cone:
    """A cylinder or a cone frustum: base center, unit axis, height, base radius, top radius."""

    def __init__(self, base, axis, height, base_radius, top_radius):
        self.base, self.axis, self.height, self.radius = base, axis, height, base_radius
        self.slope = (top_radius - base_radius) / height
        reach = [max(base_radius, top_radius) * math.sqrt(max(0.0, 1 - a * a)) for a in axis]
        top = along(base, axis, height)
        self.box = ([min(p, q) - r for p, q, r in zip(base, top, reach)], [max(p, q) + r for p, q, r in zip(base, top, reach)])

    def spans(self, start, step):
        w = less(start, self.base)
        height, rise = dot(w, self.axis), dot(step, self.axis)
        ends = _slab(height, rise, 0.0, self.height)
        if not ends:
            return []
        radius = self.radius + self.slope * height
        a = 1 - rise * rise - (self.slope * rise) ** 2
        b = 2 * (dot(w, step) - height * rise) - 2 * radius * self.slope * rise
        c = dot(w, w) - height * height - radius * radius
        cuts = [ends[0], *(t for t in _roots(a, b, c) if ends[0] < t < ends[1]), ends[1]]
        inside = []
        for low, high in zip(cuts, cuts[1:]):
            t = (low + high) / 2
            if low < high and a * t * t + b * t + c < 0:
                inside.append((low, high))
        return inside


class Ball:
    def __init__(self, center, radius):
        self.center, self.radius = center, radius
        self.box = [x - radius for x in center], [x + radius for x in center]

    def spans(self, start, step):
        w = less(start, self.center)
        found = _roots(1.0, 2 * dot(w, step), dot(w, w) - self.radius ** 2)
        return [tuple(found)] if found else []


class Prism:
    """A closed outline (edges in the sketch's own x and y) pushed along the sketch normal from `low` to `high`."""

    def __init__(self, frame, edges, low, high):
        self.origin, self.x, self.y, self.normal = frame
        self.edges, self.low, self.high = edges, min(low, high), max(low, high)
        across, up = [p[0] for e in edges for p in e], [p[1] for e in edges for p in e]
        corners = [along(along(along(self.origin, self.x, u), self.y, v), self.normal, z)
                   for u in (min(across), max(across)) for v in (min(up), max(up)) for z in (self.low, self.high)]
        self.box = [min(c[i] for c in corners) for i in range(3)], [max(c[i] for c in corners) for i in range(3)]

    def spans(self, start, step):
        w = less(start, self.origin)
        ends = _slab(dot(w, self.normal), dot(step, self.normal), self.low, self.high)
        if not ends:
            return []
        u, v, du, dv = dot(w, self.x), dot(w, self.y), dot(step, self.x), dot(step, self.y)
        if abs(du) < NEAR and abs(dv) < NEAR:
            return [ends] if _enclosed(self.edges, u, v) else []
        found = []
        for (a, b), (c, d) in self.edges:
            first, second = du * (b - v) - dv * (a - u), du * (d - v) - dv * (c - u)
            if (first > 0) != (second > 0):
                share = first / (first - second)
                found.append(((a + share * (c - a) - u) * du + (b + share * (d - b) - v) * dv) / (du * du + dv * dv))
        found.sort()
        if len(found) % 2:
            raise Unsupported('an open outline')
        return meet([pair for pair in zip(found[::2], found[1::2]) if pair[0] < pair[1]], [ends])


class Lathe:
    """An outline turned once around an axis through the origin: edges as (along the axis, from the axis)."""

    def __init__(self, axis, edges):
        self.axis = axis
        side = 1 if sum(p[1] for e in edges for p in e) >= 0 else -1
        self.edges = [((a, b * side), (c, d * side)) for (a, b), (c, d) in edges]
        low, high = min(p[0] for e in edges for p in e), max(p[0] for e in edges for p in e)
        widest = max(abs(p[1]) for e in edges for p in e)
        reach = [widest * math.sqrt(max(0.0, 1 - a * a)) for a in axis]
        self.box = ([min(low * a, high * a) - r for a, r in zip(axis, reach)], [max(low * a, high * a) + r for a, r in zip(axis, reach)])

    def spans(self, start, step):
        height, rise = dot(start, self.axis), dot(step, self.axis)
        ww, wd = dot(start, start), dot(start, step)
        cuts = []
        for (a, b), (c, d) in self.edges:
            if abs(a - c) < 1e-12:
                if abs(rise) > 1e-12:
                    cuts.append((a - height) / rise)
                continue
            slope = (d - b) / (c - a)
            radius = b + slope * (height - a)
            cuts += [t for t in _roots(1 - rise * rise - (slope * rise) ** 2, 2 * (wd - height * rise) - 2 * radius * slope * rise,
                                       ww - height * height - radius * radius)
                     if min(a, c) - 1e-6 <= height + t * rise <= max(a, c) + 1e-6]
        cuts.sort()
        inside = []
        for low, high in zip(cuts, cuts[1:]):
            if high - low < NEAR:
                continue
            t = (low + high) / 2                              # the middle of a piece says whether the whole piece is inside
            x = height + t * rise
            radius = math.sqrt(max(0.0, ww + 2 * t * wd + t * t - x * x))
            if sum((a > x) != (c > x) and b + (x - a) * (d - b) / (c - a) > radius for (a, b), (c, d) in self.edges) % 2:
                inside.append((low, high))
        return union(inside)


class Moved:
    def __init__(self, solid, by):
        self.solid, self.by = solid, by
        self.box = tuple([x + b for x, b in zip(corner, by)] for corner in solid.box)

    def spans(self, start, step):
        return self.solid.spans(less(start, self.by), step)


class Turned:
    """A solid turned around an axis through the origin."""

    def __init__(self, solid, axis, angle):
        self.solid, self.axis, self.angle = solid, axis, angle
        low, high = solid.box
        corners = [_turn((x, y, z), axis, angle) for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])]
        self.box = [min(c[i] for c in corners) for i in range(3)], [max(c[i] for c in corners) for i in range(3)]

    def spans(self, start, step):
        return self.solid.spans(_turn(start, self.axis, -self.angle), _turn(step, self.axis, -self.angle))


def _turn(point, axis, angle):
    side, height = cross(axis, point), dot(axis, point) * (1 - math.cos(angle))
    return tuple(p * math.cos(angle) + s * math.sin(angle) + a * height for p, s, a in zip(point, side, axis))


def _enclosed(edges, u, v):
    met = [a + (v - b) * (c - a) / (d - b) > u for (a, b), (c, d) in edges if (b > v) != (d > v)]
    if len(met) % 2:
        raise Unsupported('an open outline')
    return sum(met) % 2 == 1


def _circle_through(p, q, r):
    double = 2 * (p[0] * (q[1] - r[1]) + q[0] * (r[1] - p[1]) + r[0] * (p[1] - q[1]))
    if abs(double) < 1e-12:
        raise Unsupported('an arc whose three points lie on a line')
    s = [x * x + y * y for x, y in (p, q, r)]
    return ((s[0] * (q[1] - r[1]) + s[1] * (r[1] - p[1]) + s[2] * (p[1] - q[1])) / double,
            (s[0] * (r[0] - q[0]) + s[1] * (p[0] - r[0]) + s[2] * (q[0] - p[0])) / double)


def _arc(start, end, through=None, center=None, clockwise=False):
    """The arc as a chain of edges."""
    turn = 2 * math.pi
    center = center or _circle_through(start, through, end)
    radius = math.dist(center, start)

    def angle(p):
        return math.atan2(p[1] - center[1], p[0] - center[0])

    first = angle(start)
    sweep = (angle(end) - first) % turn
    if through is not None:
        if (angle(through) - first) % turn > sweep:
            sweep -= turn
    else:
        sweep = sweep or turn
        if clockwise:
            sweep -= turn
    pieces = max(4, int(abs(sweep) / turn * SIDES) + 1)
    share = pieces * abs(sweep / pieces / math.sin(sweep / pieces))
    radius *= (math.sqrt(1 + (pieces - 2) * share) - 1) / (pieces - 2)        # the ends stay, the points between keep the area of the sector
    points = [start, *((center[0] + radius * math.cos(first + sweep * i / pieces), center[1] + radius * math.sin(first + sweep * i / pieces))
                       for i in range(1, pieces)), end]
    return list(zip(points, points[1:]))


# ---- the recipe ----

class Sketch:
    def __init__(self, frame, off):
        self.frame, self.off = frame, off
        self.edges, self.points, self.ends, self.paths, self.count = [], [], {}, {}, Counter()

    def world(self, p):
        return along(along(self.frame[0], self.frame[1], p[0]), self.frame[2], p[1])

    def add(self, letter, given, start, end, edges):
        """One curve: later curves name its ends ("l3.end"), a path names the curve itself."""
        self.count[letter] += 1
        name = given or f'{letter}{self.count[letter]}'
        self.ends[name + '.start'], self.ends[name + '.end'] = start, end
        self.paths[name] = [e for e in edges if math.dist(*e) > NEAR]
        self.edges += self.paths[name]


def _timeline(commands):
    """The commands in timeline order: what follows timeline.roll_to stands right after the feature it names."""
    out, at = [], None
    for command in commands:
        if command['command'] == 'timeline.roll_to':
            at = max(i for i, made in enumerate(out) if made['params'].get('name') == command['params']['feature']) + 1
        elif command['command'] == 'timeline.roll_to_end':
            at = None
        elif at is None:
            out.append(command)
        else:
            out.insert(at, command)
            at += 1
    return out


class Model:
    def __init__(self, commands, row=None, sent=None):
        self.values, self.off = resolve(commands, row, sent)
        self.bodies = {}               # body name -> [(operation, solid)] in the recipe's order
        self.notes = set()
        self.made = {}                 # feature -> [(solid, operation, targets, body name)], for patterns
        self.sketches, self.last = {}, None
        for command in _timeline(commands):
            kind, params = command['command'], command['params']
            if kind in SILENT or kind.startswith('solid.') and self.off.get(params.get('name')):
                continue
            if kind not in KNOWN:
                raise Unsupported(kind)
            if unknown := set(params) - KNOWN[kind]:
                raise Unsupported(f'{kind} with {sorted(unknown)[0]!r}')
            try:
                (self._sketch if kind.startswith('sketch.') else self._solid)(kind, params)
            except (LookupError, TypeError, ArithmeticError, NameError) as error:
                raise Unsupported(f'{kind} {params.get("name", "")}: {type(error).__name__} {error}') from None

    def number(self, value):
        return number(value, self.values)

    def triple(self, value):
        return tuple(self.number(item) for item in value)

    def direction(self, value):
        return AXES[value.upper()] if isinstance(value, str) else unit(self.triple(value))

    # -- sketches

    def _sketch(self, kind, params):
        if kind == 'sketch.create':
            plane = params['plane']
            if isinstance(plane, dict):
                x, y = unit(self.triple(plane['x_dir'])), unit(self.triple(plane['y_dir']))
                frame = self.triple(plane['origin']), x, y, cross(x, y)
            else:
                x, y, normal = PLANES[plane]
                frame = along((0.0, 0.0, 0.0), normal, self.number(params.get('offset', 0))), x, y, normal
            self.last = self.sketches[params['name']] = Sketch(frame, self.off.get(params['name'], False))
            return
        sketch = self.last

        def at(point):      # rounded, so ends that two expressions compute meet
            return sketch.ends[point] if isinstance(point, str) else tuple(round(self.number(item), 7) for item in point)

        if kind == 'sketch.line':
            points = [at(point) for point in params['points']]
            points += points[:1] if params.get('closed') else []
            for i, (start, end) in enumerate(zip(points, points[1:])):
                sketch.add('l', params['ids'][i] if params.get('ids') else None, start, end, [(start, end)])
        elif kind == 'sketch.arc.three_point':
            start, through, end = at(params['start']), at(params['through']), at(params['end'])
            sketch.add('a', params.get('id'), start, end, _arc(start, end, through=through))
        elif kind == 'sketch.arc.center_point':
            start, end = at(params['start']), at(params['end'])
            sketch.add('a', params.get('id'), start, end, _arc(start, end, center=at(params['center']), clockwise=params.get('clockwise')))
        elif kind == 'sketch.circle.center':
            center, step = at(params['center']), 2 * math.pi / SIDES
            radius = self.number(params['diameter']) / 2 * math.sqrt(step / math.sin(step))         # the polygon keeps the circle's area
            points = [(center[0] + radius * math.cos(step * i), center[1] + radius * math.sin(step * i)) for i in range(SIDES)]
            sketch.edges += list(zip(points, points[1:] + points[:1]))
        elif kind == 'sketch.point':
            sketch.points.append(at(params['point']))
        elif kind == 'sketch.fillet':
            for point in () if sketch.off else params['points']:
                self._fillet(sketch, at(point), self.number(params['radius']))

    def _fillet(self, sketch, corner, radius):
        """Round the corner between two straight edges."""
        meeting = [edge for edge in sketch.edges if any(math.dist(end, corner) < 1e-6 for end in edge)]
        ways, far = [], []
        for edge in meeting:
            other = max(edge, key=lambda end: math.dist(end, corner))
            far.append(other)
            ways.append(tuple((a - b) / math.dist(other, corner) for a, b in zip(other, corner)))
        if radius <= 0:
            return
        half = math.acos(max(-1.0, min(1.0, ways[0][0] * ways[1][0] + ways[0][1] * ways[1][1]))) / 2 if len(ways) == 2 else 0.0
        if half > NEAR and math.pi / 2 - half < 1e-6:
            return                                                   # no corner
        if half <= NEAR or radius / math.tan(half) > min(math.dist(end, corner) for end in far) + 1e-6:
            self.notes.add('a sketch fillet that does not fit two straight edges is left square')
            return
        reach = radius / math.tan(half)
        start, end = (tuple(c + w * reach for c, w in zip(corner, way)) for way in ways)
        middle = unit((ways[0][0] + ways[1][0], ways[0][1] + ways[1][1], 0.0))[:2]
        center = tuple(c + m * radius / math.sin(half) for c, m in zip(corner, middle))
        through = tuple(c - m * radius for c, m in zip(center, middle))
        new = [(far[0], start), *_arc(start, end, through=through, center=center), (end, far[1])]
        sketch.edges = [edge for edge in sketch.edges if edge not in meeting] + [edge for edge in new if math.dist(*edge) > NEAR]

    # -- solids

    def _solid(self, kind, params):
        name = params.get('name')
        if kind == 'solid.pattern.rectangular':
            return self._pattern(params)
        if kind == 'solid.pattern.circular':
            return self._ring(params)
        sketch = self.sketches[params['sketch']] if 'sketch' in params else self.last
        if (kind in ('solid.extrude', 'solid.revolve', 'solid.sweep') or 'sketch' in params) and sketch.off:
            return None
        if kind == 'solid.hole':
            for solid in self._hole(params):
                self._do(name, solid, 'cut', params.get('targets'), None)
            return None
        builders = {'solid.box': self._box, 'solid.cylinder': self._cone, 'solid.cone': self._cone, 'solid.sphere': self._ball,
                    'solid.extrude': self._extrude, 'solid.revolve': self._revolve, 'solid.pipe': self._pipe, 'solid.sweep': self._sweep}
        operation = params.get('operation') or ('new' if not self.bodies or params.get('body_name') else 'add')
        targets = params.get('targets')
        made = builders[kind](params, sketch)
        if not made:
            self.notes.add(f'{name} has no size and is left out')
        for solid in made:
            self._do(name, solid, operation, targets, params.get('body_name'))
            if operation == 'new':                                   # further pieces of one feature belong to the body the first one made
                operation, targets = 'add', [params.get('body_name') or next(reversed(self.bodies))]
        return None

    def _box(self, params, _):
        corner = self.triple(params['corner'])
        other = tuple(c + self.number(params[side]) for c, side in zip(corner, ('length', 'width', 'height')))
        solid = Box([min(a, b) for a, b in zip(corner, other)], [max(a, b) for a, b in zip(corner, other)])
        return [solid] if all(high - low > NEAR for low, high in zip(*solid.box)) else []

    def _cone(self, params, _):
        base, height = self.triple(params.get('base', (0, 0, 0))), self.number(params['height'])
        axis = self.direction(params.get('axis', 'Z'))
        if height < 0:
            axis, height = tuple(-a for a in axis), -height
        bottom = self.number(params['diameter']) / 2
        top = self.number(params['top_diameter']) / 2 if 'top_diameter' in params else bottom
        return [Cone(base, axis, height, bottom, top)] if height > 0 and max(bottom, top) > 0 else []

    def _ball(self, params, _):
        return [Ball(self.triple(params['center']), self.number(params['radius']) if 'radius' in params else self.number(params['diameter']) / 2)]

    def _extrude(self, params, sketch):
        distance = self.number(params['distance'])
        if not distance or not sketch.edges:
            return []
        start = -distance / 2 if params.get('direction') == 'symmetric' else 0.0
        return [Prism(sketch.frame, sketch.edges, start, start + distance)]

    def _revolve(self, params, sketch):
        if 'angle' in params and abs(self.number(params['angle']) - 2 * math.pi) > 1e-6:
            raise Unsupported('solid.revolve of less than one turn')
        axis = self.direction(params['axis'])

        def turned(point):
            place = sketch.world(point)
            height = dot(place, axis)
            side = less(place, along((0.0, 0.0, 0.0), axis, height))
            sign = max(side, key=abs)
            return height, math.copysign(math.sqrt(dot(side, side)), sign) if abs(sign) > NEAR else 0.0

        return [Lathe(axis, [(turned(a), turned(b)) for a, b in sketch.edges])]

    def _path(self, params):
        path = self.sketches[params['path_sketch']]
        return path, [(path.world(a), path.world(b)) for name in params['path'] for a, b in path.paths[name]]

    def _pipe(self, params, _):
        radius, out = self.number(params['diameter']) / 2, []
        for i, (start, end) in enumerate(self._path(params)[1]):
            if i:
                out.append(Ball(start, radius))                      # closes the wedge between two straight pieces of a bend
            out.append(Cone(start, unit(less(end, start)), math.dist(start, end), radius, radius))
        return out

    def _sweep(self, params, sketch):
        path, pieces = self._path(params)
        normal, first = path.frame[3], pieces[0]
        across = cross(normal, unit(less(first[1], first[0])))
        section = [tuple((dot(less(sketch.world(p), first[0]), normal), dot(less(sketch.world(p), first[0]), across)) for p in edge)
                   for edge in sketch.edges]
        reach = max(abs(p[1]) for edge in section for p in edge) * math.pi / SIDES / 2        # half the wedge between two pieces of a bend
        out = []
        for i, (start, end) in enumerate(pieces):
            step = unit(less(end, start))
            out.append(Prism((start, normal, cross(normal, step), step), section, -reach if i else 0.0,
                             math.dist(start, end) + (reach if i < len(pieces) - 1 else 0.0)))
        return out

    def _hole(self, params):
        if 'diameter' in params:
            bore = self.number(params['diameter']) / 2
        elif params.get('thread') in TAP_DRILL:
            bore = TAP_DRILL[params['thread']] / 2
        else:
            raise Unsupported(f'a hole of thread {params.get("thread")}')
        depth = self.number(params['depth']) if 'depth' in params else 1e4
        if 'position' in params:
            places, axis = [self.triple(params['position'])], self.direction(params['direction'])
        else:
            sketch = self.sketches[params['sketch']]
            places, axis = [sketch.world(p) for p in sketch.points], tuple(-n for n in sketch.frame[3])
        out = []
        for place in places:
            out.append(Cone(place, axis, depth, bore, bore))
            if params.get('type') == 'counterbore':
                wide = self.number(params['cb_diameter']) / 2
                out.append(Cone(place, axis, self.number(params['cb_depth']), wide, wide))
            elif params.get('type') == 'countersink':
                wide, angle = self.number(params['cs_diameter']) / 2, self.number(params['cs_angle'])
                angle = angle if angle < 2 * math.pi else math.radians(angle)
                out.append(Cone(place, axis, (wide - bore) / math.tan(angle / 2), wide, bore))
        return out

    def _pattern(self, params):
        steps = []
        for axis in ('1', '2'):
            if 'dir' + axis in params:
                spacing = self.number(params['spacing' + axis])
                way = self.direction(params['dir' + axis])
                steps.append([tuple(w * spacing * i for w in way) for i in range(round(self.number(params['count' + axis])))])
            else:
                steps.append([(0.0, 0.0, 0.0)])
        moves = [tuple(x + y for x, y in zip(a, b)) for a in steps[0] for b in steps[1]][1:]
        for feature in params.get('features', []):
            for solid, operation, targets, body in list(self.made.get(feature, [])):
                for move in moves:
                    self._do(params['name'], Moved(solid, move), 'add' if operation == 'new' else operation, targets, body)
        for body in params.get('bodies', []):
            if body in self.bodies:
                for i, move in enumerate(moves):
                    self.bodies[f'{body} #{i + 2}'] = [(operation, Moved(solid, move)) for operation, solid in self.bodies[body]]

    def _ring(self, params):
        """Copies around an axis through the origin, spread over the whole turn."""
        angle = params.get('angle', 360)                             # a bare number is in degrees here
        if not isinstance(angle, (int, float)) or angle != 360:
            raise Unsupported(f'a circular pattern over {angle}')
        count, axis = round(self.number(params['count'])), self.direction(params['axis'])
        for feature in params['features']:
            for solid, operation, targets, body in list(self.made.get(feature, [])):
                for i in range(1, count):
                    self._do(params['name'], Turned(solid, axis, 2 * math.pi * i / count), 'add' if operation == 'new' else operation, targets, body)

    def _do(self, feature, solid, operation, targets, body):
        self.made.setdefault(feature, []).append((solid, operation, targets, body))
        if operation == 'new':
            self.bodies.setdefault(body or f'Body{len(self.bodies) + 1}', []).append(('add', solid))
        elif operation in ('add', 'join'):
            found = [name for name in targets or () if name in self.bodies]
            if len(found) > 1:
                raise Unsupported('a feature that joins two bodies')
            if targets and not found:
                self.notes.add(f'{feature} is left out: its body {targets[0]!r} is not there')
                return
            if not self.bodies:
                self.bodies[body or 'Body1'] = [('add', solid)]
                return
            if not found and len(self.bodies) > 1 and body not in self.bodies:
                self.notes.add('a feature that names no body is added to the last one')
            name = found[0] if found else body if body in self.bodies else next(reversed(self.bodies))
            self.bodies[name].append(('add', solid))
        elif operation in ('cut', 'intersect'):
            for name in targets or list(self.bodies):
                if name in self.bodies:
                    self.bodies[name].append((operation, solid))
        else:
            raise Unsupported(f'operation {operation}')

    # -- the measurement

    def volumes(self, lines=LINES, known=None):
        """`known` keeps the volumes already measured, for bodies that several codes share."""
        known = {} if known is None else known
        out = {}
        for name, steps in self.bodies.items():
            mark = lines, _mark(steps)
            if mark not in known:
                known[mark] = _volume(steps, lines)
            out[name] = known[mark]
        return out


def _mark(value):
    """Everything a solid is made of, as one key."""
    if isinstance(value, (list, tuple)):
        return tuple(_mark(item) for item in value)
    return (type(value).__name__, _mark(list(vars(value).values()))) if hasattr(value, '__dict__') else value


def _volume(steps, lines):
    boxes = [solid.box for operation, solid in steps if operation == 'add']
    low = [min(box[0][i] for box in boxes) for i in range(3)]
    size = [max(box[1][i] for box in boxes) - low[i] for i in range(3)]
    way = max(range(3), key=lambda i: size[i])                                 # along the longest side: the fewest empty lines
    u, v = (i for i in range(3) if i != way)
    step = tuple(1.0 if i == way else 0.0 for i in range(3))
    ready = [(operation, solid.spans, solid.box[0][u], solid.box[1][u], solid.box[0][v], solid.box[1][v]) for operation, solid in steps]
    total = 0.0
    for i in range(lines):
        start = list(low)
        start[u] += size[u] * ((0.5 + i * 0.7548776662466927) % 1)             # an even spread for any number of lines (R2 sequence)
        start[v] += size[v] * ((0.5 + i * 0.5698402909980532) % 1)
        a, b = start[u], start[v]
        inside, cuts = [], []
        for operation, spans, low_u, high_u, low_v, high_v in ready:
            hit = low_u < a < high_u and low_v < b < high_v
            if operation == 'cut':
                if hit and inside:
                    cuts += spans(start, step)                                # a row of cuts is taken away at once
                continue
            if cuts:
                inside, cuts = minus(inside, union(cuts)), []
            found = spans(start, step) if hit else []
            if operation == 'add':
                inside = union(inside + found) if found else inside
            else:
                inside = meet(inside, found)
        if cuts:
            inside = minus(inside, union(cuts))
        total += sum(high - near for near, high in inside)
    return total / lines * size[u] * size[v]
