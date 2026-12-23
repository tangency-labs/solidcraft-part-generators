"""MISUMI shouldered pins: the printed tables, the check against what the recipe's commands draw, the two code readers."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import fieldtemplate, model, recipe_static, registry
from tests import rhai_reader, thread_picks

ID = 'misumi.slan.shouldered-pin'
DESIGN = 'slan-shouldered-pin'
GEN = next(g for g in registry.generators() if g.id == ID)
FOLDER = GEN.dir / 'parametric' / DESIGN
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
RECIPE = json.loads((FOLDER / f'{DESIGN}.recipe.json').read_text())['commands']
VALID = [line.code for line in GEN.codes() if line.valid]
ROWS = {c['params']['name']: c['params']['values'] for c in RECIPE if c['command'] == 'config.row'}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READER.parse(code)[0]['properties']['part_number'], None


def chords(a, m, b, count=400):
    """The arc through three points as a list of points after `a`."""
    d = 2 * (a[0] * (m[1] - b[1]) + m[0] * (b[1] - a[1]) + b[0] * (a[1] - m[1]))
    sq = [v[0] ** 2 + v[1] ** 2 for v in (a, m, b)]
    cx = (sq[0] * (m[1] - b[1]) + sq[1] * (b[1] - a[1]) + sq[2] * (a[1] - m[1])) / d
    cy = (sq[0] * (b[0] - m[0]) + sq[1] * (a[0] - b[0]) + sq[2] * (m[0] - a[0])) / d
    r = math.hypot(a[0] - cx, a[1] - cy)
    t0, tm, t1 = (math.atan2(v[1] - cy, v[0] - cx) for v in (a, m, b))
    sweep = (t1 - t0) % (2 * math.pi)
    if (tm - t0) % (2 * math.pi) > sweep:
        sweep -= 2 * math.pi
    return [(cx + r * math.cos(t0 + sweep * k / count), cy + r * math.sin(t0 + sweep * k / count)) for k in range(1, count)] + [tuple(b)]


class Drawn:
    """What the recipe's commands draw with the row and parameters the reader gives for `code`: turned profiles and flat cuts."""

    def __init__(self, code, change=None):
        reply = READER.parse(code)[0]
        given = {k.removeprefix('param:'): v for k, v in ROWS[reply['configuration']].items()} | reply['parameters'] | (change or {})
        self.v, self.text = {'sqrt': math.sqrt}, {}
        for c in RECIPE:
            p = c['params']
            if c['command'] != 'parameters.add':
                continue
            value = given.get(p['name'], p['expression'])
            if p['unit'] == 'text':
                self.text[p['name']] = value
            else:
                self.v[p['name']] = self.at(value)
        off = set()
        for rule in next(c['params']['rules'] for c in RECIPE if c['command'] == 'config.rule'):
            if self.holds(rule['condition']):
                (off.add if rule['effect']['value'] else off.discard)(rule['effect']['feature'])
        self.on, self.turned, self.planes, self.threads = [], [], [], []
        self.draw(off)
        self.end = max(x for _, _, outline in self.turned for x, _ in outline)

    def at(self, e):
        if isinstance(e, list):
            return tuple(self.at(v) for v in e)
        return float(eval(e, {'__builtins__': {}}, self.v)) if isinstance(e, str) else float(e)

    def holds(self, c):
        return not self.holds(c['condition']) if c['type'] == 'not' else self.v[c['parameter']] == float(c['expression'])

    def draw(self, off):
        sketches, points, ends = {}, [], {}
        for c in RECIPE:
            command, p = c['command'], c['params']

            def place(q):
                return ends[q] if isinstance(q, str) else self.at(q)
            if command == 'sketch.create':
                name, points, ends, count = p['name'], [], {}, {'l': 0, 'a': 0}
            elif command in ('sketch.line', 'sketch.arc.three_point'):
                kind = 'l' if command == 'sketch.line' else 'a'
                a, b = map(place, p['points'] if kind == 'l' else (p['start'], p['end']))
                count[kind] += 1
                ends[f'{kind}{count[kind]}.start'], ends[f'{kind}{count[kind]}.end'] = a, b
                points = points or [a]
                points += [b] if kind == 'l' else chords(a, self.at(p['through']), b)
            elif command == 'sketch.finish':
                assert math.dist(points[0], points[-1]) < 1e-9, (name, 'is open')
                sketches[name] = points[:-1]
            elif command.startswith('solid.') and p['name'] not in off:
                self.on.append(p['name'])
                self.solid(command, p, sketches)

    def solid(self, command, p, sketches):
        if command == 'solid.cylinder':
            x, r, h = self.at(p['base'])[0], self.at(p['diameter']) / 2, self.at(p['height'])
            self.turned.append((p['name'], p['operation'], [(x, 0), (x, r), (x + h, r), (x + h, 0)]))
        elif command == 'solid.revolve':
            self.turned.append((p['name'], p['operation'], sketches[p['sketch']]))
        elif command == 'solid.box':
            (x, y, z), l, w, h = self.at(p['corner']), self.at(p['length']), self.at(p['width']), self.at(p['height'])
            # the one side of the box that faces the axis
            side = next(s for s in (((1, 0), y), ((-1, 0), -(y + w)), ((0, 1), z), ((0, -1), -(z + h))) if s[1] > 0)
            self.planes.append((x, x + l, *side))
        elif command == 'solid.extrude':
            outline = sketches[p['sketch']]
            for (y0, z0), (y1, z1) in zip(outline[:2], outline[1:3]):
                n = math.hypot(y1 - y0, z1 - z0)
                a, b = (z1 - z0) / n, -(y1 - y0) / n
                c = a * y0 + b * z0
                self.planes.append((self.v['x_pin'], self.v['x_pin'] + self.at(p['distance']), (a, b) if c > 0 else (-a, -b), abs(c)))
        elif command == 'solid.thread':
            self.threads.append({'designation': self.text[p['designation']], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': 0,
                                 'end': self.at(p['length'])})

    def radius(self, x):
        r = 0
        for _, operation, outline in self.turned:
            ys = [y0 + (y1 - y0) * (x - x0) / (x1 - x0) for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1])
                  if x0 <= x < x1 or x1 <= x < x0]
            if ys:
                r = min(r, min(ys)) if operation == 'cut' else max(r, max(ys))
        return r

    def limits(self, x):
        return [(n, c) for a, b, n, c in self.planes if a < x < b]

    @staticmethod
    def ray(r, limits, angle):
        out = r
        for (a, b), c in limits:
            slope = a * math.cos(angle) + b * math.sin(angle)
            if slope > 0:
                out = min(out, c / slope)
        return out

    def area(self, x, n):
        r, limits = self.radius(x), self.limits(x)
        if not limits:
            return math.pi * r * r
        return sum(self.ray(r, limits, 2 * math.pi * (i + .5) / n) ** 2 for i in range(n)) * math.pi / n

    def stops(self):
        out = {x for _, _, outline in self.turned for x, _ in (outline if len(outline) < 50 else outline[:4] + outline[-1:])}
        out |= {x for plane in self.planes for x in plane[:2]}
        out |= {self.narrow(r) for r in self.waists()}
        return sorted(x for x in out if 0 <= x <= self.end)

    def waists(self):
        """Radii at which the diamond's flats begin or end to cut the tip: their distance and the ridge between two of them."""
        if 'FlatsPlus' not in self.on:
            return []
        c = self.planes[-1][3]
        return [c, c / abs(self.planes[-1][2][0])]

    def narrow(self, r):
        """Where the tip has narrowed to this radius."""
        low, high = self.v['x_tip'], self.end
        for _ in range(60):
            middle = (low + high) / 2
            low, high = (middle, high) if self.radius(middle) > r else (low, middle)
        return low

    def volume(self):
        total = 0
        stops = self.stops()
        for a, b in zip(stops, stops[1:]):
            if b - a < 1e-9:
                continue
            if all(abs(self.radius(a + (b - a) * t) - self.radius((a + b) / 2)) < 1e-9 for t in (.01, .99)):
                total += self.area((a + b) / 2, 7200) * (b - a)
                continue
            for t, w in checker.GAUSS:                   # only the rule's nodes are shared, not a formula of the part
                total += w * self.area(a + (b - a) * t * t * (3 - 2 * t), 720) * (b - a) * 6 * t * (1 - t)
        return total

    def edges(self):
        def line(*points):
            return dict(zip(('start', 'mid', 'end'), map(list, points)))

        def ring(x, r, limits):
            """An arc of this ring that no flat has cut away."""
            for angle in [math.pi * k / 4 for k in (2, 0, 6, 4, 1)]:
                near = [angle + s for s in (-.01, 0, .01)]
                if all(self.ray(r, limits, t) == r for t in near):
                    return [line(*[(x, r * math.cos(t), r * math.sin(t)) for t in near])]
            return []
        out, step = [], 1e-7
        for x in self.stops():
            left, right = self.radius(x - step) if x > 0 else 0, self.radius(x + step) if x < self.end else 0
            if abs(left - right) > 1e-4:
                out += ring(x, left, self.limits(x - step)) if left else []
                out += ring(x, right, self.limits(x + step)) if right else []
            elif x not in [self.narrow(r) for r in self.waists()] and abs(self.radius(x - .01) + self.radius(x + .01) - left - right) > 1e-5:
                out += ring(x, left, self.limits(x - step))
        for a, b, (y, z), c in self.planes:              # where each flat meets the round wall, at both ends
            for x, inside in ((a, a + step), (b, b - step)) if (y == 0 or z == 0) else ((self.v['x_tip'], self.v['x_tip'] - step),):
                r = self.radius(inside)
                h = math.sqrt(r * r - c * c)
                for s in (h, -h):
                    p = (x, c * y - s * z, c * z + s * y)
                    out.append(line(p, p, p))
        for r in self.waists()[1:]:
            x = self.narrow(r)
            for y in (r, -r):
                out.append(line((x, y, 0), (x, y, 0), (x, y, 0)))
        return out

    def measured(self):
        stops = self.stops()
        inside = [x for a, b in zip(stops, stops[1:]) for x in (a + 1e-6, (a + b) / 2, b - 1e-6)]
        reach = [max(self.ray(self.radius(x), self.limits(x), k * math.pi / 2) for x in inside) for k in range(4)]
        box = {'min': [0, -reach[2], -reach[3]], 'max': [self.end, reach[0], reach[1]]}
        return {'bodies': [{'closed': True, 'bbox': box, 'volume_mm3': self.volume()}]}, self.edges(), self.threads


