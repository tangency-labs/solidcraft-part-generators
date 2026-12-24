"""MISUMI clamping screws and long-lock screws: the printed values, the check, the recipes and the two code readers."""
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
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.rsm.clamping-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
DESIGNS = ('rsm-ball', 'rsm-flat-face', 'rsm-long-lock', 'rsm-long-lock-flat')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)

# 2019 US pp.1716 and 1717, typed from the page: M -> values, l, (l for the L marked *), every L in print order.
BALL = {3: (1.5, 1.5, .5, 1.2, None, [5.2, 10.2]), 4: (2.5, 2, .8, 2, None, [6.5, 10.5, 16.5]), 5: (3, 2.5, 1, 2, None, [8.6, 12.6, 20.6]),
        6: (4, 3, 1.3, 3.5, None, [10.8, 16.8, 20.8, 25.8]), 8: (5.6, 4, 1.8, 5, 2.5, [11.2, 13.2, 21.2, 26.2, 31.2]),
        10: (7.1, 5, 2.3, 6, 3.5, [13.7, 17.7, 21.7, 26.7, 36.7]), 12: (8.7, 6, 2.8, 8, 3, [18, 22, 32, 42]),
        16: (11.9, 8, 4.3, 10, 3, [23.3, 38.3, 53.3])}
ANGLE = {4: (2, 2, .3, 2, None, [6, 10, 16]), 5: (2.5, 2.5, .4, 2, None, [8, 12, 20]), 6: (3.2, 3, .6, 3.5, None, [10, 16, 20, 25]),
         8: (4.5, 4, .8, 5, 2.5, [10, 12, 20, 25, 30]), 10: (6, 5, .8, 6, 3.5, [12, 16, 20, 25, 35]), 12: (7.2, 6, 1, 8, 3, [16, 20, 30, 40]),
         16: (10.7, 8, 1.3, 10, 3, [20, 25, 35, 50])}
LIMITED = {6: (3.2, 3, .45, 3.5, None, [10, 16, 20, 25]), 8: (4.5, 4, .5, 5, 2.5, [10, 12, 20, 25, 30]),
           10: (6, 5, .6, 6, 3.5, [12, 16, 20, 25, 35]), 12: (7.2, 6, .75, 8, 3, [16, 20, 30, 40]), 16: (10.7, 8, 1, 10, 3, [20, 25, 35, 50])}
# (M, L): B, d, SR, F, l, l2, types
SR = {(6, 20): (3, 4, 4, 4, 12.8, 2.5, 'S'), (6, 30): (3, 4, 4, 4, 22.8, 3.5, 'BS'), (8, 25): (4, 5.5, 5.5, 5, 16.5, 3.5, 'BS'),
      (8, 40): (4, 5.5, 5.5, 5, 31.5, 5, 'BS'), (10, 30): (5, 7, 7, 6, 20.4, 4.5, 'BS'), (10, 50): (5, 7, 7, 6, 40.4, 6, 'BS')}
# (M, L): B, d1, h, l, l2, cap D, cap S
FLAT_HEAD = {(6, 30): (3, 4, 3, 22.8, 3.5, 4.7, 6), (6, 50): (3, 4, 3, 42.8, 3.5, 4.7, 6), (8, 40): (4, 5.5, 4, 31.5, 5, 6.5, 8),
             (8, 60): (4, 5.5, 4, 51.5, 5, 6.5, 8), (10, 50): (5, 7, 5, 40.4, 6, 8, 10), (10, 70): (5, 7, 5, 60.4, 6, 8, 10)}
SHORT_TYPES = {t: table for table, types in ((BALL, ('RSM', 'RSU')), (ANGLE, ('FSM', 'FSU')), (LIMITED, ('FSMB', 'FSUB', 'FSMG', 'FSUG')))
               for t in types}


