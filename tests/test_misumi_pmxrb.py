"""MISUMI indexing plungers (p.1770-1771): printed values, both code readers, the recipes, the check and the codes.

The recipes are evaluated offline: cylinders, boxes, prisms and revolved profiles, with no CAD kernel and nothing from src/check.py.
"""
import copy
import itertools
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_units, registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.pmxrb.indexing-plunger')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGN = {'lever': 'pmxrb-lever', 'fine': 'pmxrb-fine-lever', 'switch': 'pmxrb-switch-lever', 'push': 'pmxrb-push-button', 'plate': 'pmxrb-plate-mounted'}
E = 1e-4
ANGLES = [math.radians(3 + 15 * k) for k in range(24)]
FRAMES = {'X': ((1, 0, 0), (0, 1, 0), (0, 0, 1)), 'Z': ((0, 0, 1), (1, 0, 0), (0, 1, 0))}


def codes(valid=True):
    return [c.code for c in GEN.codes() if c.valid == valid]


def python(code):
    try:
        return GEN.parse(code), None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return ((design, READERS[design].parse(code)[0]), None) if design else (None, message)


def steps_of(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def number(text, values):
    return float(eval(str(text).replace(' mm', ''), {'__builtins__': {}}, {**values, 'sqrt': math.sqrt}))


def combine(frame, a, u, w):
    return tuple(a * p + u * q + w * r for p, q, r in zip(*frame))


def split(frame, p):
    return tuple(sum(a * b for a, b in zip(p, axis)) for axis in frame)


class Turned:
    """A revolved profile: [(low, high, radius at low, radius at high or a function of the place)] along an axis."""

    def __init__(self, axis, origin, parts):
        self.frame, self.o, self.parts = FRAMES[axis], origin, parts
        self.radius = [f if callable(f) else (lambda x, a=a, b=b, f=f, g=g: f + (g - f) * (x - a) / (b - a)) for a, b, f, g in parts]

    def inside(self, p):
        x, u, w = split(self.frame, [a - b for a, b in zip(p, self.o)])
        return any(a < x < b and math.hypot(u, w) < f(x) for (a, b, *_), f in zip(self.parts, self.radius))

    def at(self, x, r, t):
        return tuple(a + b for a, b in zip(self.o, combine(self.frame, x, r * math.cos(t), r * math.sin(t))))

    def flat_faces(self):
        for (a, b, *_), f in zip(self.parts, self.radius):
            for x, inner, side in ((a, a + 1e-9, -1), (b, b - 1e-9, 1)):
                r = f(inner)
                if r > .01:
                    yield tuple(side * c + 0.0 for c in self.frame[0]), [self.at(x, q * r, t) for q in (.02, .3, .6, .8, .9, .97, .995) for t in ANGLES]

    def walls(self):
        for (a, b, f, g), r in zip(self.parts, self.radius):
            kind = 'sphere' if callable(f) else 'cylinder' if f == g else 'cone'
            yield kind, r, a, b

    def normal(self, t):
        return combine(self.frame, 0, math.cos(t), math.sin(t))


class Prism:
    """A polygon pushed along an axis; a collar outline has two round sides, given as `rounds` = (center, radius)."""

    def __init__(self, axis, polygon, low, high, rounds=None):
        self.frame, self.low, self.high, self.rounds = FRAMES[axis], low, high, rounds
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(polygon, polygon[1:] + polygon[:1]))
        self.polygon = polygon if area > 0 else polygon[::-1]
        self.sides = []
        for a, b in zip(self.polygon, self.polygon[1:] + self.polygon[:1]):
            d = math.dist(a, b)
            self.sides.append((a, b, ((b[1] - a[1]) / d, (a[0] - b[0]) / d)))

    def inside(self, p):
        x, u, w = split(self.frame, p)
        if not self.low < x < self.high:
            return False
        if self.rounds:
            (cu, cw), r = self.rounds
            return math.hypot(u - cu, w - cw) < r and all((u - a[0]) * n[0] + (w - a[1]) * n[1] < 0 for a, _, n in self.sides if abs(n[1]) > .5)
        return all((u - a[0]) * n[0] + (w - a[1]) * n[1] < 0 for a, _, n in self.sides)

    def flat_faces(self):
        grid = [(k + .5) / 9 for k in range(9)]
        us, ws = zip(*self.polygon)
        spread = [(min(us) + i * (max(us) - min(us)), min(ws) + j * (max(ws) - min(ws))) for i in grid for j in grid]
        mid = (self.low + self.high) / 2
        spread = [(u, w) for u, w in spread if self.inside(combine(self.frame, mid, u, w))]
        for x, side in ((self.low, -1), (self.high, 1)):
            yield tuple(side * c + 0.0 for c in self.frame[0]), [combine(self.frame, x, u, w) for u, w in spread]
        for a, b, n in self.sides:
            if self.rounds and abs(n[1]) < .5:
                continue
            yield combine(self.frame, 0, *n), [combine(self.frame, self.low + i * (self.high - self.low), a[0] + j * (b[0] - a[0]), a[1] + j * (b[1] - a[1]))
                                                for i in grid for j in grid]

    def walls(self):
        return ()


