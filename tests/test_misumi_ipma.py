"""MISUMI locating pins for grippers: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.ipma.gripper-pin'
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


# 2019 US p.1634, typed from the page: number behind the type -> the ranges of the letters in the code, then the fixed values
PRINTED = {'IPMA': {'5': ((6, 15), (5, 10), (1, 10)), '6': ((7, 20), (5, 10), (1, 10)), '8': ((10, 20), (5, 10), (1, 10)), '10': ((12, 25), (5, 10), (1, 10)),
                    '12': ((16, 32), (5, 10), (1, 10))},
           'IPZA': {'3': ((10, 15), (5, 30)), '4': ((10, 32), (6, 30)), '5': ((12, 32), (7, 30))},
           'IPTA': {'3': ((10, 20), (3, 30)), '4': ((10, 32), (3, 30)), '5': ((12, 32), (3, 30))}}
COUNTERBORES = {'3': (3.5, 6.5, 3.5), '4': (4.5, 8, 4.5), '5': (5.5, 9.5, 5.5)}
DRILLS = {'3': 2.5, '4': 3.3, '5': 4.2}
SHAPES = {'IPMA': 'stepped', 'IPZA': 'counterbored', 'IPTA': 'tapped'}
LETTERS = {'IPMA': 'PLB', 'IPZA': 'DL', 'IPTA': 'DL'}


def code_of(typ, size, tenths):
    return f'{typ}{size}' + ''.join(f'-{letter}{v / 10:.1f}' for letter, v in zip(LETTERS[typ[-4:]], tenths))


class Printed(unittest.TestCase):
    def test_sizes(self):
        for typ, sizes in PRINTED.items():
            self.assertEqual({k: tuple((r[c + '_min'], r[c + '_max']) for c in LETTERS[typ]) for k, r in cat.SIZES[SHAPES[typ]].items()}, sizes)
        self.assertEqual({k: (r['d1'], r['d2'], r['H']) for k, r in cat.SIZES['counterbored'].items()}, COUNTERBORES)
        self.assertEqual({k: str(r['D']) for k, r in cat.SIZES['stepped'].items()}, {k: k for k in PRINTED['IPMA']})
        self.assertEqual({k: str(r['M']) for k, r in cat.SIZES['tapped'].items()}, {k: k for k in PRINTED['IPTA']})
        self.assertEqual(cat.DRAWING, {'shank_c': .5, 'head_c': .2, 'left_c': 1, 'right_c': .2, 'tap_factor': 2})
        self.assertEqual({k: t['shape'] for k, t in cat.TYPES.items()}, {s + t: shape for t, shape in SHAPES.items() for s in ('', 'S')})

    def test_recipe_rows(self):
        self.assertEqual(recipe_rows('ipma-stepped'), {k: {'param:shank_d': k} for k in PRINTED['IPMA']})
        self.assertEqual(recipe_rows('ipma-counterbored'), {k: {'param:hole_d': f'{a:g}', 'param:cb_d': f'{b:g}', 'param:cb_l': f'{h:g}'} for k, (a, b, h) in COUNTERBORES.items()})
        self.assertEqual(recipe_rows('ipma-tapped'), {k: {'param:tap_d': f'{d:g}', **{f'suppress:TapThreadM{m}': m != k for m in DRILLS}} for k, d in DRILLS.items()})

    def test_recipe_chamfers(self):
        for design, left in (('ipma-stepped', '0.5'), ('ipma-counterbored', '1'), ('ipma-tapped', '1')):
            values = {c['params']['name']: c['params']['expression'] for c in recipe(design) if c['command'] == 'parameters.add'}
            self.assertEqual((values['cham_l'], values['cham_r']), (left, '0.2'))


class Limits(unittest.TestCase):
    def test_every_type_and_size_at_the_ends_of_its_ranges(self):
        for typ, sizes in PRINTED.items():
            for size, ranges in sizes.items():
                middle = [(low + high) * 5 for low, high in ranges]
                for i, (low, high) in enumerate(ranges):
                    for value, ok in ((low * 10, True), (high * 10, True), (low * 10 - 1, False), (high * 10 + 1, False)):
                        code = code_of('S' + typ, size, [value if j == i else v for j, v in enumerate(middle)])
                        self.assertEqual(python(code)[1] is None, ok, code)
                        self.assertEqual(solidcraft(code), python(code))
            for size in map(str, range(1, 14)):
                code = code_of(typ, size, [180, 80, 20])
                self.assertEqual(python(code)[1] is None, size in sizes and all(low * 10 <= v <= high * 10 for v, (low, high) in zip((180, 80, 20), sizes[size])), code)
                self.assertEqual(solidcraft(code), python(code))

    def test_a_short_pin_is_tapped_through(self):
        for m in (3, 4, 5):
            for tenths, depth, bore in ((30, 3, 4), (20 * m, 2 * m, 2 * m + 1), (20 * m + 1, 2 * m, 2 * m), (300, 2 * m, 2 * m)):
                code = code_of('IPTA', m, (150, tenths))
                self.assertEqual(GEN.parse(code).thread_l, depth, code)
                self.assertAlmostEqual(reply(code)[1]['parameters']['tap_l'], bore, 9, code)

    def test_one_spelling_per_part(self):
        for code in ('IPMA8-P13-L9-B1.5', 'ipma8-p13.0-l9.0-b1.5', 'IPMA-8-P13.0-L9.0-B1.5', 'IPMA 8-P13.0-L9.0-B1.5'):
            self.assertEqual(python(code), ('IPMA8-P13.0-L9.0-B1.5', None))
            self.assertEqual(solidcraft(code), ('IPMA8-P13.0-L9.0-B1.5', None))

    def test_a_missing_hyphen_is_answered_with_the_code(self):
        self.assertEqual(python('IPMA8P13.0-L9.0-B1.5')[1], 'IPMA8P13.0-L9.0-B1.5: did you mean IPMA8-P13.0-L9.0-B1.5?')
        self.assertEqual(python('IPTA4-D17.0L7.0')[1], 'IPTA4-D17.0L7.0: did you mean IPTA4-D17.0-L7.0?')


class Shape(unittest.TestCase):
    def changed(self, code, **by):
        """The failing rows when the recipe is built with other numbers (pins without a tap)."""
        design, numbers, _ = state(code)
        numbers.update(by)
        points, _ = outline(design, numbers)
        volume = abs(sum(math.pi * (b[0] - a[0]) * (a[1] ** 2 + a[1] * b[1] + b[1] ** 2) / 3 for a, b in zip(points, points[1:] + points[:1])))
        high, outer = max(p[0] for p in points), max(p[1] for p in points)
        body = {'closed': True, 'volume_mm3': volume, 'bbox': {'min': [0, -outer, -outer], 'max': [high, outer, outer]}}
        return failed(code, ({'bodies': [body]}, [circle(x, r) for x, r in points if r], [], []))

    def test_a_wrong_dimension_fails(self):
        for code, changes in (
                ('IPMA8-P13.0-L9.0-B1.5', (('shank_d', 8.1, 'D shank diameter'), ('outer_d', 13.1, 'P head diameter'), ('length', 9.1, 'L shank end to the underside of the head'),
                                           ('head_b', 1.6, 'B underside of the head to its outer face'), ('cham_l', .4, 'C0.5 on the left end'), ('cham_r', .3, 'C0.2 on the right end'))),
                ('IPZA4-D17.0-L7.0', (('outer_d', 17.1, 'D outside diameter'), ('length', 7.1, 'L end face to end face'), ('hole_d', 4.6, 'd1 through hole, at the left end face'),
                                      ('cb_d', 8.1, 'd2 counterbore, at the right end face'), ('cb_l', 4.6, 'H counterbore depth from the right end face'),
                                      ('cham_l', .9, 'C1 on the left end')))):
            self.assertEqual(self.changed(code), set(), code)
            for name, value, row in changes:
                self.assertIn(row, self.changed(code, **{name: value}), (code, name))

    def test_swapped_letters_fail(self):
        code = 'IPMA8-P13.0-L9.0-B1.5'
        self.assertLessEqual({'D shank diameter', 'P head diameter'}, self.changed(code, shank_d=13, outer_d=8))
        self.assertLessEqual({'L shank end to the underside of the head', 'B underside of the head to its outer face'}, self.changed(code, length=1.5, head_b=9))
        self.assertLessEqual({'d1 through hole, at the left end face', 'd2 counterbore, at the right end face'}, self.changed('IPZA4-D17.0-L7.0', hole_d=8, cb_d=4.5))

    def test_a_counterbore_or_tap_from_the_other_end_fails(self):
        self.assertIn('H counterbore depth from the right end face', failed('IPZA4-D17.0-L15.0', mirrored(built('IPZA4-D17.0-L15.0'))))
        self.assertIn('M thread in the left end face: from x', failed('IPTA4-D32.0-L30.0', mirrored(built('IPTA4-D32.0-L30.0'))))

    def test_a_missing_or_wrong_thread_fails(self):
        code = 'IPTA4-D17.0-L7.0'
        measurement, edges, faces, threads = built(code)
        self.assertEqual(failed(code, (measurement, edges, faces, threads)), set())
        self.assertIn('threads', failed(code, (measurement, edges, faces, [])))
        self.assertIn('M thread in the left end face: size', failed(code, (measurement, edges, faces, [{**threads[0], 'designation': 'M5'}])))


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
        rng = random.Random(16342)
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
