"""MISUMI flanged centering pins: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.cmpa.centering-pin'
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


# 2019 US p.1634, typed from the page: C -> (P range, D range, B range); L is 5 to 20 for all; NTP thread -> D range
PRINTED = {'C0.2': (.2, (3, 10), (2, 9), (1, 20)), 'C0.5': (.5, (10.1, 25), (9, 24), (1.5, 20)), 'C1': (1, (25.1, 40), (15, 39), (2, 20))}
TAPS = {'M3': (6, 10), 'M4': (10.1, 15), 'M5': (15.1, 20), 'M6': (20.1, 28), 'M8': (28.1, 39)}
DRILLS = {'M3': 2.5, 'M4': 3.3, 'M5': 4.2, 'M6': 5, 'M8': 6.8}


def code_of(d, p, l, b, typ='CMPA', tail=''):
    """A code from tenths of a millimeter."""
    return f'{typ}-D{d / 10:.1f}-P{p / 10:.1f}-L{l / 10:.1f}-B{b / 10:.1f}{tail}'


def offered(d, p, l, b, tapped=False):
    """The printed limits once more, in tenths."""
    for _, (p0, p1), (d0, d1), (b0, b1) in PRINTED.values():
        if round(p0 * 10) <= p <= round(p1 * 10):
            return (round(d0 * 10) <= d <= round(d1 * 10) and d <= p - 10 and 50 <= l <= 200 and l <= 5 * d
                    and round(b0 * 10) <= b <= round(b1 * 10) and b <= 5 * p and (not tapped or d >= 60))
    return False


class Printed(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual({k: (r['C'], (r['P_min'], r['P_max']), (r['D_min'], r['D_max']), (r['B_min'], r['B_max'])) for k, r in cat.CLASSES.items()}, PRINTED)
        self.assertEqual({(r['L_min'], r['L_max']) for r in cat.CLASSES.values()}, {(5, 20)})
        self.assertEqual({k: (r['D_min'], r['D_max']) for k, r in cat.TAPS.items()}, TAPS)
        self.assertEqual(cat.DRAWING, {'D_below_P': 1, 'L_factor': 5, 'B_factor': 5, 'tap_factor': 3})
        self.assertEqual(sorted(cat.TYPES), ['BCMPA', 'CMPA', 'SCMPA'])

    def test_recipe_rows(self):
        """One row per C, and per C and thread that a D of that class can have."""
        want = {}
        for size, (c, _, (low, high), _) in PRINTED.items():
            for tap, (first, last) in [(None, (0, 99)), *TAPS.items()]:
                if first <= high and last >= low:
                    want[size + (f'-{tap}' if tap else '')] = {
                        'param:cham': f'{c:g}', 'param:tap_d': f'{DRILLS[tap or "M3"]:g}', 'suppress:TapBore': tap is None,
                        **{f'suppress:TapThread{t}': t != tap for t in TAPS}}
        self.assertEqual(recipe_rows('cmpa-centering-pin'), want)


class Limits(unittest.TestCase):
    def test_every_limit_alone_and_together(self):
        rng = random.Random(1634)
        edges = {'d': (19, 20, 59, 60, 89, 90, 91, 149, 150, 240, 241, 390, 391), 'p': (29, 30, 40, 100, 101, 110, 250, 251, 260, 400, 401),
                 'l': (49, 50, 100, 101, 200, 201), 'b': (9, 10, 14, 15, 19, 20, 150, 151, 200, 201)}
        for _ in range(1500):
            d, p, l, b = (rng.choice(edges[k]) for k in 'dplb')
            tapped = rng.random() < .3
            code = code_of(d, p, l, b, tail='-NTP' if tapped else '')
            self.assertEqual(python(code)[1] is None, offered(d, p, l, b, tapped), code)
            self.assertEqual(solidcraft(code), python(code))

    def test_the_thread_follows_from_d(self):
        for tap, (low, high) in TAPS.items():
            for d in (low, high):
                part = GEN.parse(code_of(round(d * 10), round(d * 10) + 10, 200, 200, tail='-NTP'))
                self.assertEqual((part.thread, part.tap_depth), (tap, 3 * int(tap[1:])))

    def test_a_short_pin_is_tapped_through(self):
        for l, b, depth, bore in ((50, 20, 7, 8), (60, 30, 9, 10), (60, 31, 9, 9)):
            code = code_of(60, 70, l, b, tail='-NTP')
            self.assertEqual(GEN.parse(code).tap_depth, depth)
            self.assertAlmostEqual(reply(code)[1]['parameters']['tap_l'], bore)

    def test_one_spelling_per_part(self):
        for code in ('CMPA-D5-P7-L9-B1.5', 'cmpa-d5.0-p7.0-l9.0-b1.5', 'CMPAD5.0-P7.0-L9.0-B1.5', 'CMPA D5.0-P7.0-L9.0-B1.5'):
            self.assertEqual(python(code), ('CMPA-D5.0-P7.0-L9.0-B1.5', None))
            self.assertEqual(solidcraft(code), ('CMPA-D5.0-P7.0-L9.0-B1.5', None))

    def test_a_missing_hyphen_is_answered_with_the_code(self):
        self.assertEqual(python('CMPA-D5.0P7.0-L9.0-B1.5')[1], 'CMPA-D5.0P7.0-L9.0-B1.5: did you mean CMPA-D5.0-P7.0-L9.0-B1.5?')


class Shape(unittest.TestCase):
    def changed(self, code, **by):
        """The failing rows when the recipe is built with other numbers (pins without a tap)."""
        design, numbers, _ = state(code)
        numbers.update(by)
        points, _ = outline(design, numbers)
        volume = abs(sum(math.pi * (b[0] - a[0]) * (a[1] ** 2 + a[1] * b[1] + b[1] ** 2) / 3 for a, b in zip(points, points[1:] + points[:1])))
        low, outer = min(p[0] for p in points), max(p[1] for p in points)
        body = {'closed': True, 'volume_mm3': volume, 'bbox': {'min': [low, -outer, -outer], 'max': [0, outer, outer]}}
        return failed(code, ({'bodies': [body]}, [circle(x, r) for x, r in points if r], [], []))

    def test_a_wrong_dimension_fails(self):
        code = 'CMPA-D5.0-P7.0-L9.0-B1.5'
        self.assertEqual(self.changed(code), set())
        for name, value, row in (('shank_d', 5.1, 'D shank diameter'), ('head_d', 7.1, 'P head diameter'), ('shank_l', 9.1, 'L shank end to the underside of the head'),
                                 ('head_b', 1.6, 'B underside of the head to its outer face'), ('cham', .3, 'C on the shank end')):
            self.assertIn(row, self.changed(code, **{name: value}), name)

    def test_swapped_letters_fail(self):
        for code in ('CMPA-D5.0-P7.0-L9.0-B1.5', 'SCMPA-D15.0-P25.1-L5.0-B2.0'):
            _, n, _ = state(code)
            self.assertLessEqual({'D shank diameter', 'P head diameter'}, self.changed(code, shank_d=n['head_d'], head_d=n['shank_d']))
            self.assertLessEqual({'L shank end to the underside of the head', 'B underside of the head to its outer face'},
                                 self.changed(code, shank_l=n['head_b'], head_b=n['shank_l']))

    def test_a_missing_short_or_wrong_thread_fails(self):
        code = 'CMPA-D12.0-P20.0-L15.0-B6.0-NTP'
        measurement, edges, faces, threads = built(code)
        self.assertEqual(failed(code, (measurement, edges, faces, threads)), set())
        self.assertIn('threads', failed(code, (measurement, edges, faces, [])))
        self.assertIn('NTP thread, open to the outer face of the head: size', failed(code, (measurement, edges, faces, [{**threads[0], 'designation': 'M5'}])))
        self.assertIn('NTP thread, open to the outer face of the head: from x', failed(code, (measurement, edges, faces, [{**threads[0], 'start': -10}])))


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
        rng = random.Random(16341)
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
