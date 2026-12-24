"""What SolidCraft would measure on a milled part, worked out from its recipe without a CAD kernel.

For designs made of polygons extruded from the XY plane, boxes, cylinders and cones along X, Y or Z, and plates that are one YZ or XZ polygon
with rounded corners, extruded, or two of them intersected. Every surface of every step is
sampled: where one side of it is material and the other is not, the finished part has a face there. Any other command that makes geometry
raises, so nothing is passed over. The volume is exact as long as the holes do not meet each other.
"""
import json
import math
import re

SHAPES = {'solid.extrude', 'solid.box', 'solid.cylinder', 'solid.cone', 'solid.thread'}
EPS = 1e-4
ANGLES = [2 * math.pi * (i + .5) / 16 for i in range(16)]
RINGS = (.12, .37, .61, .84, .93, .98)
GRID = [(i + .5) / 23 for i in range(23)]


def number(value, names):
    return float(eval(value, {'__builtins__': {}, 'sqrt': math.sqrt}, names)) if isinstance(value, str) else float(value)


class Prism:
    """A closed polygon in XY between two heights."""

    def __init__(self, points, low, high):
        self.points, self.low, self.high = points, low, high

    def sides(self):
        return list(zip(self.points, self.points[1:] + self.points[:1]))

    def holds(self, p):
        if not self.low < p[2] < self.high:
            return False
        inside = False
        for (x1, y1), (x2, y2) in self.sides():
            if (y1 > p[1]) != (y2 > p[1]) and p[0] < x1 + (p[1] - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
        return inside

    def surfaces(self):
        """(normal, sample points) of every flat side."""
        for (x1, y1), (x2, y2) in self.sides():
            size = math.hypot(x2 - x1, y2 - y1)
            normal = ((y2 - y1) / size, (x1 - x2) / size, 0.0)
            yield normal, [(x1 + s * (x2 - x1), y1 + s * (y2 - y1), self.low + h * (self.high - self.low)) for s in GRID for h in GRID]
        xs, ys = zip(*self.points)
        flat = [(min(xs) + u * (max(xs) - min(xs)), min(ys) + v * (max(ys) - min(ys))) for u in GRID for v in GRID]
        for z in (self.low, self.high):
            yield (0.0, 0.0, 1.0), [(x, y, z) for x, y in flat if self.holds((x, y, (self.low + self.high) / 2))]

    def section(self, z, y):
        """The x interval at this height and y."""
        if not self.low < z < self.high:
            return None
        cuts = sorted(x1 + (y - y1) * (x2 - x1) / (y2 - y1) for (x1, y1), (x2, y2) in self.sides() if (y1 > y) != (y2 > y))
        return (cuts[0], cuts[-1]) if cuts else None

    def stations(self, k):
        return [self.low, self.high] if k == 2 else [p[k] for p in self.points]


class Profile:
    """A closed polygon in YZ (axis X) or XZ (axis Y), extruded along that axis. A rounded corner stands between a flat top and an upright side."""

    def __init__(self, k, points, low, high):
        self.k, self.points, self.low, self.high, self.rounded = k, points, low, high, []

    def round_off(self, index, r):
        """The corner point `index`, with two sides that go left or right and down."""
        (u, z), others = self.points[index], [self.points[index - 1], self.points[(index + 1) % len(self.points)]]
        side = next(p for p in others if abs(p[1] - z) < 1e-9)
        down = next(p for p in others if abs(p[0] - u) < 1e-9)
        assert down[1] < z
        self.rounded.append((u + math.copysign(r, side[0] - u), z - r, r, math.copysign(1, u - side[0])))

    def place(self, along, u, z):
        return (along, u, z) if self.k == 0 else (u, along, z)

    def section(self, z):
        """The interval of its own coordinate at this height."""
        cuts = sorted(u1 + (z - z1) * (u2 - u1) / (z2 - z1) for (u1, z1), (u2, z2) in zip(self.points, self.points[1:] + self.points[:1])
                      if (z1 > z) != (z2 > z))
        if not cuts:
            return None
        low, high = cuts[0], cuts[-1]
        for u, middle, r, side in self.rounded:
            if z > middle:
                reach = u + side * math.sqrt(max(0.0, r * r - (z - middle) ** 2))
                low, high = (low, min(high, reach)) if side > 0 else (max(low, reach), high)
        return low, high

    def holds(self, p):
        inside = self.section(p[2])
        return self.low < p[self.k] < self.high and inside is not None and inside[0] < p[1 - self.k] < inside[1]

    def surfaces(self):
        alongs = [self.low + h * (self.high - self.low) for h in GRID]
        for (u1, z1), (u2, z2) in zip(self.points, self.points[1:] + self.points[:1]):
            size = math.hypot(u2 - u1, z2 - z1)
            yield self.place(0.0, (z2 - z1) / size, (u1 - u2) / size), [self.place(a, u1 + s * (u2 - u1), z1 + s * (z2 - z1)) for s in GRID for a in alongs]
        us, zs = zip(*self.points)
        flat = [(min(us) + u * (max(us) - min(us)), min(zs) + v * (max(zs) - min(zs))) for u in GRID for v in GRID]
        for a in (self.low, self.high):
            yield self.place(1.0, 0.0, 0.0), [self.place(a, u, z) for u, z in flat if self.holds(self.place((self.low + self.high) / 2, u, z))]

    def arcs(self):
        """(center, radius, points just inside, points just outside) of each rounded corner."""
        for u, z, r, side in self.rounded:
            spots = [(a, angle) for a in (self.low + h * (self.high - self.low) for h in GRID) for angle in ANGLES if angle < math.pi / 2]
            yield self.place(0.0, u, z), r, *([self.place(a, u + side * (r + off) * math.cos(t), z + (r + off) * math.sin(t)) for a, t in spots]
                                              for off in (-EPS, EPS))

    def stations(self, k):
        return [self.low, self.high] if k == self.k else [p[0 if k == 1 - self.k else 1] for p in self.points]


def after(inside, adds, held):
    """Whether a point is material after a step: `adds` is True for new material, False for a cut, None for an intersection."""
    if adds is None:
        return inside and held
    return adds if held else inside


class Round:
    """A cylinder or cone from `base` along axis `k`; the diameter runs from d0 to d1."""

    def __init__(self, base, k, height, d0, d1):
        self.base, self.k, self.height, self.r0, self.r1 = base, k, height, d0 / 2, d1 / 2
        self.others = [i for i in range(3) if i != k]

    def radius(self, along):
        return self.r0 + (self.r1 - self.r0) * along / self.height

    def holds(self, p):
        along = p[self.k] - self.base[self.k]
        return 0 < along < self.height and math.hypot(*(p[i] - self.base[i] for i in self.others)) < self.radius(along)

    def point(self, along, r, angle):
        p = [0.0] * 3
        p[self.k] = self.base[self.k] + along
        p[self.others[0]] = self.base[self.others[0]] + r * math.cos(angle)
        p[self.others[1]] = self.base[self.others[1]] + r * math.sin(angle)
        return tuple(p)

    def surfaces(self):
        """Its two flat ends."""
        normal = tuple(1.0 if i == self.k else 0.0 for i in range(3))
        for along, r in ((0.0, self.r0), (self.height, self.r1)):
            yield normal, [self.point(along, f * r, a) for f in RINGS for a in ANGLES]

    def wall(self):
        return [(along * self.height, a) for along in GRID for a in ANGLES]


class Part:
    def __init__(self, recipe, configuration, parameters):
        commands = json.loads(recipe.read_text())['commands']
        texts = {c['params']['name'] for c in commands if c['command'] == 'parameters.add' and c['params']['unit'] == 'text'}
        values = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
        row = next(c['params'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == configuration)['values']
        values.update({k[6:]: v for k, v in row.items() if k.startswith('param:')})
        values.update(parameters)
        names = {k: float(v) for k, v in values.items() if k not in texts}
        at = lambda v: number(v, names)
        off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}
        self.steps, self.rounds, self.threads, self.body = [], {}, [], None
        points = plane = None
        for c in commands:
            kind, p = c['command'], c['params']
            if kind == 'sketch.line':
                if not p.get('closed'):
                    raise ValueError('an open sketch')
                points = [(at(x), at(y)) for x, y in p['points']]
                fillets = []
            elif kind == 'sketch.create':
                plane, offset = p['plane'], at(p.get('offset', 0))
                if plane == 'XY' and offset:
                    raise ValueError('not evaluated here: a sketch off its plane')
            elif kind == 'sketch.fillet' and plane != 'XY':
                fillets = [(int(re.fullmatch(r'l([0-9]+)[.]end', name)[1]), at(p['radius'])) for name in p['points']]
            elif kind.startswith('sketch.') and kind != 'sketch.finish':
                raise ValueError('not evaluated here: ' + kind)
            if not kind.startswith('solid.') or p['name'] in off:
                continue
            if kind not in SHAPES:
                raise ValueError('not evaluated here: ' + kind)
            if kind == 'solid.thread':
                self.threads.append((p, at(p['length'])))
                continue
            if kind == 'solid.extrude' and plane == 'XY':
                shape = Prism(points, 0.0, at(p['distance']))
            elif kind == 'solid.extrude':                            # the second coordinate of an XZ sketch points down
                shape = Profile(1 if plane == 'XZ' else 0, [(u, v if plane == 'YZ' else -v) for u, v in points],
                                offset, offset + at(p['distance']))
                for index, r in fillets:
                    shape.round_off(index % len(points), r)
            elif kind == 'solid.box':
                low = [at(v) for v in p['corner']]
                high = [a + at(p[side]) for a, side in zip(low, ('length', 'width', 'height'))]
                shape = Prism([(low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1])], low[2], high[2])
            else:
                shape = Round([at(v) for v in p['base']], 'XYZ'.index(p['axis']), at(p['height']), at(p['diameter']),
                              at(p.get('top_diameter', p['diameter'])))
                self.rounds[p['name']] = shape
            self.body = p.get('body_name', self.body)
            self.steps.append(({'cut': False, 'intersect': None}.get(p['operation'], True), shape))

    def solid(self, p):
        inside = False
        for adds, shape in self.steps:
            inside = after(inside, adds, shape.holds(p))
        return inside

    def faces(self):
        out = []
        for _, shape in self.steps:
            for normal, samples in shape.surfaces():
                seen = {1: [], -1: []}
                for p in samples:
                    ahead, behind = (self.solid(tuple(a + side * EPS * n for a, n in zip(p, normal))) for side in (1, -1))
                    if ahead != behind:
                        seen[-1 if ahead else 1].append(p)
                for side, exposed in seen.items():
                    if exposed:
                        out.append({'surface_type': 'plane', 'plane_normal': [side * n for n in normal],
                                    'centroid': [sum(v) / len(exposed) for v in zip(*exposed)]})
            if isinstance(shape, Profile):
                for center, radius, within, beyond in shape.arcs():
                    if any(self.solid(a) != self.solid(b) for a, b in zip(within, beyond)):
                        out.append({'surface_type': 'cylinder', 'cylinder': {
                            'radius': radius, 'origin': list(center), 'axis': [1.0 if i == shape.k else 0.0 for i in range(3)]}})
            if isinstance(shape, Round):
                walls = 0
                for along, angle in shape.wall():
                    r = shape.radius(along)
                    walls += self.solid(shape.point(along, r + EPS, angle)) != self.solid(shape.point(along, r - EPS, angle))
                if walls and shape.r0 == shape.r1:
                    out.append({'surface_type': 'cylinder', 'cylinder': {
                        'radius': shape.r0, 'origin': list(shape.base), 'axis': [1.0 if i == shape.k else 0.0 for i in range(3)]}})
                elif walls:
                    out.append({'surface_type': 'cone'})
        return out

    def box(self):
        """Every box and extrusion that adds material counts, whole; an intersection trims what is there."""
        low, high = [math.inf] * 3, [-math.inf] * 3
        for adds, shape in self.steps:
            if adds is False:
                continue
            for k in range(3):
                first, last = min(shape.stations(k)), max(shape.stations(k))
                if adds is None:
                    low[k], high[k] = max(low[k], first), min(high[k], last)
                else:
                    low[k], high[k] = min(low[k], first), max(high[k], last)
        return low, high

    def volume(self):
        return (self._plate() if any(isinstance(s, Profile) for _, s in self.steps) else self._prisms()) - self._holes()

    def _plate(self):
        """One YZ and one XZ profile intersected, in slices: 4000 between the heights where a side or an arc begins."""
        bodies = [s for _, s in self.steps if not isinstance(s, Round)]
        if sorted(type(s).__name__ + str(getattr(s, 'k', '')) for s in bodies) != ['Profile0', 'Profile1'] or [a for a, _ in self.steps[:2]] != [True, None]:
            raise ValueError('not evaluated here: more than two crossed profiles')
        ends = sorted({z for s in bodies for z in s.stations(2)} | {middle for s in bodies for _, middle, _, _ in s.rounded})
        total = 0.0
        for low, high in zip(ends, ends[1:]):
            step = (high - low) / 4000
            for i in range(4000):
                (a, b), (c, d) = (s.section(low + (i + .5) * step) for s in bodies)
                total += (b - a) * (d - c) * step
        return total

    def _prisms(self):
        """The part before its holes: added prisms less the boxes cut from them, by slices in z and strips in y."""
        prisms = [(adds, s) for adds, s in self.steps if isinstance(s, Prism)]
        cuts = [s for adds, s in prisms if not adds]
        zs = sorted({z for _, s in prisms for z in s.stations(2)})
        ys = sorted({y for _, s in prisms for y in s.stations(1)})
        total = 0.0
        for z0, z1 in zip(zs, zs[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                z, width = (z0 + z1) / 2, 0.0
                for y in (y0 + (y1 - y0) * .25, y0 + (y1 - y0) * .75):       # exact: the width is linear in y between the stations
                    whole = [s.section(z, y) for adds, s in prisms if adds]
                    whole = [w for w in whole if w]
                    if not whole:
                        continue
                    low, high = min(w[0] for w in whole), max(w[1] for w in whole)
                    taken = [w for w in (s.section(z, y) for s in cuts) if w]
                    width += (high - low - sum(max(0.0, min(high, b) - max(low, a)) for a, b in taken)) / 2
                total += width * (y1 - y0) * (z1 - z0)
        return total

    def _holes(self):
        """Holes on one axis count once, at the widest."""
        groups = {}
        for s in self.rounds.values():
            groups.setdefault((s.k, *(round(s.base[i], 6) for i in s.others)), []).append(s)
        prisms = [(adds, s) for adds, s in self.steps if not isinstance(s, Round)]
        total = 0.0
        for (k, *_), rounds in groups.items():
            ends = {e for s in rounds for e in (s.base[k], s.base[k] + s.height)} | {e for _, s in prisms for e in s.stations(k)}
            ends = sorted(ends)
            for low, high in zip(ends, ends[1:]):
                middle = list(rounds[0].base)
                middle[k] = (low + high) / 2
                inside = False
                for adds, s in prisms:
                    inside = after(inside, adds, s.holds(middle))
                if inside:
                    total += _widest(rounds, k, low, high)
        return total

    def circles(self):
        """The circular edges of the holes along Z, as model.edges gives them: where a hole meets a flat face, a step or a cone."""
        low, high = (v[2] for v in self.box())
        groups = {}
        for s in self.rounds.values():
            if s.k == 2:
                groups.setdefault(tuple(round(v, 6) for v in s.base[:2]), []).append(s)
        out = []
        for (x, y), rounds in groups.items():
            ends = sorted({low, high} | {z for s in rounds for z in (s.base[2], s.base[2] + s.height) if low < z < high})
            for z in ends:
                sides = [_radius(rounds, z + off) if low < z + off < high else None for off in (-EPS, EPS)]
                sides = [r for r in sides if r]
                if len(sides) == 2 and abs(sides[0] - sides[1]) < 1e-9:
                    continue                                          # one smooth wall
                for r in {round(r, 3) for r in sides}:
                    out.append({'start': [x + r, y, z], 'mid': [x - r, y, z], 'end': [x + r, y, z]})
        return out

    def reply(self):
        """-> (inspect.measure, model.faces, model.threads) as the checks read them."""
        low, high = self.box()
        threads = []
        for p, length in self.threads:
            bore = self.rounds[p['name'].split('_')[1]]          # Thread_<bore>_<size>
            k = bore.k
            if p['from'][k] < 0:
                start = max(bore.base[k], low[k])
            else:
                start = min(bore.base[k] + bore.height, high[k]) - length
            axis = [1.0 if i == k else 0.0 for i in range(3)]
            point = [0.0 if i == k else bore.base[i] for i in range(3)]
            threads.append({'designation': p['designation'], 'axis': axis, 'axis_point': point, 'start': start, 'end': start + length})
        body = {'name': self.body, 'closed': True, 'bbox': {'min': low, 'max': high}, 'volume_mm3': self.volume()}
        return {'bodies': [body]}, self.faces(), threads


def _radius(rounds, z):
    """The radius of the widest of these coaxial rounds along Z at a height, 0 where there is none."""
    return max((s.radius(z - s.base[2]) for s in rounds if s.base[2] < z < s.base[2] + s.height), default=0.0)


def _widest(rounds, k, low, high):
    """The volume of the widest of these coaxial rounds between two places, in 200 steps where one of them is a cone."""
    here = [s for s in rounds if s.base[k] < (low + high) / 2 < s.base[k] + s.height]
    if not here:
        return 0.0
    count = 1 if all(s.r0 == s.r1 for s in here) else 200
    step, total = (high - low) / count, 0.0
    for i in range(count):
        a, b = (max(s.radius(low + (i + j) * step - s.base[k]) for s in here) for j in (0, 1))
        total += math.pi * step * (a * a + a * b + b * b) / 3
    return total


def changed(reply, move):
    """The same part with every point and direction passed through `move`(vector, is a point)."""
    measurement, faces, threads = json.loads(json.dumps(reply))
    box = measurement['bodies'][0]['bbox']
    ends = [move(box[k], True) for k in ('min', 'max')]
    box['min'], box['max'] = [min(p) for p in zip(*ends)], [max(p) for p in zip(*ends)]
    for f in faces:
        if 'plane_normal' in f:
            f['plane_normal'], f['centroid'] = move(f['plane_normal'], False), move(f['centroid'], True)
        if 'cylinder' in f:
            f['cylinder']['origin'], f['cylinder']['axis'] = move(f['cylinder']['origin'], True), move(f['cylinder']['axis'], False)
    for t in threads:
        t['axis_point'], t['axis'] = move(t['axis_point'], True), move(t['axis'], False)
    return measurement, faces, threads


def mirrored(reply, k):
    """Exchanged end for end along axis k, inside the same box."""
    box = reply[0]['bodies'][0]['bbox']
    turn = box['min'][k] + box['max'][k]
    return changed(reply, lambda p, point: [(turn if point else 0) - v if i == k else v for i, v in enumerate(p)])


def codes(generator, valid):
    lines = [(line.startswith('!'), line.lstrip('!').split('#')[0].strip()) for line in (generator.dir / 'codes.txt').read_text().splitlines()]
    return [code for refused, code in lines if code and refused != valid]


def python(generator, code):
    """The checker's answer: (the ordering code it reads, None) or (None, the refusal)."""
    try:
        return generator.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(rhai_reader, generator, code):
    """The code reader's answer, in the same form."""
    design, message = rhai_reader.read(generator.dir, code)
    if design is None:
        return None, message
    return rhai_reader.readers(generator.dir)[design].parse(code)[0]['properties']['part_number'], None


def built(rhai_reader, generator, code):
    """The reply for a code: its design's recipe with the row and the values the code reader gives."""
    return part(rhai_reader, generator, code).reply()


def part(rhai_reader, generator, code):
    design, message = rhai_reader.read(generator.dir, code)
    assert design, message
    reply = rhai_reader.readers(generator.dir)[design].parse(code)[0]
    recipe = generator.dir / f'parametric/{design}/{design}.recipe.json'
    return Part(recipe, reply['configuration'], reply['parameters'])


def thread_picks(recipe):
    """Replays a recipe up to every solid.thread: [(name, the bore walls its point lies on, the thread's size, that bore's diameter)]."""
    names, bores, out = {}, {}, []
    for c in json.loads(recipe.read_text())['commands']:
        p = c['params']
        if c['command'] in ('parameters.add', 'parameters.change') and re.fullmatch(r'-?[0-9.]+', p['expression']):
            names[p['name']] = float(p['expression'])
        elif c['command'] == 'solid.cylinder':
            bores[p['name']] = p
        elif c['command'] == 'solid.thread':
            point = p['faces'][0]['point']
            assert all(isinstance(v, (int, float)) for v in (*point, *p['from'])), p['name']
            walls = []
            for name, b in bores.items():
                k = 'XYZ'.index(b['axis'])
                base = [number(v, names) for v in b['base']]
                away = math.hypot(*(point[i] - base[i] for i in range(3) if i != k))
                if abs(away - number(b['diameter'], names) / 2) < 1e-6 and base[k] < point[k] < base[k] + number(b['height'], names):
                    walls.append(name)
            wanted = p['name'].split('_')[1]
            out.append((p['name'], walls, wanted, number(bores[wanted]['diameter'], names), number(p['length'], names)))
    return out