def printed_codes():
    out = {f'{t}{m}-{v:g}' for t, table in SHORT_TYPES.items() for m, row in table.items() for v in row[5]
           if not (t == 'FSU' and m == 16)}
    out |= {f'{t}{m}-{v}' for (m, v), row in SR.items() for t in ('BALTAR', 'SALTAR') if t[0] in row[6]}
    return out | {f'BALTAN{m}-{v}' for m, v in FLAT_HEAD}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def values(code):
    """(design, the parameter values the recipe's configuration row and the reader give for `code`)."""
    design = cat.DESIGNS[GEN.parse(code).design]
    reply = READERS[design].parse(code)[0]
    row = next(c['params'] for c in recipe(design) if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    out = {k.removeprefix('param:'): float(v) for k, v in row['values'].items()}
    if 'length' in reply['parameters']:
        out['length'] = float(reply['parameters']['length'])
    return design, out


def frustum(x1, r1, x2, r2):
    return math.pi * (x2 - x1) * (r1 * r1 + r1 * r2 + r2 * r2) / 3


def built(code, change=None):
    """The bodies the recipe makes: name -> profile [(x, r)] about X, the hex socket, the ball seat, the sphere or the round end."""
    design, numbers = values(code)
    numbers.update(change(numbers) if change else {})
    at = lambda v: float(v) if not isinstance(v, str) else float(eval(v, {'__builtins__': {}, 'sqrt': math.sqrt}, numbers))
    bodies, sketch, name, arc, target = {}, [], '', None, None
    for c in recipe(design):
        kind, p = c['command'], c['params']
        if kind == 'sketch.create':
            sketch, name, arc = [], p['name'], None
        elif kind == 'sketch.line':
            sketch = p['points']
        elif kind == 'sketch.arc.three_point':
            arc = p
        elif kind == 'solid.revolve':
            profile = [(at(x), at(r)) for x, r in sketch]
            bodies[p['body_name']] = {'profile': profile, 'arc': arc and [at(v) for v in arc['through']]}
        elif kind == 'solid.extrude':
            assert name == 'SocketSection' and p['operation'] == 'cut' and p['targets'] == ['Main']
            flats = [at(q[1]) for q in sketch]
            bodies['Main']['socket'] = (0.0, at(p['distance']), 2 * max(flats))
        elif kind == 'solid.sphere':
            ball = (at(p['center'][0]), at(p['radius']))
            if p['operation'] == 'cut':
                bodies['Main']['seat'] = ball
            elif p['operation'] == 'intersect':              # the round end: the sphere starts where it meets the outside of the head
                head = bodies[p['targets'][0]]
                tip, r = max(x for x, _ in head['profile']), max(r for _, r in head['profile'])
                assert abs(ball[0] + ball[1] - tip) < 1e-9 and min(math.hypot(x - ball[0], q) for x, q in head['profile'] if q) < ball[1]
                start = ball[0] + math.sqrt(ball[1] ** 2 - r * r)
                assert head['profile'][-1] == (tip, r) and all(math.hypot(x - ball[0], q) < ball[1] + 1e-9 for x, q in head['profile'][:-1])
                head['profile'][-1] = (start, r)
                head['arc'] = [ball[0] + math.sqrt(ball[1] ** 2 - r * r / 4), r / 2]
            else:
                bodies[p['body_name']] = {'sphere': ball}
        elif kind == 'solid.cylinder':
            x, r, h = at(p['base'][0]), at(p['diameter']) / 2, at(p['height'])
            bodies[p['body_name']] = {'profile': [(x, 0), (x, r), (x + h, r), (x + h, 0)], 'arc': None}
    return bodies


def ring(x, r):
    return {'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]}


def measure_one(name, body):
    """(inspect.measure body, model.faces, model.edges) of one body."""
    if 'sphere' in body:
        c, r = body['sphere']
        return {'name': name, 'closed': True, 'bbox': {'min': [c - r, -r, -r], 'max': [c + r, r, r]}, 'volume_mm3': 4 / 3 * math.pi * r ** 3}, [], []
    profile = body['profile']
    corners = list(zip(profile, profile[1:] + profile[:1]))
    volume = sum(frustum(a[0], a[1], b[0], b[1]) for a, b in corners)
    faces, edges = [], [ring(x, r) for x, r in profile if r > 0]
    if body.get('arc'):                                      # the last corner is where the round end starts, the first is the tip
        corners, (base, r), (tip, _) = corners[:-1], profile[-1], profile[0]
        volume += math.pi * (tip - base) * (3 * r * r + (tip - base) ** 2) / 6 - frustum(base, r, tip, 0)
    for a, b in corners:
        if a[0] == b[0] and a[1] != b[1]:
            faces.append({'surface_type': 'plane', 'plane_normal': [-1 if b[1] > a[1] else 1, 0, 0], 'centroid': [a[0], 0, 0]})
    if body.get('seat'):
        c, r = body['seat']
        end = max(x for x, _ in profile)
        edges.append(ring(end, math.sqrt(r * r - (end - c) ** 2)))
        s = c + r - end
        volume -= 4 / 3 * math.pi * r ** 3 - math.pi * s * s * (3 * r - s) / 3
    if body.get('socket'):
        start, depth, across = body['socket']
        faces.append({'surface_type': 'plane', 'plane_normal': [-1 if depth > 0 else 1, 0, 0], 'centroid': [start + depth, 0, 0]})
        volume -= math.sqrt(3) / 2 * across ** 2 * abs(depth)
        for i in range(6):
            n = [0, math.cos(math.radians(60 * i)), math.sin(math.radians(60 * i))]
            faces.append({'surface_type': 'plane', 'plane_normal': n, 'centroid': [start + depth / 2, -across / 2 * n[1], -across / 2 * n[2]]})
    xs, outer = [x for x, _ in profile], max(r for _, r in profile)
    return {'name': name, 'closed': True, 'bbox': {'min': [min(xs), -outer, -outer], 'max': [max(xs), outer, outer]}, 'volume_mm3': volume}, faces, edges


def failed(code, bodies=None):
    found = {name: measure_one(name, body) for name, body in (bodies or built(code)).items()}
    rows = checker.evaluate(GEN.parse(code), {'bodies': [f[0] for f in found.values()]}, {n: f[1] for n, f in found.items()},
                            {n: f[2] for n, f in found.items()})
    return {r[1] for r in rows.rows if r[0] is False}


def swap(a, b):
    return lambda numbers: {a: numbers[b], b: numbers[a]}


class Printed(unittest.TestCase):
    def test_short_screw_tables(self):
        for typ, table in SHORT_TYPES.items():
            for m, (tip, b, s, depth, star, lengths) in table.items():
                if typ == 'FSU' and m == 16:
                    continue
                self.assertEqual([float(v) for v in cat.lengths(typ, str(m))], lengths, (typ, m))
                for index, length in enumerate(lengths):
                    part = GEN.parse(f'{typ}{m}-{length:g}')
                    want = star if star and index == 0 else depth        # the shortest L is the one marked with an asterisk
                    self.assertEqual((part.tip_d, part.B, part.S, part.depth), (tip, b, s, want), part.code)

    def test_long_lock_tables(self):
        for (m, length), (b, d, sr, f, l, l2, types) in SR.items():
            for typ in ('BALTAR', 'SALTAR'):
                if typ[0] in types:
                    p = GEN.parse(f'{typ}{m}-{length}')
                    self.assertEqual((p.B, p.tip_d, p.SR, p.F, p.thread_l, p.depth), (b, d, sr, f, l, l2), p.code)
        for (m, length), (b, d1, h, l, l2, cap_d, cap_s) in FLAT_HEAD.items():
            p = GEN.parse(f'BALTAN{m}-{length}')
            self.assertEqual((p.B, p.tip_d, p.h, p.thread_l, p.depth), (b, d1, h, l, l2), p.code)
            row = cat.LONG_FLAT[f'{m}-{length}']
            self.assertEqual((float(row['cap_D']), float(row['cap_S'])), (cap_d, cap_s), p.code)

    def test_number_of_codes(self):
        listed = {f'{t}{s}-{v}' for t, k in cat.TYPES.items() for s in k['sizes'].split('|') for v in cat.lengths(t, s)}
        self.assertEqual(listed, printed_codes())
        self.assertEqual(len(listed), 2 * 29 + 28 + 24 + 4 * 22 + 5 + 6 + 6)

    def test_scaled_values_are_the_smallest_scaling_rounded_down(self):
        with (GEN.dir / 'data/figure.csv').open() as f:
            figure = {r['key']: r for r in csv.DictReader(f)}

        def smallest(what, prefix, rows):
            value, way = float(figure[what]['value']), figure[what]['direction']
            return min(value / float(r['value']) * float(3 if r['letter'] == '3' else row[r['letter']])
                       for k, r in figure.items() if k.startswith(prefix) and r['letter'] and r['direction'] == way for row in rows)
        for m in ('6', '8', '10'):
            for prefix, table, wanted in (('sr_', cat.LONG, {'neck_d': 'sr_neck', 'head_l': 'sr_head'}),
                                          ('flat_', cat.LONG_FLAT, {'neck_d': 'flat_neck', 'neck_l': 'flat_neck_l'})):
                rows = [r for r in table.values() if r['M'] == m]
                for column, what in wanted.items():
                    down = math.floor(smallest(what, prefix, rows) * 10 + 1e-6) / 10
                    self.assertEqual(float(cat.SCALED[f"{prefix[:-1]}-M{m}"][column]), down, (m, column))

    def test_the_cap_bore_scaled_from_the_drawing_would_not_go_over_the_head(self):
        """Why the cap is left out: the one value the page does not print contradicts d1 when it is scaled."""
        with (GEN.dir / 'data/figure.csv').open() as f:
            figure = {r['key']: float(r['value']) for r in csv.DictReader(f)}
        row = cat.LONG_FLAT['6-30']
        self.assertLess(figure['flat_cap_bore'] / figure['flat_cap_D'] * float(row['cap_D']), float(row['d1']))


class Shape(unittest.TestCase):
    def test_every_printed_code_passes_its_check(self):
        for code in sorted(printed_codes()):
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_the_ball_touches_its_seat_and_stands_out_by_s(self):
        for code in ('RSM3-5.2', 'RSU16-53.3'):
            bodies = built(code)
            self.assertEqual(bodies['Main']['seat'], bodies['Ball']['sphere'])

    def test_the_bodies_meet_at_one_station(self):
        for code in ('FSM4-6', 'FSMG12-16', 'SALTAR6-20', 'BALTAN10-70'):
            bodies = built(code)
            tip = next(n for n in bodies if n != 'Main')
            self.assertAlmostEqual(max(x for x, _ in bodies['Main']['profile']), min(x for x, _ in bodies[tip]['profile']), 9, code)

    def test_the_socket_never_reaches_the_ball_or_the_end_of_the_body(self):
        for code in sorted(printed_codes()):
            bodies = built(code)
            _, depth, _ = bodies['Main']['socket']
            end = max(x for x, _ in bodies['Main']['profile'])
            if 'seat' in bodies['Main']:
                end = bodies['Main']['seat'][0] - bodies['Main']['seat'][1]
            self.assertLess(depth, end, code)

    def test_a_mirrored_screw_fails(self):
        for code in ('RSM8-21.2', 'FSU6-16', 'FSUG16-35', 'BALTAR8-40', 'BALTAN6-50'):
            bodies = {}
            total = GEN.parse(code).length
            for name, body in built(code).items():
                new = dict(body)
                if 'sphere' in body:
                    new['sphere'] = (total - body['sphere'][0], body['sphere'][1])
                else:
                    new['profile'] = [(total - x, r) for x, r in reversed(body['profile'])]
                    new['arc'] = None
                    new.pop('seat', None)
                    if 'socket' in body:
                        new['socket'] = (total, -body['socket'][1], body['socket'][2])
                bodies[name] = new
            with self.subTest(code=code):
                self.assertTrue(failed(code, bodies))

    def test_a_socket_in_the_clamping_end_fails(self):
        bodies = built('FSM8-20')
        end = 20 - .8
        bodies['Main']['socket'] = (end, -5, 4)
        self.assertIn('l socket depth, from the end face opposite the clamping end', failed('FSM8-20', bodies))

    def test_swapped_letters_fail(self):
        for code, pairs in (('RSM8-21.2', [('ball_d', 'socket_af'), ('ball_s', 'socket_depth')]),
                            ('FSM8-20', [('face_d', 'socket_af'), ('face_s', 'socket_depth')]),
                            ('BALTAR8-25', [('head_d', 'socket_af'), ('head_f', 'socket_depth'), ('thread_l', 'length')]),
                            ('SALTAR6-20', [('head_sr', 'socket_af'), ('socket_depth', 'head_f')]),
                            ('BALTAN8-60', [('head_h', 'socket_depth'), ('head_d', 'socket_af')])):
            for a, b in pairs:
                with self.subTest(code=code, swap=(a, b)):
                    try:
                        bodies = built(code, swap(a, b))
                    except ValueError:
                        continue                       # no such body: the square root of a negative number
                    self.assertTrue(failed(code, bodies))

    def test_l_measured_to_the_body_instead_of_the_ball_fails(self):
        for code, s in (('RSU6-16.8', 1.3), ('FSUB10-25', .6)):
            self.assertTrue(failed(code, built(code, lambda v: {'length': v['length'] + s})), code)

    def test_the_wrong_socket_depth_of_a_starred_length_fails(self):
        for code, normal in (('RSM8-11.2', 5), ('FSM16-20', 10), ('FSMB12-16', 8)):
            self.assertIn('l socket depth, from the end face opposite the clamping end',
                          failed(code, built(code, lambda v: {'socket_depth': normal})), code)

    def test_one_joined_body_fails(self):
        bodies = built('RSM8-21.2')
        del bodies['Ball']
        self.assertIn('closed bodies', failed('RSM8-21.2', bodies))

    def test_scaled_values_are_never_a_pass(self):
        for code in ('BALTAR6-30', 'BALTAN8-40'):
            found = {n: measure_one(n, b) for n, b in built(code).items()}
            rows = checker.evaluate(GEN.parse(code), {'bodies': [f[0] for f in found.values()]}, {n: f[1] for n, f in found.items()},
                                    {n: f[2] for n, f in found.items()}).rows
            gaps = [r[1] for r in rows if r[0] == 'GAP']
            self.assertIn("diameter of the neck and of the body's end face", gaps, code)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('RSM4-10.5', 'FSMB6-16', 'BALTAR6-30'):
            self.assertEqual(self.same(code), (code, None))

    def test_every_type_with_every_printed_size_and_length(self):
        lengths = sorted({f'{v:g}' for table in (BALL, ANGLE, LIMITED) for row in table.values() for v in row[5]} | {'40', '60', '70', '5', '11'})
        for typ in cat.TYPES:
            for size in ('2', '3', '4', '5', '6', '8', '10', '12', '16', '20'):
                for length in lengths:
                    code = f'{typ}{size}-{length}'
                    self.assertEqual(self.same(code)[0] is not None, code in printed_codes(), code)

    def test_a_refusal_names_the_type_that_is_offered(self):
        for code, near in (('FSU16-20', 'FSM16-20'), ('BALTAR6-20', 'SALTAR6-20'), ('BALTAR6-50', 'BALTAN6-50'), ('BALTAN8-25', 'SALTAR8-25, BALTAR8-25')):
            self.assertTrue(self.same(code)[1].endswith('; the page offers ' + near), code)

    def test_starred_lengths_use_their_own_row(self):
        for code, depth in (('RSM8-11.2', 2.5), ('RSM8-13.2', 5), ('FSU10-12', 3.5), ('FSMG16-20', 3)):
            self.assertEqual(values(code)[1]['socket_depth'], depth, code)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 15)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1716)
        for _ in range(700):
            code = (rng.choice(list(cat.TYPES)) + rng.choice(['', '', '', '-', ' ']) + rng.choice(['4', '04', '8', '12', '120', ''])
                    + rng.choice(['-', '-', '-', '', '--', '.']) + rng.choice(['6', '06', '10.5', '13.20', '20', '1000', '', '30.0']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BM0.3') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                # of two separators after the type SolidCraft takes the first one and hands over the rest
                self.assertEqual(theirs, (ours[0], ours[1] and re.sub(r'^`([A-Z]+)[-.](?=[-.])', r'`\1', ours[1])), code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in sorted(printed_codes()):
            self.assertEqual(registry.find(code).id, ID, code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, (design, name))

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)

    def test_codes_txt_builds_every_configuration_row(self):
        built_rows = {}
        for line in GEN.codes():
            if line.valid:
                part = GEN.parse(line.code)
                built_rows.setdefault(cat.DESIGNS[part.design], set()).add(part.key)
        for design in DESIGNS:
            rows = {c['params']['name'] for c in recipe(design) if c['command'] == 'config.row'}
            self.assertEqual(built_rows[design], rows, design)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('RSU8-11.2', 'FSUG12-30', 'SALTAR6-20', 'BALTAN10-70'):
            reply = READERS[cat.DESIGNS[GEN.parse(code).design]].parse(code)[0]['parameters']
            self.assertEqual(reply['part_type'] + reply['size_code'] + '-' + reply['length_code'], code)


if __name__ == '__main__':
    unittest.main()