def failed(code, shape=None, part=None):
    measurement, edges, threads = shape or Drawn(code).measured()
    return {r[1] for r in checker.evaluate(part or GEN.parse(code), measurement, edges, threads).rows if not r[0]}


def moved(shape, turn):
    measurement, edges, threads = json.loads(json.dumps(shape))
    box = measurement['bodies'][0]['bbox']
    a, b = turn(box['min']), turn(box['max'])
    box['min'], box['max'] = [min(v) for v in zip(a, b)], [max(v) for v in zip(a, b)]
    return measurement, [{k: turn(v) for k, v in e.items()} for e in edges], threads


class Printed(unittest.TestCase):
    """Typed from the rendered page a second time, not copied from data/."""

    def test_threaded_table(self):
        page = {'6': ('3.0', '8.0', '5|8|10', '', '6', '9', '1'), '8': ('3.0', '10.0', '5|8|10|12|15', '', '10', '11', '1.5'),
                '10': ('4.5', '12.0', '5|8|10|12|15', '5|8', '12', '13', '2'), '10T': ('4.5', '12.0', '5|8|10|12|15', '5|8', '18', '13', '2'),
                '12': ('9.0', '14.0', '8|10|12|15|18', '8', '15', '15', '3'), '16': ('13.0', '18.0', '10|12|15|18|20', '10', '18', '19', '4')}
        self.assertEqual({k: tuple(str(r[c] or '') for c in ('p_min', 'p_max', 'l_list', 'l_round_only', 'l1', 'H', 'R'))
                          for k, r in cat.THREADED.items()}, page)

    def test_set_screw_table(self):
        page = {'6': ('3.0', '8.0', 8, 8, 9, 4, 1, 'M5'), '8': ('3.0', '10.0', 8, 8, 11, 5, 1.5, 'M5'), '10': ('4.5', '12.0', 10, 8, 13, 7, 2, 'M6'),
                '10T': ('4.5', '12.0', 5, 8, 13, 7, 2, 'M6'), '12': ('9.0', '14.0', 12, 10, 15, 9, 3, 'M8'), '16': ('13.0', '18.0', 12, 10, 19, 13, 4, 'M8')}
        self.assertEqual({k: tuple(str(r[c]) for c in ('p_min', 'p_max', 'L', 'l1', 'H', 'd', 'R', 'set_screw')) for k, r in cat.FLAT.items()},
                         {k: tuple(map(str, v)) for k, v in page.items()})

    def test_the_m_column_is_d(self):
        self.assertTrue(all(r['M'] == r['D'] for r in cat.THREADED.values()))

    def test_w_on_both_sides_of_every_step(self):
        for d, p, w in (('6', '5.0', 1), ('6', '5.1', 2), ('8', '5.0', 1), ('8', '5.1', 2), ('8', '10.0', 2), ('10', '4.9', 1), ('10', '5.0', 2),
                        ('10', '7.0', 2), ('10', '7.1', 3), ('10T', '7.0', 2), ('10T', '12.0', 3), ('12', '9.0', 4), ('16', '18.0', 5)):
            self.assertEqual(GEN.parse(f'SLATDB{d}-P{p}-B5-A60').w, w, (d, p))
            self.assertEqual(READER.parse(f'SLATDB{d}-P{p}-B5-A60')[0]['parameters']['land_w'], w, (d, p))

    def test_every_p_has_a_w(self):
        for table in (cat.THREADED, cat.FLAT):
            for d, r in table.items():
                for p in range(round(10 * float(r['p_min'])), round(10 * float(r['p_max'])) + 1):
                    self.assertEqual(sum(str(w['D']) == d and float(w['p_min']) - .01 < p / 10 < float(w['p_max']) + .01 for w in cat.LANDS.values()), 1)

    def test_printed_limits(self):
        for code, ok in (('SLANAA6-P3.0-B12-L5-A30-E1', True), ('SLANAA6-P3.0-B13-L5-A30-E1', False), ('D-SATAB8-P7.5-B5-A60', True),
                         ('D-SATAB8-P7.5-B4-A60', False), ('SLATAB8-P7.5-B4-A60', True), ('D-SANAB8-P7.5-B2-L5-A60', True),
                         ('SLANAA6-P3.4-B8-L8-A30-E5', True), ('SLANAA6-P3.3-B8-L8-A30-E5', False), ('SLANAA6-P6.5-B8-L8-A60-E5', True),
                         ('D-SANAA6-P4.0-B8-L8-A90-E1', True), ('D-SANAA6-P3.9-B8-L8-A90-E1', False), ('SLANAA6-P3.9-B8-L8-A90-E1', True),
                         ('SLANAA6-P7.0-B8-L8-A60-E1-KD', True), ('SLANAA6-P7.1-B8-L8-A60-E1-KD', False),
                         ('SLANAB12-P9.0-B8-L10-A60-MC4', True), ('SLANAB16-P13.0-B8-L12-A60-MC5', False), ('SLANAB16-P13.0-B8-L12-A60-FC40', True),
                         ('SLANAB16-P13.0-B8-L12-A60-FC41', False), ('SLANAB10T-P5.0-B8-L10-A60-FC30', True)):
            self.assertEqual(python(code)[1] is None, ok, code)

    def test_mc_takes_the_first_and_second_choice_sizes_in_the_printed_range(self):
        for code in ('SLANAB10-P8.0-B8-L10-A60-MC7', 'SLANAB16-P13.0-B8-L12-A60-MC14'):
            self.assertIsNone(python(code)[1], code)
        for code, words in (('SLANAB12-P9.0-B8-L10-A60-MC9', 'not modeled'), ('SLANAB12-P9.0-B8-L10-A60-MC3', 'not offered'),
                            ('SLANAB12-P9.0-B8-L10-A60-MC12', 'not offered')):
            self.assertIn(words, python(code)[1], code)

    def test_printed_formula_of_e(self):
        part = GEN.parse('SLATAB8-P7.5-B15-A60')
        self.assertAlmostEqual(checker.tip_length(part), 3.75 / math.tan(math.pi / 6) + 1.5 - 1.5 / .5, 9)
        self.assertAlmostEqual(Drawn(part.code).end, 8 + 8 + 8 + 3 + 15 + 4.995191, 5)

    def test_the_ball_always_lies_on_the_taper(self):
        for r in (*cat.THREADED.values(), *cat.FLAT.values()):
            for angle in ('60', '90', '120'):
                self.assertLessEqual(float(r['R']) * math.cos(math.radians(int(angle) / 2)), float(r['p_min']) / 2)


