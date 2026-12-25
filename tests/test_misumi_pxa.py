"""MISUMI indexing plungers with knob (p.1764-1767): printed values, both code readers, the recipes, the check and the codes.

The recipes are evaluated offline: cylinders, prisms and revolved profiles along X, with no CAD kernel and nothing from src/check.py.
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

GEN = next(g for g in registry.generators() if g.id == 'misumi.pxa.indexing-plunger')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGN = {family: 'pxa-' + family.replace('_', '-') for family in cat.FAMILIES}
E = 1e-4
ANGLES = [math.radians(3 + 15 * k) for k in range(24)]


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


class Turned:
    """Round about a line parallel to X: [(low, high, radius or a function of x)], hollow inside the radius `hole`."""

    def __init__(self, center, parts, hole=0):
        self.y, self.z = center
        self.parts = [(a, b, r if callable(r) else (lambda x, r=r: r), 'sphere' if callable(r) else 'cylinder') for a, b, r in parts]
        self.hole = hole

    def inside(self, p):
        r = math.hypot(p[1] - self.y, p[2] - self.z)
        return (r > self.hole or not self.hole) and any(a < p[0] < b and r < f(p[0]) for a, b, f, _ in self.parts)

    def at(self, x, r, t):
        return x, self.y + r * math.cos(t), self.z + r * math.sin(t)

    def flat_faces(self):
        for a, b, f, _ in self.parts:
            for x, inner, side in ((a, a + 1e-9, -1), (b, b - 1e-9, 1)):
                r = f(inner)
                if r > .01:
                    yield (float(side), 0.0, 0.0), [self.at(x, self.hole + q * (r - self.hole), t) for q in (.02, .3, .6, .8, .9, .97, .995) for t in ANGLES]

    def walls(self):
        for a, b, f, kind in self.parts:
            yield kind, f, a, b
            if self.hole:
                yield 'cylinder', (lambda x: self.hole), a, b


class Prism:
    """A convex polygon in Y and Z pushed along X."""

    def __init__(self, polygon, low, high):
        self.low, self.high = low, high
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(polygon, polygon[1:] + polygon[:1]))
        self.polygon = polygon if area > 0 else polygon[::-1]
        self.sides = []
        for a, b in zip(self.polygon, self.polygon[1:] + self.polygon[:1]):
            d = math.dist(a, b)
            self.sides.append((a, b, ((b[1] - a[1]) / d, (a[0] - b[0]) / d)))

    def inside(self, p):
        return self.low < p[0] < self.high and all((p[1] - a[0]) * n[0] + (p[2] - a[1]) * n[1] < 0 for a, _, n in self.sides)

    def flat_faces(self):
        grid = [(k + .5) / 9 for k in range(9)]
        ys, zs = zip(*self.polygon)
        mid = (self.low + self.high) / 2
        spread = [(min(ys) + i * (max(ys) - min(ys)), min(zs) + j * (max(zs) - min(zs))) for i in grid for j in grid]
        spread = [q for q in spread if self.inside((mid, *q))]
        for x, side in ((self.low, -1.0), (self.high, 1.0)):
            yield (side, 0.0, 0.0), [(x, *q) for q in spread]
        for a, b, n in self.sides:
            yield (0.0, *n), [(self.low + i * (self.high - self.low), a[0] + j * (b[0] - a[0]), a[1] + j * (b[1] - a[1])) for i in grid for j in grid]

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
                sketch = sketches[p['name']] = {'plane': p['plane'], 'offset': n(p.get('offset', 0)), 'lines': [], 'arcs': [], 'closed': False}
            elif kind == 'sketch.line':
                sketch['lines'].append([tuple(n(c) for c in q) for q in p['points']])
                sketch['closed'] = p.get('closed', False)
            elif kind == 'sketch.arc.three_point':
                sketch['arcs'].append(tuple(n(c) for c in p['through']))
            if not kind.startswith('solid.') or off.get(p['name']):
                continue
            if kind == 'solid.thread':
                start = 0.0 if p['name'].startswith('NoseThread') else v['stroke']      # the picked point is a place on the wall in the row it was picked in
                self.threads.append({'designation': p['designation'], 'axis': [1.0, 0.0, 0.0], 'axis_point': [start, 0.0, 0.0], 'start': 0.0, 'end': n(p['length'])})
                continue
            shape = {'solid.cylinder': self.cylinder, 'solid.extrude': self.extrude, 'solid.revolve': self.revolve}[kind](p, n, sketches)
            body = p['body_name'] if p['operation'] == 'new' else p['targets'][0]
            self.bodies.setdefault(body, []).append((p['operation'] == 'cut', shape))

    @staticmethod
    def cylinder(p, n, _):
        h, r = n(p['height']), n(p['diameter']) / 2
        assert h > 0 and r > 0 and p['axis'] == 'X', p['name']
        x, y, z = (n(c) for c in p['base'])
        return Turned((y, z), [(x, x + h, r)])

    @staticmethod
    def extrude(p, n, sketches):
        s, d = sketches[p['sketch']], n(p['distance'])
        assert d > 0 and s['plane'] == 'YZ' and s['closed'] and not s['arcs'], p['name']
        return Prism(s['lines'][0], s['offset'], s['offset'] + d)

    @staticmethod
    def revolve(p, n, sketches):
        s = sketches[p['sketch']]
        points = s['lines'][0]
        if s['closed']:                     # a ring: the material outside a circle
            xs, rs = zip(*points)
            assert len(points) == 4 and min(rs) > 0
            return Turned((0, 0), [(min(xs), max(xs), max(rs))], min(rs))
        (h, r), (x, y) = points[0], s['arcs'][0]        # the pin: a ball end from the tip on the axis to the wall, then the wall
        radius = (x * x + y * y) / (2 * x)
        assert math.isclose((h * h + r * r) / (2 * h), radius), 'the arc is not one circle around the axis'
        assert points[-1] == (0, 0)
        return Turned((0, 0), [(0, h, lambda q: math.sqrt(max(0, radius ** 2 - (radius - q) ** 2))), (h, points[1][0], r)])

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
            faces[body], edges[body], low, high = [], [], math.inf, -math.inf
            ends = {x for _, shape in steps for x in ([shape.low, shape.high] if isinstance(shape, Prism) else [x for a, b, *_ in shape.parts for x in (a, b)])}
            for cut, shape in steps:
                for normal, points in shape.flat_faces():
                    found = [(p, self.surface(body, p, normal)) for p in points]
                    for side in (1, -1):
                        on = [p for p, s in found if s == side]
                        if on:
                            low, high = min(low, *(p[0] for p in on)), max(high, *(p[0] for p in on))
                            faces[body].append({'surface_type': 'plane', 'plane_normal': [side * c for c in normal],
                                                'centroid': [sum(c) / len(on) for c in zip(*on)]})
                for kind, r, a, b in shape.walls():
                    normal = lambda t: (0.0, math.cos(t), math.sin(t))
                    if any(self.surface(body, shape.at(x, r(x), t), normal(t)) for x in [a + (b - a) * (k + .5) / 8 for k in range(8)] for t in ANGLES):
                        face = {'surface_type': kind, 'centroid': [(a + b) / 2, shape.y, shape.z]}
                        if kind == 'cylinder':
                            face['cylinder'] = {'radius': r(a), 'axis': [1.0, 0.0, 0.0], 'origin': [a, shape.y, shape.z]}
                        faces[body].append(face)
                    seen = lambda x: a < x < b and any(self.surface(body, shape.at(x, r(x), t), normal(t)) for t in ANGLES)
                    for end in sorted(e for e in ends if a <= e <= b):      # a wall may also end where another solid begins
                        radius = r(end)
                        if radius > .01 and seen(end - 1e-3) != seen(end + 1e-3):
                            p, q = shape.at(end, radius, 0), shape.at(end, radius, math.pi)
                            edges[body].append({'start': list(p), 'mid': list(q), 'end': list(p)})
            if body == 'Main' and self.inside(body, (E, 0, 0)):
                low = min(low, 0.0)             # a round pin tip has no flat face there
            measured.append({'name': body, 'closed': True, 'bbox': {'min': [low, 0, 0], 'max': [high, 0, 0]}})
        return {'bodies': measured}, faces, edges, self.threads


def failures(part, reply):
    return [r[1] for r in checker.evaluate(part, *reply).rows if r[0] is False]


REPLIES = {}


def reply_of(code):
    (design, reply), _ = solidcraft(code)
    key = design, reply['configuration']            # types that differ only in material share a row
    if key not in REPLIES:
        REPLIES[key] = Model(*key).reply()
    return REPLIES[key]


ONE_EACH = ('PXA10', 'SXYK16', 'PMXYK10M', 'FPXA8', 'FPXR12L', 'PXTSB10-8', 'PXSKN12', 'PXRK16', 'PMXSB10', 'SXPKL16L')


class Printed(unittest.TestCase):
    def take(self, family, key, names):
        return [cat.SIZES[family][key][n] for n in names.split()]

    def test_values_typed_again_from_the_page(self):
        names = 'pitch d d1 b s s_rest l l_rest l1 l2 l3 l4 sw1 sw2'
        self.assertEqual(self.take('fine', '10', names), [1, 21, 13.8, 5, 5, 5, 45, 51, 17, 5, 15, 5, 12, 17])
        self.assertEqual(self.take('fine', '12', names), [1.5, 25, 16.2, 6, 6, 6, 54.5, 61, 20, 6, 17, 6, 14, 18])
        self.assertEqual(self.take('fine', '16', names), [1.5, 31, 21.9, 8, 8, 7, 69, 75.5, 26, 8, 23, 8, 19, 24])
        names = 'pitch d d1 b s l l_rest l1 l2 l3 l4 l5 sw1 sw2 load_min load_max'
        self.assertEqual(self.take('coarse', '6M', names), [1, 12, 6.9, 4, 4, 30.5, 33, 12, 4.5, 10, 3.2, 7, 6, 10, 3, 12])
        self.assertEqual(self.take('coarse', '12M', names), [1.75, 21, 13.8, 8, 8, 59, 63.5, 24, 9, 22, 6, 13.5, 12, 18, 6, 22])
        names = 'pitch d d1 s b l l_rest l1 l2 l3 l4 sw1 sw2 r a w p hole_d'
        self.assertEqual(self.take('flanged', '8L', names), [1, 15, 11.5, 6, 4, 42, 48, 16, 5, 14, 4, 10, 13, 2, 20, 46, 34, 6])
        self.assertEqual(self.take('flanged', '12', names), [1.5, 21, 16.2, 6, 6, 54.5, 60.5, 20, 6, 17, 6, 14, 19, 3, 22, 55, 40, 8])
        self.assertEqual(self.take('tapped', '16-12', 'pitch d b m1 l l_rest l1 l3'), [1.5, 26, 8, 5, 73, 80.5, 26, 23])
        self.assertEqual(self.take('short_aluminum', '12', 'pitch d d1 b s l l1 l2 l3 sw1 sw2 r'), [1.5, 21, 19.6, 6, 6, 48, 10, 5, 6, 17, 18, 3])
        self.assertEqual(self.take('short_plastic', '16', 'pitch d d1 b s l l1 l2 l3 sw1 sw2'), [1.5, 31, 21.9, 8, 8, 54, 12, 6, 8, 19, 24])
        self.assertEqual(self.take('compact', '8', 'pitch d d1 s b l l1 sw r'), [1.25, 20, 14.5, 5, 5, 25, 5, 13, 3])
        self.assertEqual(self.take('long', '16L', 'pitch d d1 s b l l1 l2 l3 l4 sw1 sw2 r'), [1.5, 26, 21.9, 12, 8, 85, 38, 8, 34.5, 8, 19, 24, 4])

    def test_the_hexagon_corners_follow_from_the_flats(self):
        for family, rows in cat.SIZES.items():
            for r in rows.values():
                corners = (r['sw'] if family == 'compact' else r['sw1']) * 2 / math.sqrt(3)
                if family == 'compact':
                    self.assertLess(r['d1'], corners, 'the corners are cut round')
                else:
                    self.assertAlmostEqual(r['d1'], corners, delta=.1)

    def test_every_part_has_room_for_what_is_drawn(self):
        for family, rows in cat.ROWS.items():
            for key, v in rows.items():
                with self.subTest(family=family, row=key):
                    self.assertGreater(v['l'], v['s'] + v['l1'] + v.get('hex_t', 0) + v['rim_h'])
                    self.assertLessEqual(v['thread_l'], v['l1'])
                    if v['nut']:
                        self.assertLessEqual(v['nut_at'] + v['nut_t'], v['l1'])
                    if family == 'flanged':
                        self.assertLessEqual(v['flange_at'] + v['flange_t'], v['l1'])
                    if family == 'tapped':
                        self.assertLess(v['tap_l'], v['s'])

    def test_scaled_sizes_are_the_smallest_result_rounded_down(self):
        rows = cat.ROWS
        self.assertEqual([rows['fine'][k]['nut_at'] for k in ('10', '12', '16')], [5.1, 6.1, 8.2])
        self.assertEqual([rows['short_plastic'][k]['thread_l'] for k in ('12', '16')], [6.1, 7.4])
        self.assertEqual([rows['compact'][k]['rim_h'] for k in ('8', '10')], [2.5, 3.0])
        self.assertEqual(rows['tapped']['10-5']['tap_l'], 2.4)

    def test_the_pin_is_drawn_inside_its_printed_limits(self):
        self.assertEqual([cat.ROWS[f][k]['pin_d'] for f, k in (('fine', '10'), ('coarse', '6M'), ('coarse', '12M'), ('flanged', '8'), ('compact', '10'))],
                         [4.95, 4, 8, 3.97, 6])
        self.assertAlmostEqual(cat.ROWS['coarse']['8M']['pin_low'], 4.925)
        self.assertAlmostEqual(cat.ROWS['coarse']['10M']['pin_low'], 5.91)

    def test_rest_position_types_have_their_own_lengths(self):
        self.assertEqual([(python(c)[0].values['l'], python(c)[0].values['s']) for c in ('PXA16', 'PXYA16', 'PMXA6M', 'PMXYA6M')], [(69, 8), (75.5, 7), (30.5, 4), (33, 4)])
        self.assertEqual([python(c)[0].values['hex_t'] for c in ('PMXK10M', 'PMXYK10M')], [7.5, 10.5])

    def test_every_size_that_is_not_printed_is_declared(self):
        text = ' '.join(GEN.manifest['guarantee']['not_guaranteed'])
        for word in ('rim', 'stem', 'neck', 'threaded length', 'depth of the M1 hole', 'lock nut', 'flange', 'notch', 'knurl', 'minimum stroke'):
            self.assertIn(word, text)


class Readers(unittest.TestCase):
    def offered(self):
        for typ, t in cat.TYPES.items():
            for size in cat.SIZES[t['design']]:
                yield typ + size

    def test_every_code_of_the_page_is_accepted_by_both_readers(self):
        offered = list(self.offered())
        self.assertEqual(len(offered), 181)
        for code in offered:
            part, got = python(code)[0], solidcraft(code)[0]
            self.assertEqual((got[0], got[1]['configuration'], got[1]['properties']['part_number']), (DESIGN[part.family], part.row, code))
        self.assertLessEqual(set(codes()), set(offered))

    def test_every_row_and_every_type_has_a_code_in_codes_txt(self):
        built = {(p.family, p.row) for p in (python(c)[0] for c in codes())}
        self.assertEqual(built, {(f, k) for f, rows in cat.ROWS.items() for k in rows})
        self.assertEqual({python(c)[0].part_type for c in codes()}, set(cat.TYPES))

    def test_both_readers_give_the_same_verdict_and_message(self):
        accepted, sizes = set(), ('0', '5', '6', '6M', '6L', '06', '8', '8L', '8M', '10', '10M', '10L', '12', '12M', '12L', '16', '16L', '16M', '20', '105', '1012', '127')
        for typ in (*cat.TYPES, 'SXYA'):
            tapped = typ in cat.TYPES and cat.TYPES[typ]['design'] == 'tapped'
            for code in [typ + s for s in sizes] + ([f'{typ}{s}-{k}' for s in ('8', '10', '12', '16') for k in ('5', '6', '7', '8', '9', '10', '12', '05')] if tapped else []):
                part, message = python(code)
                got, other = solidcraft(code)
                if other == 'no template':          # a letter or a length the size field does not take
                    self.assertIsNone(part, code)
                    continue
                self.assertEqual(message, other, code)
                if part:
                    self.assertEqual((got[0], got[1]['configuration']), (DESIGN[part.family], part.row))
                    accepted.add(code)
        self.assertEqual(accepted, set(self.offered()))

    def test_a_refusal_says_why_and_names_the_right_code(self):
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                code, reason = line[1:].split('  # ')
                self.assertEqual((python(code), solidcraft(code)), ((None, reason), (None, reason)))
        for code, words in (('PMXA6', 'did you mean PMXA6M?'), ('PXTAB10', 'PXTAB10-5 or PXTAB10-8?'), ('PXTAB1210', 'did you mean PXTAB12-10?'),
                            ('PXTSS10-7', 'did you mean PXTSS16-7?'), ('PXA8', 'offered: M10, M12, M16'), ('SXYA10', 'SXYK')):
            for read in (python, solidcraft):
                self.assertIn(words, read(code)[1])

    def test_spelling_as_solidcraft_reads_it(self):
        for loose, code in (('pxa10', 'PXA10'), ('pmxyk-10m', 'PMXYK10M'), ('fpxr 8l', 'FPXR8L'), ('pxtab10-5', 'PXTAB10-5')):
            self.assertEqual(python(loose)[0].code, code)
            self.assertEqual(solidcraft(loose)[0][1]['properties']['part_number'], code)

    def test_other_writings_are_no_codes(self):
        for code in ('PXA', 'PXA10-5', 'PXA10M', 'PMXA8L', 'PXTAB', 'PXTAB10-5-1', 'PXSA', 'PXT10-5', 'PMXSB10M'):
            self.assertIsNone(python(code)[0], code)
            self.assertIsNone(solidcraft(code)[0], code)

    def test_a_held_part_gives_its_fields_back(self):
        for code in codes():
            design, reply = solidcraft(code)[0]
            fields = READERS[design].call('fields', reply['configuration'], {**reply['parameters']})
            self.assertEqual(fields['part_type'] + fields['size'] + ('-' + fields['stroke'] if 'stroke' in fields else ''), code)

    def test_the_text_names_the_load_of_the_stainless_types(self):
        for code, load in (('PXA10', '7 to 17 N'), ('SXPA10', '6 to 15 N'), ('FPXA16L', '7.15 to 25 N')):
            self.assertIn('Spring load ' + load, solidcraft(code)[0][1]['properties']['description'])


class Geometry(unittest.TestCase):
    def test_every_row_builds_and_passes_the_check(self):
        for code in codes():
            self.assertEqual(failures(python(code)[0], reply_of(code)), [], code)

    def test_the_check_fails_for_the_mirror_image(self):
        for code in ONE_EACH:
            part = python(code)[0]
            measured, faces, edges, threads = copy.deepcopy(reply_of(code))
            turn = lambda p: [part.overall - p[0], *p[1:]]
            for f in itertools.chain(*faces.values()):
                f['centroid'] = turn(f['centroid'])
                if 'plane_normal' in f:
                    f['plane_normal'][0] *= -1
                if 'cylinder' in f:
                    f['cylinder']['origin'] = turn(f['cylinder']['origin'])
            for e in itertools.chain(*edges.values()):
                e.update({k: turn(p) for k, p in e.items()})
            for b in measured['bodies']:
                a, z = turn(b['bbox']['min']), turn(b['bbox']['max'])
                b['bbox'] = {'min': [min(p) for p in zip(a, z)], 'max': [max(p) for p in zip(a, z)]}
            for t in threads:
                t['axis_point'], t['axis'] = turn(t['axis_point']), [-1.0, 0.0, 0.0]
            self.assertNotEqual(failures(part, (measured, faces, edges, threads)), [], code)

    def test_the_flange_lies_along_y_and_on_the_nut(self):
        model = Model('pxa-flanged', '8-K')
        v = model.values
        x = v['stroke'] + v['flange_at'] + 3
        self.assertTrue(model.inside('Flange', (x, 22, 0)))
        self.assertFalse(model.inside('Flange', (x, 0, 11)))
        self.assertFalse(model.inside('Flange', (x, 17, 0)), 'a mounting hole')
        self.assertFalse(model.inside('Flange', (x, 22, 9)), 'a cut corner')
        self.assertTrue(model.inside('Nut', (v['stroke'] + v['flange_at'] - .1, 6, 0)), 'the nut is on the side of the pin')

    def test_a_flange_turned_by_90_degrees_fails(self):
        part, reply = python('FPXA8')[0], copy.deepcopy(reply_of('FPXA8'))
        for f in reply[1]['Flange']:
            f['centroid'] = [f['centroid'][0], -f['centroid'][2], f['centroid'][1]]
            if 'plane_normal' in f:
                f['plane_normal'] = [f['plane_normal'][0], -f['plane_normal'][2], f['plane_normal'][1]]
            if 'cylinder' in f:
                f['cylinder']['origin'] = [f['cylinder']['origin'][0], -f['cylinder']['origin'][2], f['cylinder']['origin'][1]]
        self.assertNotEqual(failures(part, reply), [])

    def test_the_check_fails_for_swapped_letters(self):
        pairs = {'PXA10': 'l d,l1 l3,l1 l2,s l2,sw1 size,d d1,size b', 'SXYK16': 'l1 l3,sw1 sw2,l2 l1,l d,b s', 'PMXYK10M': 'l5 l2,l1 l3,l4 l5,sw1 sw2,d l1,size b',
                 'FPXR12L': 'a w,w p,l l_rest,l1 l3,l2 a,hole_d b,flange_t corner_c,sw1 sw2,r b,s b,l3 l4', 'PXTSB10-8': 'l1 l3,s b,size m1,sw1 sw2,l4 s,l d',
                 'PXSKN12': 'l1 l2,l2 l3,sw1 sw2,r b,s l1,d d1', 'PXRK16': 'l1 l2,l2 l3,sw1 sw2,d d1,b l1', 'PMXSB10': 'sw d1,l1 s,d d1,r b,l d', 'SXPKL16L': 'l1 l3,l2 s,sw1 sw2,r b,l d'}
        for code, listed in pairs.items():
            for a, b in (p.split() for p in listed.split(',')):
                part = python(code)[0]
                if part.values[a] == part.values[b]:
                    continue
                part.values = {**part.values, a: part.values[b], b: part.values[a]}
                if 'b' in (a, b):
                    low, high = (part.values['b'] - .04, part.values['b'] - .02)
                    part.values.update(pin_low=low, pin_high=high, pin_d=(low + high) / 2)
                self.assertNotEqual(failures(part, reply_of(code)), [], (code, a, b))

    def test_the_check_fails_when_a_recipe_value_is_off(self):
        # every parameter that stands for a printed size, moved by 0.1 mm in the recipe
        free = {'nut_at', 'flange_at', 'thread_no', 'nut', 'stem_d', 'neck_d', 'rim_h', 'tap_d', 'tap_l'}
        for code in ONE_EACH:
            design, reply = solidcraft(code)[0]
            family, steps = python(code)[0].family, steps_of(design)
            at = next(i for i, c in enumerate(steps) if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
            for name in steps[at]['params']['values']:
                key = name.removeprefix('param:')
                if key in free or key == 'thread_l' and family in ('short_aluminum', 'short_plastic', 'compact') or key.startswith('nut_') and not python(code)[0].nut:
                    continue
                changed = copy.deepcopy(steps)
                values = changed[at]['params']['values']
                values[name] = str(float(values[name]) - .1)
                if key == 'nose_r' and values['param:nose_r'] and float(values['param:pin_d']) > 2 * float(values['param:nose_r']):
                    continue        # a round smaller than half the pin has no such profile: SolidCraft refuses to build it
                self.assertNotEqual(failures(python(code)[0], Model(design, reply['configuration'], changed).reply()), [], (code, key))

    def test_a_flat_or_a_cone_is_no_round_pin_end(self):
        part, reply = python('PMXSB10')[0], reply_of('PMXSB10')
        for face in ({'surface_type': 'plane', 'plane_normal': [-1, 0, 0], 'centroid': [0, 0, 0]}, {'surface_type': 'cone', 'centroid': [.7, 0, 0]}):
            changed = copy.deepcopy(reply)
            changed[1]['Main'].append(face)
            self.assertEqual(len(failures(part, changed)), 1)

    def test_the_bodies_of_each_type(self):
        for code in codes():
            typ = python(code)[0].part_type
            nut = typ in ('PXK', 'SXPK', 'PXYK', 'SXYK', 'PMXK', 'PMXYK', 'FPXK', 'FPXR', 'PXKL', 'SXPKL') or typ.startswith(('PXTN', 'PXTS', 'PXSK', 'PXRK'))
            want = {'Main'} | ({'Nut'} if nut else set()) | ({'Flange'} if typ.startswith('FPX') else set())
            self.assertEqual({b['name'] for b in reply_of(code)[0]['bodies']}, want, code)

    def test_the_threads_of_each_type(self):
        for code, want in (('PXA10', ['M10x1']), ('SXYK16', ['M16x1.5']), ('PMXYK10M', ['M10']), ('PMXA6M', ['M6']), ('FPXA8', ['M8x1']), ('PXTAB10-5', ['M10x1', 'M3']),
                           ('PXTSS16-12', ['M16x1.5', 'M5']), ('PXSAN12', ['M12x1.5']), ('PMXSB8', ['M8']), ('PMXSM10', ['M10']), ('PXAL8L', ['M8x1'])):
            self.assertEqual([t['designation'] for t in reply_of(code)[3]], want, code)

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
                    nose = c['params']['name'].startswith('NoseThread')
                    self.assertEqual((y, z), (float(row['tap_d' if nose else 'thread_d']) / 2, 0))
                    self.assertEqual(c['params']['from'], [-1000, y, 0], 'the end toward the pin tip')
                    if nose:
                        self.assertTrue(0 < x < float(row['tap_l']))
                    else:
                        self.assertEqual(c['params']['designation'].split('x')[0], 'M' + row['thread_d'])
                        self.assertTrue(float(row['stroke']) < x < float(row['stroke']) + float(row['thread_l']))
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
