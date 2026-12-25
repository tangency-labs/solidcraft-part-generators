"""MISUMI tapped height adjusting pins: the printed values, the check, the recipe rows and the two code readers."""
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
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

ID = 'misumi.jprm.tapped-height-pin'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def reply(code):
    """(design, what its code reader gives SolidCraft)"""
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        raise AssertionError(f'{code}: {message}')
    return design, READERS[design].parse(code)[0]


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def recipe_rows(design):
    return {c['params']['name']: c['params']['values'] for c in recipe(design) if c['command'] == 'config.row'}


def state(code):
    """(design, every number of the recipe for `code`, the names of its suppressed features)"""
    design, answer = reply(code)
    texts = {c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add' and c['params']['unit'] == 'text'}
    values = {c['params']['name']: c['params']['expression'] for c in recipe(design) if c['command'] == 'parameters.add'}
    row = recipe_rows(design)[answer['configuration']]
    values.update({k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')})
    values.update(answer['parameters'])
    off = {k.removeprefix('suppress:') for k, v in row.items() if k.startswith('suppress:') and v}
    return design, {k: float(v) for k, v in values.items() if k not in texts}, off


def at(value, numbers):
    return float(value) if not isinstance(value, str) else eval(value, {'__builtins__': {}, 'sqrt': math.sqrt}, numbers)


def outline(design, numbers):
    """The half outline of the recipe's turned body: its points, and (start, end, radius) of its arc if it has one."""
    points, arc = [], None
    for c in recipe(design):
        if c['command'] == 'sketch.line' and not points:
            points = [(at(x, numbers), at(r, numbers)) for x, r in c['params']['points']]
        elif c['command'] == 'sketch.arc.three_point':
            end = [at(v, numbers) for v in c['params']['end']]
            through = [at(v, numbers) for v in c['params']['through']]
            start = points[-1]
            # the arc's center lies on the axis: the same distance from its start and from its end
            center = (end[0] ** 2 - start[0] ** 2 - start[1] ** 2) / (2 * (end[0] - start[0]))
            radius = end[0] - center
            assert abs(math.hypot(through[0] - center, through[1]) - radius) < 1e-9, 'the middle point is on the arc'
            arc = (start[0], end[0], radius)
            points.append(tuple(end))
        elif c['command'] == 'solid.revolve':
            break
    return points, arc


def circle(x, r):
    return {'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]}


def built(code):
    """What SolidCraft measures on the recipe for `code`, worked out from the recipe's own expressions."""
    design, numbers, off = state(code)
    points, arc = outline(design, numbers)
    loop = points + points[:1]
    volume = abs(sum(math.pi * (b[0] - a[0]) * (a[1] ** 2 + a[1] * b[1] + b[1] ** 2) / 3 for a, b in zip(loop, loop[1:])))
    if arc:                                                # the arc in place of its chord
        low, high, radius = arc
        height = high - low
        volume += math.pi * height ** 2 * (3 * radius - height) / 3
        volume -= math.pi * height * points[-2][1] ** 2 / 3
    edges = [circle(x, r) for x, r in points if r > 1e-9]
    low, high = min(p[0] for p in points), max(p[0] for p in points)
    outer = max(p[1] for p in points)
    threads = []
    for c in recipe(design):
        p = c['params']
        if c['command'] == 'solid.cylinder' and p['name'] not in off:
            base, height = at(p['base'][0], numbers), at(p['height'], numbers)
            a, b = max(low, base), min(high, base + height)
            r = at(p['diameter'], numbers) / 2
            volume -= math.pi * r * r * (b - a)
            edges += [circle(a, r), circle(b, r)]
            threads += [{'designation': t['params']['designation'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': a, 'end': b}
                        for t in recipe(design) if t['command'] == 'solid.thread' and t['params']['name'] not in off
                        and t['params']['name'].startswith(p['name'].replace('Bore', 'Thread'))]
    body = {'closed': True, 'volume_mm3': volume, 'bbox': {'min': [low, -outer, -outer], 'max': [high, outer, outer]}}
    return {'bodies': [body]}, edges, [], threads


def mirrored(shape):
    """The same body with its two ends exchanged."""
    measurement, edges, faces, threads = shape
    body = measurement['bodies'][0]
    total = body['bbox']['min'][0] + body['bbox']['max'][0]
    turn = lambda p: [total - p[0], p[1], p[2]]
    edges = [{k: turn(p) for k, p in edge.items()} for edge in edges]
    threads = [{**t, 'start': total - t['end'], 'end': total - t['start']} for t in threads]
    return measurement, edges, faces, threads


def failed(code, shape=None):
    """The names of the rows that fail when `code` is asked for and `shape` was made."""
    rows = checker.evaluate(GEN.parse(code), *(shape or built(code)))
    return {r[1] for r in rows.rows if not r[0]}


# 2019 US p.1640, typed from the page: size -> (L range, W range or None, thread, its depth)
HEXES = {'8': ((16, 50), None, 'M5', 8), '10': ((16, 50), None, 'M5', 8), '13': ((22, 50), None, 'M8', 12), '17': ((22, 50), None, 'M8', 12),
         '19': ((22, 50), None, 'M8', 12)}
ROUNDS = {'6': ((12, 30), None, 'M3', 5), '8': ((16, 30), None, 'M5', 8), '10': ((16, 50), (8, 9), 'M5', 8), '12': ((16, 50), (8, 11), 'M5', 8),
          '16': ((22, 50), (11, 15), 'M8', 12), '20': ((22, 50), (11, 19), 'M8', 12)}
DRILLS = {'M3': 2.5, 'M5': 4.2, 'M8': 6.8}
TYPES = [a + b for a in ('', 'B', 'H') for b in ('JPRM', 'JPHUF', 'JPHUW')]
turned_pin = built                      # the turned body and its bore, without the flats


def on_circle(x, r, angle):
    return [x, r * math.cos(angle), r * math.sin(angle)]


def shape_of(design, numbers, off):
    """What SolidCraft measures on the recipe with these numbers: (measurement, edges, faces, threads)."""
    commands = recipe(design)
    edges, faces, threads, length = [], [], [], numbers['length']
    if design == 'jprm-hex':
        points = next([[at(v, numbers) for v in p] for p in c['params']['points']] for c in commands if c['command'] == 'sketch.line')
        volume = 0
        for (y, z), (v, w) in zip(points, points[1:] + points[:1]):
            volume += (y * w - v * z) / 2 * length
            size = math.hypot(v - y, w - z)
            faces.append({'plane_normal': [0, (w - z) / size, (y - v) / size], 'centroid': [length / 2, (y + v) / 2, (z + w) / 2]})
            edges += [{'start': [x, y, z], 'mid': [x, (y + v) / 2, (z + w) / 2], 'end': [x, v, w]} for x in (0, length)]
        volume, wide, high = abs(volume), max(p[0] for p in points), max(p[1] for p in points)
        faces += [{'plane_normal': [side, 0, 0], 'centroid': [x, 0, 0]} for side, x in ((-1, 0), (1, length))]
    else:
        points, _ = outline(design, numbers)
        half = min([at(c['params']['corner'][1], numbers) for c in commands
                    if c['command'] == 'solid.box' and c['params']['name'] not in off and at(c['params']['corner'][1], numbers) > 0] or [99])
        other = max([at(c['params']['corner'][1], numbers) + at(c['params']['width'], numbers) for c in commands
                     if c['command'] == 'solid.box' and c['params']['name'] not in off and at(c['params']['corner'][1], numbers) < 0] or [-99])
        assert abs(half + other) < 1e-9, 'the two flats stand alike'
        outer = max(p[1] for p in points)
        volume = 0
        for (a, r), (b, s) in zip(points, points[1:]):
            for i in range(2000 if b > a else 0):
                radius = r + (s - r) * (i + .5) / 2000
                inside = math.acos(min(1, half / radius))                # the angle of each cut segment
                volume += (b - a) / 2000 * radius ** 2 * (math.pi - 2 * inside + math.sin(2 * inside))
        for x, r in points:
            if r and half < r:
                first = math.acos(half / r)
                edges += [{'start': on_circle(x, r, turn + first), 'mid': on_circle(x, r, turn + math.pi / 2), 'end': on_circle(x, r, turn + math.pi - first)}
                          for turn in (0, math.pi)]
            elif r:
                edges.append(circle(x, r))
        if half < outer:
            faces += [{'plane_normal': [0, side, 0], 'centroid': [length / 2, side * half, 0]} for side in (1, -1)]
        wide, high = min(half, outer), outer
    bore = next(c['params'] for c in commands if c['command'] == 'solid.cylinder')
    base, r = at(bore['base'][0], numbers), at(bore['diameter'], numbers) / 2
    a, b = max(0, base), min(length, base + at(bore['height'], numbers))
    volume -= math.pi * r * r * (b - a)
    edges += [circle(a, r), circle(b, r)]
    threads = [{'designation': c['params']['designation'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': a, 'end': b}
               for c in commands if c['command'] == 'solid.thread' and c['params']['name'] not in off]
    body = {'closed': True, 'volume_mm3': volume, 'bbox': {'min': [0, -wide, -high], 'max': [length, wide, high]}}
    return {'bodies': [body]}, edges, faces, threads


def built(code):
    return shape_of(*state(code))


class Printed(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual({k: ((r['L_min'], r['L_max']), None, r['M'], r['l']) for k, r in cat.HEXES.items()}, HEXES)
        self.assertEqual({k: ((r['L_min'], r['L_max']), (r['W_min'], r['W_max']) if r['W_min'] else None, r['M'], r['l']) for k, r in cat.ROUNDS.items()}, ROUNDS)
        self.assertEqual({k: str(r['B']) for k, r in cat.HEXES.items()} | {k: str(r['D']) for k, r in cat.ROUNDS.items()}, {k: k for k in [*HEXES, *ROUNDS]})
        self.assertEqual(sorted(cat.TYPES), sorted(TYPES))

    def test_the_printed_note_on_w(self):
        """M+2 < W < D, and wrench flats from D 10."""
        for size, (_, flats, thread, _) in ROUNDS.items():
            self.assertEqual(flats is not None, int(size) >= 10)
            if flats:
                self.assertEqual(flats, (int(thread[1:]) + 3, int(size) - 1))

    def test_recipe_rows(self):
        def want(name, size, sizes, threads, flats=None):
            _, _, thread, depth = sizes[size]
            return {name: size, 'param:tap_d': f'{DRILLS[thread]:g}', 'param:tap_l': str(depth), **{f'suppress:TapThread{t}': t != thread for t in threads},
                    **({} if flats is None else {'suppress:FlatPlus': not flats, 'suppress:FlatMinus': not flats})}
        self.assertEqual(recipe_rows('jprm-hex'), {k: want('param:hex_b', k, HEXES, ('M5', 'M8')) for k in HEXES})
        self.assertEqual(recipe_rows('jprm-round'), {**{f'F{k}': want('param:outer_d', k, ROUNDS, DRILLS, False) for k in ROUNDS},
                                                     **{f'W{k}': want('param:outer_d', k, ROUNDS, DRILLS, True) for k, r in ROUNDS.items() if r[1]}})


class Limits(unittest.TestCase):
    def test_every_type_and_size_at_the_ends_of_its_ranges(self):
        for typ in TYPES:
            for size in ('5', *dict.fromkeys([*HEXES, *ROUNDS])):
                row = (HEXES if typ.endswith('RM') else ROUNDS).get(size)
                flats = typ.endswith('W')
                known = row is not None and (not flats or row[1] is not None)
                low, high = row[0] if row else (20, 20)
                tail = f'-W{row[1][0]}' if flats and known else '-W8' if flats else ''
                cases = [(f'{low}.00{tail}', True), (f'{high}.00{tail}', True), (f'{low - 1}.99{tail}', False), (f'{high}.01{tail}', False)]
                if flats and known:
                    cases += [(f'{low}.00-W{w}', row[1][0] <= w <= row[1][1]) for w in range(6, 22)]
                for text, ok in cases:
                    code = f'{typ}{size}-{text}'
                    self.assertEqual(python(code)[1] is None, ok and known, code)
                    self.assertEqual(solidcraft(code), python(code))

    def test_the_chamfer_keeps_the_end_circle_off_the_flats(self):
        for size, (_, flats, *_) in ROUNDS.items():
            for w in range(flats[0], flats[1] + 1) if flats else ():
                code = f'JPHUW{size}-30.00-W{w}'
                want = .4 if w == int(size) - 1 else .5
                self.assertEqual((GEN.parse(code).chamfer, reply(code)[1]['parameters']['cham']), (want, want), code)
                self.assertGreater(int(size) / 2 - want, w / 2 + .05, code)

    def test_one_spelling_per_part(self):
        for code in ('JPRM8-20', 'JPRM8-20.0', 'jprm8-20.00', 'JPRM-8-20.00', 'JPRM 8-20.00'):
            self.assertEqual(python(code), ('JPRM8-20.00', None))
            self.assertEqual(solidcraft(code), ('JPRM8-20.00', None))

    def test_a_missing_hyphen_is_answered_with_the_code(self):
        self.assertEqual(python('JPRM820.00')[1], 'JPRM820.00: did you mean JPRM8-20.00?')
        self.assertEqual(python('JPHUW10-20.00W8')[1], 'JPHUW10-20.00W8: did you mean JPHUW10-20.00-W8?')

    def test_counterbored_pins_are_left_to_their_own_generator(self):
        self.assertEqual(rhai_reader.read(GEN.dir, 'JPHU3-10.00'), (None, 'no template'))
        self.assertIsNone(python('JPHUZ5-10.00-20')[0])


class Shape(unittest.TestCase):
    def changed(self, code, **by):
        """The failing rows when the recipe is built with other numbers."""
        design, numbers, off = state(code)
        numbers.update(by)
        return failed(code, shape_of(design, numbers, off))

    def test_the_turned_body_is_worked_out_alike(self):
        for code in ('JPHUF6-20.00', 'JPHUF20-50.00'):
            self.assertAlmostEqual(turned_pin(code)[0]['bodies'][0]['volume_mm3'], built(code)[0]['bodies'][0]['volume_mm3'], 3)

    def test_a_wrong_dimension_fails(self):
        for code, changes in (
                ('JPRM8-20.00', (('length', 20.02, 'L end face to end face'), ('hex_b', 8.1, 'B across the flats, flats at 0 and 180 degrees'),
                                 ('tap_l', 9, 'M thread in the left end face: to x'))),
                ('JPHUF10-20.00', (('length', 20.02, 'L end face to end face'), ('outer_d', 10.1, 'D diameter'), ('cham', .6, 'C0.5 or less on the left outer edge'))),
                ('JPHUW16-30.00-W13', (('flat_w', 13.1, 'W across the wrench flats, flats at 0 and 180 degrees'), ('outer_d', 16.1, 'D diameter')))):
            self.assertEqual(self.changed(code), set(), code)
            for name, value, row in changes:
                self.assertIn(row, self.changed(code, **{name: value}), (code, name))

    def test_b_taken_across_the_corners_fails(self):
        self.assertIn('B across the flats, flats at 0 and 180 degrees', self.changed('JPRM8-20.00', hex_b=8 * math.sqrt(3) / 2))

    def test_swapped_w_and_d_fail(self):
        self.assertIn('D diameter', self.changed('JPHUW16-30.00-W13', outer_d=13, flat_w=12))

    def test_missing_or_turned_flats_fail(self):
        code = 'BJPHUW10-17.00-W8'
        measurement, edges, faces, threads = built(code)
        self.assertEqual(failed(code, (measurement, edges, faces, threads)), set())
        self.assertIn('W across the wrench flats: angles of the flat sides', failed(code, (measurement, edges, [], threads)))
        turned = [{**f, 'plane_normal': [0, 0, f['plane_normal'][1]], 'centroid': [f['centroid'][0], 0, f['centroid'][1]]} for f in faces]
        self.assertIn('W across the wrench flats: angles of the flat sides', failed(code, (measurement, edges, turned, threads)))
        self.assertIn('W across the wrench flats: angles of the flat sides', failed('JPHUF10-17.00', built(code)))

    def test_a_tap_from_the_other_end_fails(self):
        for code in ('JPRM8-20.00', 'JPHUF6-20.00', 'BJPHUW10-17.00-W8'):
            self.assertIn('M thread in the left end face: from x', failed(code, mirrored(built(code))))


class Common(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(self.same(line.code)[1], None)
                    self.assertEqual(failed(line.code), set())

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 8)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_row_is_built_by_a_sample_code(self):
        used = {(design, answer['configuration']) for design, answer in (reply(l.code) for l in GEN.codes() if l.valid)}
        self.assertEqual(used, {(design, row) for design in READERS for row in recipe_rows(design)})

    def test_mirrored_parts_fail(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertTrue(failed(line.code, mirrored(built(line.code))))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1640)
        good = [l.code for l in GEN.codes()]
        letters = '0123456789.-ABCDEFGHLMNPQRTWXZ '
        for _ in range(900):
            code = rng.choice(good)
            for _ in range(rng.choice([1, 1, 2, 3])):
                i = rng.randrange(len(code))
                code = rng.choice([code[:i] + code[i + 1:], code[:i] + rng.choice(letters) + code[i:],
                                   code[:i] + rng.choice(letters) + code[i + 1:]]) or 'X'
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertIsNone(ours[0], code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_letter_in_any_field_is_refused_alike(self):
        for line in GEN.codes():
            if line.valid:
                for i, c in enumerate(line.code):
                    if c.isdigit():
                        code = line.code[:i] + 'K' + line.code[i + 1:]
                        ours, theirs = python(code), solidcraft(code)
                        self.assertIsNone(ours[0], code)
                        if theirs != (None, 'no template'):
                            self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        """fields() gives the values resolve() stored, so an edited part keeps its code."""
        for line in GEN.codes():
            if line.valid:
                design, answer = reply(line.code)
                got = READERS[design].call('fields', answer['configuration'], answer['parameters'])
                again = ''.join([str(got['part_type']), *([str(got['size_no'])] if 'size_no' in got else []), '-',
                                 str(got['joined'])])
                self.assertEqual(self.same(again), (answer['properties']['part_number'], None), line.code)

    def test_tables_follow_the_data(self):
        for design in READERS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / f'parametric/{design}/tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, (design, name))

    def test_recipes_and_readers_are_sound(self):
        for design in READERS:
            folder = GEN.dir / 'parametric' / design
            self.assertEqual(recipe_static.check(folder), [])
            text = (folder / 'generator.rhai').read_text()
            self.assertEqual(rhai_static.check(text), [])
            for name, depth, limit in rhai_static.nesting(text):
                self.assertLessEqual(depth, limit, name)
            names = [c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            self.assertLessEqual(len(names), 64)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(registry.find(line.code).id, ID, line.code)


if __name__ == '__main__':
    unittest.main()