class Shape(unittest.TestCase):
    def test_codes_of_codes_txt_pass(self):
        rows = set()
        for code in VALID:
            rows.add(READER.parse(code)[0]['configuration'])
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())
        self.assertEqual(rows, set(ROWS))

    def test_which_features_are_on(self):
        for code, features in (('SLANAA6-P6.8-B14-L8-A30-E2', {'PinTaperTip', 'Thread'}), ('SLATAB8-P7.5-B15-A60', {'PinBallTip', 'Neck'}),
                               ('SLANDB8-P7.5-B15-L8-A60', {'PinBallTip', 'Thread', 'FlatsPlus', 'FlatsMinus', 'FlangeFlatSide'}),
                               ('SLANDB8-P7.5-B15-L8-A60-KC', {'PinBallTip', 'Thread', 'FlatsPlus', 'FlatsMinus', 'FlangeFlatTop'}),
                               ('SLATAB8-P7.5-B15-A60-SC', {'PinBallTip', 'Neck', 'WrenchFlatPlus', 'WrenchFlatMinus'}),
                               ('SLANAB8-P7.5-B15-L8-A60-MC4', {'PinBallTip', 'ThreadStep', 'ThreadSmaller'})):
            self.assertEqual(set(Drawn(code).on), features | {'Shank', 'Flange', 'Relief'}, code)