class Model:
    """The solids a recipe makes for one configuration row: {body: [(cut, shape)]} and the threads."""

    def __init__(self, design, row, steps=None):
        steps = steps or steps_of(design)
        v = {c['params']['name']: c['params']['expression'] for c in steps if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
        v.update({k.removeprefix('param:'): x for k, x in
                  next(c['params'] for c in steps if c['command'] == 'config.row' and c['params']['name'] == row)['values'].items()})
        self.values = v = {k: float(x) for k, x in v.items()}
        off = {}
        for rule in next((c['params']['rules'] for c in steps if c['command'] == 'config.rule'), []):
            condition, negated = rule['condition'], rule['condition']['type'] == 'not'
            condition = condition['condition'] if negated else condition
            if (v[condition['parameter']] == float(condition['expression'])) != negated:
                off[rule['effect']['feature']] = rule['effect']['value']
        self.bodies, self.threads, sketches, n = {}, [], {}, lambda t: number(t, v)
        for command in steps:
            kind, p = command['command'], command['params']
            if kind == 'sketch.create':
                sketch = sketches[p['name']] = {'plane': p['plane'], 'offset': n(p.get('offset', 0)), 'lines': [], 'arcs': []}
            elif kind == 'sketch.line':
                sketch['lines'].append([tuple(n(c) for c in q) for q in p['points']])
            elif kind == 'sketch.arc.three_point':
                sketch['arcs'].append(tuple(n(c) for c in p['through']))
            if not kind.startswith('solid.') or off.get(p['name']):
                continue
            if kind == 'solid.thread':
                x, y, _ = p['faces'][0]['point']
                self.threads.append({'designation': p['designation'], 'axis': [1.0, 0.0, 0.0], 'axis_point': [v['stroke'], 0.0, 0.0], 'start': 0.0,
                                     'end': n(p['length'])})
                continue
            shape = {'solid.cylinder': self.cylinder, 'solid.box': self.box, 'solid.extrude': self.extrude, 'solid.revolve': self.revolve}[kind](p, n, sketches)
            body = p['body_name'] if p['operation'] == 'new' else p['targets'][0]
            self.bodies.setdefault(body, []).append((p['operation'] == 'cut', shape))

    @staticmethod
    def cylinder(p, n, _):
        h, r = n(p['height']), n(p['diameter']) / 2
        assert h > 0 and r > 0, p['name']
        return Turned(p['axis'], [n(c) for c in p['base']], [(0, h, r, r)])

    @staticmethod
    def box(p, n, _):
        x, y, z = (n(c) for c in p['corner'])
        l, w, h = (n(p[k]) for k in ('length', 'width', 'height'))
        assert min(l, w, h) > 0, p['name']
        return Prism('X', [(y, z), (y + w, z), (y + w, z + h), (y, z + h)], x, x + l)

    @staticmethod
    def extrude(p, n, sketches):
        s = sketches[p['sketch']]
        d = n(p['distance'])
        assert d > 0, p['name']
        polygon = [q for line in s['lines'] for q in line]
        rounds = None
        if s['arcs']:
            (x1, _), (x2, _) = s['arcs']
            rounds = ((x1 + x2) / 2, 0), (x1 - x2) / 2
            assert all(math.isclose(math.hypot(x - rounds[0][0], y), rounds[1]) for x, y in polygon), 'the arcs miss the straight sides'
        return Prism({'YZ': 'X', 'XY': 'Z'}[s['plane']], polygon, s['offset'], s['offset'] + d, rounds)

    @staticmethod
    def revolve(p, n, sketches):
        s = sketches[p['sketch']]
        points, parts = s['lines'][0], []
        if s['arcs']:                       # the pin: a ball end from the tip on the axis to the wall, then the wall
            (h, r), (x, y) = points[0], s['arcs'][0]
            radius = (x * x + y * y) / (2 * x)
            assert math.isclose((h * h + r * r) / (2 * h), radius), 'the arc is not one circle around the axis'
            assert points[-1] == (0, 0)
            parts.append((0, h, lambda q: math.sqrt(max(0, radius ** 2 - (radius - q) ** 2)), None))
        for (a, r1), (b, r2) in zip(points, points[1:]):
            if b > a and r1:
                parts.append((a, b, r1, r2))
        return Turned('X', (0, 0, 0), parts)

    def inside(self, body, p):
        here = False
        for cut, shape in self.bodies[body]:
            if here == cut and shape.inside(p):
                here = not cut
        return here

    def surface(self, body, p, n):
        """1 when the body ends at p looking along n, -1 when it begins there, 0 when p is not on its surface."""
        ahead, behind = (self.inside(body, tuple(a + s * E * b for a, b in zip(p, n))) for s in (1, -1))
        return behind - ahead

    def reply(self):
        """(measurement, faces, edges, threads) as SolidCraft would answer, for what the check reads."""
        measured, faces, edges = [], {}, {}
        for body, steps in self.bodies.items():
            faces[body], edges[body], hull = [], [], []
            for cut, shape in steps:
                for normal, points in shape.flat_faces():
                    found = [(p, self.surface(body, p, normal)) for p in points]
                    for side in (1, -1):
                        on = [p for p, s in found if s == side]
                        if on:
                            hull += on
                            faces[body].append({'surface_type': 'plane', 'plane_normal': [side * c for c in normal],
                                                'centroid': [sum(c) / len(on) for c in zip(*on)]})
                for kind, r, a, b in shape.walls():
                    for x in [a + (b - a) * (k + .5) / 8 for k in range(8)]:
                        on = [shape.at(x, r(x), t) for t in ANGLES if self.surface(body, shape.at(x, r(x), t), shape.normal(t))]
                        if on:
                            face = {'surface_type': kind, 'centroid': list(shape.at((a + b) / 2, 0, 0))}
                            if kind == 'cylinder':
                                face['cylinder'] = {'radius': r(a), 'axis': list(shape.frame[0]), 'origin': list(shape.at(a, 0, 0))}
                                hull += [shape.at(x, r(x), t) for t in [math.pi * k / 2 for k in range(4)] if self.surface(body, shape.at(x, r(x), t), shape.normal(t))]
                            faces[body].append(face)
                            break
                    for end, inner in ((a, a + 1e-3), (b, b - 1e-3)):
                        radius = r(max(a, min(b, end)))
                        if radius > .01 and any(self.surface(body, shape.at(inner, r(inner), t), shape.normal(t)) for t in ANGLES):
                            p, q = shape.at(end, radius, 0), shape.at(end, radius, math.pi)
                            edges[body].append({'start': list(p), 'mid': list(q), 'end': list(p)})
            low, high = [min(p[i] for p in hull) for i in range(3)], [max(p[i] for p in hull) for i in range(3)]
            if body == 'Main':
                low[0] = min(low[0], 0) if self.inside(body, (E, 0, 0)) else low[0]
                for shape in (s for c, s in steps if isinstance(s, Prism)):      # corners the sample points leave out
                    for (u, w), x in itertools.product(shape.polygon, (shape.low, shape.high)):
                        p = combine(shape.frame, x, u, w)
                        low, high = [min(a, b) for a, b in zip(low, p)], [max(a, b) for a, b in zip(high, p)]
            measured.append({'name': body, 'closed': True, 'bbox': {'min': low, 'max': high}})
        return {'bodies': measured}, faces, edges, self.threads


def built(code):
    (design, reply), _ = solidcraft(code)
    return Model(design, reply['configuration'])


def failures(part, reply):
    return [r[1] for r in checker.evaluate(part, *reply).rows if r[0] is False]


REPLIES = {}


def reply_of(code):
    (design, reply), _ = solidcraft(code)
    key = design, reply['configuration']            # types that differ only in material share a row
    if key not in REPLIES:
        REPLIES[key] = Model(*key).reply()
    return REPLIES[key]


ONE_EACH = ('PMXRB10', 'PXVBK16-8', 'PXVB20-12', 'PXSR16', 'PMXPM12', 'PXSP6', 'PXSPL6')


class Printed(unittest.TestCase):
    def test_values_typed_again_from_the_page(self):
        take = lambda table, key, names: [cat.SIZES[table][key][n] for n in names.split()]
        self.assertEqual(take('lever', '10', 'pitch b s l l1 d h l2 sw r load_min load_max mass'), [1.5, 5, 5, 34, 20, 24, 8, 6, 17, 3, 5, 9.5, 22])
        self.assertEqual(take('lever', '12', 'pitch b s l l1 d h l2 sw r load_min load_max mass'), [1.75, 6, 6, 39, 25, 30, 11, 7, 19, 3.5, 8, 13, 33])
        self.assertEqual(take('fine', '16', 'pitch s l l1 d h l2 sw load_min load_max'), [1.5, 10, 47, 30, 42, 15.5, 8, 24, 12, 32])
        self.assertEqual(take('fine', '20', 'pitch s l l1 d h l2 sw load_min load_max'), [1.5, 12, 59, 36, 52, 19, 10, 30, 21, 58])
        self.assertEqual([(k, r['mass']) for k, r in cat.PINS.items()], [('16-6', 79), ('16-8', 80), ('16-10', 82), ('20-8', 112), ('20-10', 115), ('20-12', 118)])
        names = 'pitch_coarse pitch_fine d d1 s b l l1 l2 l3 l4 sw1 sw2 a p r load_min load_max'
        self.assertEqual(take('switch', '12', names), [1.75, 1.5, 30, 16.1, 6, 6, 74, 20, 6, 18, 7, 14, 19, 30, 6, 3.5, 12, 26])
        self.assertEqual(take('switch', '16', names), [2, 1.5, 40.5, 21.9, 8, 8, 99.9, 26, 8, 24.9, 10, 19, 24, 41, 8, 4.5, 18, 39])
        self.assertEqual(take('switch', '20', names), [2.5, 1.5, 49.5, 27.7, 10, 10, 123, 33, 10, 30, 12, 24, 30, 50, 10, 6, 27, 58.5])
        names = 'pitch d d1 d2 d3 s b l l1 l2 l3 l4 s1 sw1 sw2 r load_min load_max'
        self.assertEqual(take('push', '10', names), [1.5, 9, 16.1, 19.6, 10, 5, 5, 47.5, 18, 7, 24, 6, 5.5, 14, 17, 3, 2.2, 3])
        self.assertEqual(take('push', '12', names), [1.75, 11, 19.6, 21.9, 12, 6, 6, 53, 20, 7, 26.5, 7, 6.5, 17, 19, 3.5, 2, 3.9])
        self.assertEqual(take('push', '16', names), [2, 15, 24.3, 27.7, 16, 8, 8, 68, 25, 8, 34.5, 10, 8.5, 21, 24, 4.5, 1.3, 5.4])

    def test_the_printed_sums_hold(self):
        for r in cat.SIZES['switch'].values():
            self.assertAlmostEqual(r['s'] + r['l1'] + r['l3'] + r['a'], r['l'])
        for r in cat.SIZES['push'].values():
            self.assertAlmostEqual(r['l1'] + r['l3'] + r['s1'], r['l'])

    def test_scaled_sizes_are_the_smallest_result_rounded_down(self):
        rows = cat.ROWS
        self.assertEqual([rows['lever'][k]['nut_at'] for k in ('10', '12')], [5.6, 6.7])
        self.assertEqual([rows['switch'][k]['thread_l'] for k in ('C12', 'F16', 'C20')], [16.9, 22.1, 28.0])
        self.assertEqual([rows['push'][k]['body_l'] for k in ('10', '12', '16')], [12.0, 12.5, 14.2])
        for family in ('switch', 'push'):
            for v in rows[family].values():
                self.assertLess(v['nut_at'] + v['l4'], v['thread_l'])
                self.assertLess(v['thread_l'], v['l1'])

    def test_the_pin_is_drawn_inside_its_printed_limits(self):
        self.assertEqual([cat.ROWS[f][k]['pin_d'] for f, k in (('lever', '10'), ('fine', '20-12'), ('switch', 'C16'), ('push', '10'), ('plate', 'PXSP'))],
                         [5, 11.97, 7.97, 4.97, 5.97])

    def test_the_chosen_lever_width_is_declared_for_every_type_that_has_it(self):
        line = next(t for t in GEN.manifest['guarantee']['not_guaranteed'] if 'chosen width' in t)
        for typ, row in cat.TYPES.items():
            if row['design'] in ('lever', 'fine'):
                self.assertRegex(line, rf'\b{typ}\b')

    def test_every_size_that_is_not_printed_is_declared(self):
        text = ' '.join(GEN.manifest['guarantee']['not_guaranteed'])
        for word in ('chosen width, 5, 6, 8 and 10 mm', 'threaded length', 'neck', 'stem', 'fork', 'lock nut is adjustable', 'shaft', 'rim', 'catch piece', 'collar'):
            self.assertIn(word, text)


class Readers(unittest.TestCase):
    def sweep(self):
        for kind, row in cat.TYPES.items():
            for size in ('0', '5', '6', '06', '8', '10', '12', '16', '016', '20', '24', '168', '610', '1610', '2012', '2016', '206'):
                yield kind + size
                if row['design'] == 'fine':
                    for pin in ('0', '4', '6', '06', '7', '8', '10', '12', '16', '20'):
                        yield f'{kind}{size[:3]}-{pin}'

    def test_both_readers_give_the_same_verdict_and_message(self):
        accepted = set()
        for code in self.sweep():
            part, message = python(code)
            got, other = solidcraft(code)
            if other == 'no template':          # a size field takes three digits
                self.assertIsNone(part, code)
                continue
            self.assertEqual(message, other, code)
            if part:
                self.assertEqual((got[0], got[1]['configuration'], got[1]['properties']['part_number']), (DESIGN[part.family], part.row, part.code))
                accepted.add(code)
        self.assertEqual(accepted, set(codes()))
        self.assertEqual(len(accepted), 42)

    def test_a_refusal_says_why_and_names_the_right_code(self):
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                code, reason = line[1:].split('  # ')
                self.assertEqual((python(code), solidcraft(code)), ((None, reason), (None, reason)))
        for code, words in (('PXVB168', 'did you mean PXVB16-8?'), ('PXVB16', 'PXVB16-6, PXVB16-8 or PXVB16-10?'), ('PXVB16-12', 'did you mean PXVB20-12?'),
                            ('SPXVBK8-20', 'did you mean SPXVBK20-8?'), ('PXSPL8', 'did you mean PXSPL6?'), ('PMXRB16', 'offered: M10, M12')):
            for read in (python, solidcraft):
                self.assertIn(words, read(code)[1])

    def test_spelling_as_solidcraft_reads_it(self):
        for loose, code in (('pmxrb10', 'PMXRB10'), ('PXVBK-16-8', 'PXVBK16-8'), ('pxspl 6', 'PXSPL6')):
            self.assertEqual(python(loose)[0].code, code)
            self.assertEqual(solidcraft(loose)[0][1]['properties']['part_number'], code)

    def test_other_writings_are_no_codes(self):
        for code in ('PMXRB', 'PMXRB10-5', 'PXSP6-1', 'PXVB', 'PMXR10', 'PXVBK16-8-1'):
            self.assertIsNone(python(code)[0], code)
            self.assertIsNone(solidcraft(code)[0], code)

    def test_a_held_part_gives_its_fields_back(self):
        for code in codes():
            design, reply = solidcraft(code)[0]
            texts = {**reply['parameters']}
            fields = READERS[design].call('fields', reply['configuration'], texts)
            printed = fields['part_type'] + fields['size'] + ('-' + fields['pin'] if 'pin' in fields else '')
            self.assertEqual(printed, code)


class Geometry(unittest.TestCase):
    def test_every_code_builds_and_passes_the_check(self):
        for code in codes():
            self.assertEqual(failures(python(code)[0], reply_of(code)), [], code)

    def mirrored(self, reply, axis, shift=0.0):
        measured, faces, edges, threads = copy.deepcopy(reply)
        turn = lambda p: [shift - c if i == axis else c for i, c in enumerate(p)]
        flip = lambda p: [-c if i == axis else c for i, c in enumerate(p)]
        for f in itertools.chain(*faces.values()):
            f['centroid'] = turn(f['centroid'])
            if 'plane_normal' in f:
                f['plane_normal'] = flip(f['plane_normal'])
            if 'cylinder' in f:
                f['cylinder'] = dict(f['cylinder'], origin=turn(f['cylinder']['origin']))
        for e in itertools.chain(*edges.values()):
            e.update({k: turn(p) for k, p in e.items()})
        for b in measured['bodies']:
            a, z = turn(b['bbox']['min']), turn(b['bbox']['max'])
            b['bbox'] = {'min': [min(p) for p in zip(a, z)], 'max': [max(p) for p in zip(a, z)]}
        for t in threads:
            t['axis_point'], t['axis'] = turn(t['axis_point']), flip(t['axis'])
        return measured, faces, edges, threads

    def test_the_check_fails_for_the_mirror_image(self):
        for code in ONE_EACH:
            part = python(code)[0]
            self.assertNotEqual(failures(part, self.mirrored(reply_of(code), 0, part.overall)), [], code)
            if part.family != 'push':           # a push button has no side
                self.assertNotEqual(failures(part, self.mirrored(reply_of(code), 1)), [], code)
        for code, other in (('PXSP6', 'PXSPL6'), ('PXSPL6', 'PXSP6')):
            self.assertNotEqual(failures(python(code)[0], reply_of(other)), [])
            self.assertEqual(failures(python(code)[0], self.mirrored(reply_of(other), 1)), [], 'the two types are mirror images')

    def test_the_sides_of_the_plate_mounted_types(self):
        # pin down, seen from the knob (+Z): +X is up, so +Y is on the left
        for code, left in (('PXSPL6', 1), ('PXSP6', -1)):
            model = built(code)
            self.assertTrue(model.inside('Main', (12, left * 13, -4)), 'the plate, at the back')
            self.assertFalse(model.inside('Main', (12, left * 10, -4)), 'its lower hole')
            self.assertFalse(model.inside('Main', (30, left * 10, 2)), 'in front of the plate')
            self.assertTrue(model.inside('Main', (34, -left * 9, 8)), 'the catch piece')
            self.assertFalse(model.inside('Main', (34, left * 9, 8)))
            self.assertTrue(model.inside('Main', (34, 0, 28)), 'the knob front')

    def test_the_check_fails_for_swapped_letters(self):
        pairs = {'PMXRB10': 'l d,l l1,h l2,s l2,sw d,size b,b s,r b,s l,d h', 'PXVBK16-8': 'l d,l l1,h l2,s l2,sw d,s b,size b,l1 d',
                 'PXSR16': 'l1 l3,l2 l4,sw1 sw2,a l3,l a,p a,size b,r b,s r,l1 l,size sw1', 'PMXPM12': 'l1 l3,l1 l2,sw1 sw2,d d3,d3 sw1,r b,s l2,size b,size d',
                 'PXSPL6': 'plate_t collar_t,block_h knob_x,hole_low hole_off,hole_pitch knob_x,total_w block_h,knob_d total_w,block_t plate_t,hole_d catch_out,'
                           'stroke catch_out,pin_side hole_off,pin_back plate_t,total_t block_h'}
        for code, listed in pairs.items():
            for a, b in (p.split() for p in listed.split(',')):
                part = python(code)[0]
                part.values = {**part.values, a: part.values[b], b: part.values[a]}
                if 'b' in (a, b):
                    part.values.update(pin_low=part.values['b'] - .04, pin_high=part.values['b'] - .02, pin_d=part.values['b'] - .03)
                self.assertNotEqual(failures(part, reply_of(code)), [], (code, a, b))

    def test_the_check_fails_when_a_recipe_value_is_off(self):
        # every parameter that stands for a printed size, moved by 0.1 mm in the recipe
        free = {'nut_at', 'grip_w', 'thread_no', 'nut', 'plate_side', 'thread_d', 'neck_d', 'stem_d', 'stem_l', 'fork_d', 'fork_top', 'sleeve_l', 'button_h', 'rim_h',
                'shaft_d', 'collar_d', 'catch_h', 'catch_l', 'hub_d', 'knob_t', 'hub_end'}
        for code in ('PMXRB10', 'PXVBK16-8', 'PXSR16', 'PMXPM12', 'PXSPL6'):
            design, reply = solidcraft(code)[0]
            steps = steps_of(design)
            at = next(i for i, c in enumerate(steps) if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
            for name in steps[at]['params']['values']:
                key = name.removeprefix('param:')
                if key in free or key == 'thread_l' and python(code)[0].family in ('switch', 'push'):
                    continue
                changed = copy.deepcopy(steps)
                values = changed[at]['params']['values']
                values[name] = str(float(values[name]) - .1)
                self.assertNotEqual(failures(python(code)[0], Model(design, reply['configuration'], changed).reply()), [], (code, key))

    def test_a_flat_or_a_cone_is_no_round_pin_end(self):
        part, reply = python('PMXRB10')[0], reply_of('PMXRB10')
        for face in ({'surface_type': 'plane', 'plane_normal': [-1, 0, 0], 'centroid': [0, 0, 0]}, {'surface_type': 'cone', 'centroid': [.7, 0, 0]}):
            changed = copy.deepcopy(reply)
            changed[1]['Main'].append(face)
            self.assertEqual(len(failures(part, changed)), 1)

    def test_lock_nut_only_on_the_types_that_have_one(self):
        for code in codes():
            self.assertEqual(set(built(code).bodies), {'Main'} if code.startswith(('PXVB1', 'PXVB2', 'SPXVB1', 'SPXVB2', 'PXSP')) else {'Main', 'Nut'}, code)

    def test_one_thread_of_the_right_pitch(self):
        for code in codes():
            family = python(code)[0].family
            size = code.lstrip('SPMXRBVKL').split('-')[0]
            want = [] if family == 'plate' else [f'M{size}x1.5' if family == 'fine' or code.startswith('PXSR') else f'M{size}']
            self.assertEqual([t['designation'] for t in built(code).threads], want, code)

    def test_a_thread_is_put_on_the_wall_of_its_own_size(self):
        for design in DESIGN.values():
            steps, row = steps_of(design), {}
            rows = {c['params']['name']: c['params']['values'] for c in steps if c['command'] == 'config.row'}
            for c in steps:
                if c['command'] == 'parameters.change':
                    row = c['params']['changes']
                    self.assertIn({'param:' + k: x for k, x in row.items()}, rows.values(), 'a whole size row')
                if c['command'] == 'solid.thread':
                    x, y, z = c['params']['faces'][0]['point']
                    self.assertEqual((y, z), (float(row['thread_d']) / 2, 0))
                    self.assertTrue(c['params']['designation'].removesuffix('x1.5') == 'M' + row['thread_d'])
                    self.assertTrue(float(row['stroke']) < x < float(row['stroke']) + float(row['thread_l']))
            if row:
                default = next(c['params']['row'] for c in steps if c['command'] == 'config.activate')
                self.assertEqual({'param:' + k: x for k, x in row.items()}, rows[default])

    def test_recipes_pass_the_static_checks(self):
        for design in DESIGN.values():
            steps = steps_of(design)
            self.assertEqual(recipe_units.check(steps)[0], [], design)
            names = [c['params']['name'] for c in steps if c['command'] == 'parameters.add']
            self.assertLessEqual(len(names), 64)
            self.assertNotIn('g', names)


if __name__ == '__main__':
    unittest.main()