class WrongShape(unittest.TestCase):
    def test_mirrored_and_turned_parts_fail(self):
        for code in ('SLANAA12-P10.0-B12-L12-A30-E5', 'SLATAB12-P10.0-B12-A60'):
            shape = Drawn(code)
            self.assertTrue(failed(code, moved(shape.measured(), lambda p, e=shape.end: [e - p[0], p[1], p[2]])), code)
        for code in ('SLANDA12-P10.0-B12-L12-A30-E5', 'SLATAB12-P10.0-B12-A60-KD'):         # the flange flat on the other side
            self.assertIn('flange flat toward -Y', failed(code, moved(Drawn(code).measured(), lambda p: [p[0], -p[1], p[2]])))
        code = 'SLANDA12-P10.0-B12-L12-A30-E5-KC'
        self.assertIn('KC flange flat toward +Z', failed(code, moved(Drawn(code).measured(), lambda p: [p[0], p[1], -p[2]])))
        code = 'SLANDA12-P10.0-B12-L12-A30-E5'
        self.assertTrue(failed(code, moved(Drawn(code).measured(), lambda p: [p[0], -p[2], p[1]])))

    def test_a_neck_that_narrows_the_wrong_way_fails(self):
        code = 'SLATAB12-P10.0-B12-A60'
        measurement, edges, threads = Drawn(code).measured()
        turned = [{k: [20 + 10 - p[0] if 10 - 1e-6 <= p[0] <= 20 + 1e-6 else p[0], p[1], p[2]] for k, p in e.items()} for e in edges]
        self.assertIn('neck is d at the shank, l1 behind the land', failed(code, (measurement, turned, threads)))

    def test_swapped_letters_fail(self):
        for code, pairs in (('SLANAA10-P8.0-B14-L15-A30-E3', ('l l1', 'l b', 'b e', 'd p', 'd h', 'p h', 'l1 m')),
                            ('SLATDB12-P10.0-B14-A60', ('l l1', 'l b', 'd p', 'd neck', 'p neck', 'w r', 'h d', 'r neck')),
                            ('SLATAB12-P10.0-B14-A60-SC', ('h h1', 'h1 d'))):
            shape = Drawn(code).measured()
            for a, b in map(str.split, pairs):
                part = GEN.parse(code)
                x, y = getattr(part, a), getattr(part, b)
                self.assertNotEqual(x, y, (code, a, b))
                setattr(part, a, y)
                setattr(part, b, x)
                try:
                    bad = failed(code, shape, part)
                except (ValueError, StopIteration):
                    continue                                   # no such shape exists
                self.assertTrue(bad, f'{code} {a} <-> {b}')

    def test_wrong_recipe_values_fail(self):
        threaded, diamond, neck = 'SLANAA10-P8.0-B14-L15-A30-E3', 'SLATDB12-P10.0-B14-A60', 'SLATAB12-P10.0-B14-A60-SC'
        for code, name, value in ((threaded, 'shank_d', 9.9), (threaded, 'l1', 12.1), (threaded, 'shank_l', 14.9), (threaded, 'flange_h', 12.9),
                                  (threaded, 'pin_d', 8.1), (threaded, 'pin_b', 14.1), (threaded, 'taper_e', 3.1), (threaded, 'tip_tan', .2771),
                                  (threaded, 'flat_mode', 1), (threaded, 'thread_size', 'M10x1'), (diamond, 'land_w', 3.9), (diamond, 'flare', .5317),
                                  (diamond, 'flat_mode', 2), (diamond, 'flat_mode', 0), (diamond, 'ball_r', 3.1), (diamond, 'neck_d', 9.1),
                                  (diamond, 'l1', 9.9), (diamond, 'two_parts', 0), (diamond, 'thread_mode', 1), (neck, 'wrench_h1', 13.1),
                                  (threaded, 'relief_l', .49), (threaded, 'relief_l', 1.01), (threaded, 'relief_less', .04), (threaded, 'relief_less', .16),
                                  ('SLANAB8-P7.5-B15-L8-A60-MC4', 'mc_d', 4.1), ('SLANAB8-P7.5-B15-L8-A60-MC4', 'mc_size', 'M5')):
            self.assertTrue(failed(code, Drawn(code, {name: value}).measured()), f'{code} {name}={value}')

    def test_the_relief_may_lie_anywhere_in_its_printed_range(self):
        for code in ('SLANAA10-P8.0-B2-L15-A30-E3', 'SLATDB12-P10.0-B14-A60'):
            for change in ({'relief_l': .5}, {'relief_l': 1.0}, {'relief_less': .05}, {'relief_less': .15}):
                self.assertEqual(failed(code, Drawn(code, change).measured()), set(), (code, change))
        measurement, edges, threads = Drawn(code).measured()
        rows = checker.evaluate(GEN.parse(code), measurement, edges, threads).rows
        self.assertEqual([r[2] for r in rows if r[0] == checker.GAP], ['not printed'])

    def test_one_code_is_not_another(self):
        for a, b in (('SLANAB10-P8.0-B10-L15-A60', 'SLANAB10T-P8.0-B10-L15-A60'), ('SLANAB10-P8.0-B10-L15-A60', 'SLANDB10-P8.0-B10-L15-A60'),
                     ('SLATAB10-P8.0-B10-A60', 'SLATAB10T-P8.0-B10-A60'), ('SLATAB10-P8.0-B10-A60', 'SLATAB10-P8.0-B10-A90'),
                     ('SLATDB10-P8.0-B10-A60', 'SLATDB10-P8.0-B10-A60-KC'), ('SLATAB10-P8.0-B10-A60-SC', 'SLATAB10-P8.0-B10-A60-KD'),
                     ('SLANAB10-P8.0-B10-L15-A60-MC8', 'SLANAB10-P8.0-B10-L15-A60-FC13'), ('SLANAA10-P8.0-B10-L15-A60-E5', 'SLANAB10-P8.0-B10-L15-A60')):
            self.assertTrue(failed(a, Drawn(b).measured()), (a, b))
            self.assertTrue(failed(b, Drawn(a).measured()), (b, a))

    def test_a_missing_measurement_fails(self):
        code = 'SLANAA10-P8.0-B14-L15-A30-E3'
        self.assertGreater(len(failed(code, ({'bodies': []}, [], []))), 10)
        measurement, edges, _ = Drawn(code).measured()
        self.assertIn('threads', failed(code, (measurement, edges, [])))

    def test_the_relief_is_never_level_with_a_flange_flat(self):
        """A pin wall that touches a flange flat along one point is a shape no solid modeler draws reliably."""
        for table in (cat.THREADED, cat.FLAT):
            for r in table.values():
                h = float(r['H'])
                for p in range(round(10 * float(r['p_min'])), round(10 * float(r['p_max'])) + 1):
                    for flat in (h / 2 - 1, cat.WRENCH[str(r['H'])] / 2):
                        self.assertGreater(abs(p / 20 - .06 - flat), .005)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('SLANAA6-P6.8-B14-L8-A30-E2', 'SLATAB8-P7.5-B15-A60', 'R-SANAB10-P4.5-B10-L5-A60-KD'):
            self.assertEqual(self.same(code), (code, None))

    def test_other_spellings(self):
        for code in ('slanaa6-p6.8-b14-l8-a30-e2', 'SLANA A6-P6.80-B14.0-L8-A30-E2'):
            self.assertEqual(self.same(code), ('SLANAA6-P6.8-B14-L8-A30-E2', None))
        self.assertEqual(self.same('SLATAB8-P7-B15-A60'), ('SLATAB8-P7.0-B15-A60', None))

    def test_codes_txt(self):
        seen = 0
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
                self.assertEqual(self.same(code), (None, message))
                seen += 1
            elif line and not line.startswith('#'):
                self.assertEqual(self.same(line), (line, None))
        self.assertGreater(seen, 55)

    def test_the_named_code_is_a_code(self):
        found = [m[1] for m in (re.search(r'; write (\S+) \(', line) for line in (GEN.dir / 'codes.txt').read_text().splitlines()) if m]
        self.assertGreaterEqual(len(found), 2)
        for code in found:
            self.assertEqual(self.same(code), (code, None))

    def test_both_readers_agree_on_random_codes(self):
        rng = random.Random(1650)
        pick = rng.choice
        ps = '3 3.0 3.4 4.5 5.0 5.1 6.5 6.8 6.85 7.0 7.1 7.50 8.0 8.1 9.0 10.0 12.0 12.1 13.0 14.1 18.0 18.1 0.5 .5 5. 1.2.3 06.8'.split()
        for _ in range(6000):
            code = pick([*cat.TYPES, 'slana', 'SLAN', 'r-satd']) + pick(['', '', '', ' ', '-']) + pick('AABBabC') + pick(['', '', '', ' ', '-'])
            code += pick('6 8 10 10T 10t 12 16 7 20 06 T'.split()) + '-P' + pick(ps) + pick(['', '', '', '', ' ']) + '-B' + pick('1 2 4 5 12 13 14 30 31 5.5 014'.split())
            if rng.random() < .55:
                code += '-L' + pick('5 8 10 12 15 18 20 7 8.0 8.5'.split())
            code += '-A' + pick('30 60 90 120 45 60.0'.split())
            if rng.random() < .6:
                code += '-E' + pick('0 1 2 5 10 11 2.5 X'.split())
            if rng.random() < .5:
                code += '-' + pick('KC KD SC MC3 MC5 MC6 MC8 MC10 MC7 MC MC05 FC10 FC30 FC31 FC5 FC RTC1 RTC4 MK kd XX KD-SC KD- 5'.split())
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertEqual(ours[1], cat.NOT_A_CODE, code)
            else:
                self.assertEqual(theirs, ours, repr(code))

    def test_a_missing_table_value_is_named(self):
        for table, row, column in (('angles', '60', 'tan_half'), ('sizes', 'flat-8', 'h1'), ('limits', 'b_max', 'value')):
            reader = rhai_reader.Reader(FOLDER)
            reader.tables[table][1][row][column] = None
            reply, message = reader.parse('SLATAB8-P7.5-B15-A60')
            self.assertIsNone(reply)
            self.assertEqual(message, f'a table value the reader needs is missing: {table}/{row}/{column} has no value')

    def test_no_code_of_another_generator(self):
        for code in ('SLANAA6-P6.8-B14-L8-A30-E2', 'D-SATDA16-P18.0-B14-A120-E4', 'R-SANAB10-P4.5-B10-L5-A60-KD'):
            self.assertEqual(registry.find(code).id, ID)

    def test_the_check_reaches_the_body_under_another_spelling_of_the_code(self):
        asked, real = [], checker.run_measure

        def measure(sc_path, commands, out, name):
            asked.extend(c['params']['body'] for c in commands if 'body' in c['params'])
            raise SystemExit('stop before measuring')
        checker.run_measure = measure
        try:
            with self.assertRaises(SystemExit):
                model.spec_check(GEN, GEN.parse('SLATAB8-P7.50-B15-A60'), Path('x.sc'), Path('.'), 'Pin', 'SLATAB8-P7.50-B15-A60')
        finally:
            checker.run_measure = real
        self.assertEqual(asked, ['Main'])
        self.assertIn('Main', {c['params'].get('body_name') for c in RECIPE})


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables(DESIGN).items():
            with (FOLDER / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(FOLDER), [])

    def test_threads_are_picked_on_a_wall_that_exists(self):
        commands = []                                    # the helper reads coordinates only: a line to a named end is left out
        for c in RECIPE:
            if c['command'] != 'sketch.line' or not any(isinstance(q, str) for q in c['params']['points']):
                commands.append(c)
        self.assertEqual(thread_picks.check_picks(self, commands, DESIGN), 2)

    def test_every_switched_feature_has_both_rules(self):
        rules = next(c['params']['rules'] for c in RECIPE if c['command'] == 'config.rule')
        for name in {r['effect']['feature'] for r in rules}:
            self.assertEqual({r['effect']['value'] for r in rules if r['effect']['feature'] == name}, {True, False}, name)

    def test_the_part_text_fits(self):
        for code in VALID:
            text = READER.parse(code)[0]['properties']['description']
            self.assertLess(len(text), 512)
            self.assertEqual('undercut' in text, 'SAN' in code and 'D-S' not in code or 'SLAN' in code, code)

    def test_every_match_pattern_reads_its_examples(self):
        import tomllib
        for match in tomllib.loads((GEN.dir / 'generator.toml').read_text())['declares']['matches']:
            for code in match['examples']:
                self.assertRegex(code, re.compile(match['pattern'], re.I))
                self.assertIsNone(python(code)[1], code)
            for code in match['negative_examples']:
                self.assertIsNone(re.search(match['pattern'], code, re.I), code)
        self.assertIsNotNone(fieldtemplate.load(FOLDER).match('SLATAB8-P7.5-B15-A60'))


if __name__ == '__main__':
    unittest.main()
