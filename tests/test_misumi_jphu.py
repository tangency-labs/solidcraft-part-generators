"""MISUMI counterbored height adjusting pins: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.jphu.height-pin'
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


# 2019 US p.1639, typed from the page: No. -> (L range, D, D range, d1, d2, H, screw)
PRINTED = {'3': ((6, 15), 12, (10, 15), 3.5, 6.5, 4, 'M3'), '4': ((7, 20), 13, (12, 20), 4.5, 8, 5, 'M4'), '5': ((8, 20), 15, (15, 20), 5.5, 9.5, 6, 'M5'),
           '6': ((9, 25), 20, (15, 25), 6.5, 11, 7, 'M6'), '8': ((11, 30), 30, (18, 30), 9, 14, 9, 'M8')}
TYPES = [a + b for a in ('', 'B', 'H', 'S', 'C') for b in ('JPHU', 'JPHUZ')]


class Printed(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual({k: ((r['l_min'], r['l_max']), r['D'], (r['D_min'], r['D_max']), r['d1'], r['d2'], r['H'], r['screw'])
                          for k, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual(cat.DRAWING, {'chamfer': .5, 'L_upper': .01, 'L_lower': 0, 'D_tol': .1})

    def test_types(self):
        self.assertEqual(sorted(cat.TYPES), sorted(TYPES))
        for name, kind in cat.TYPES.items():
            self.assertEqual(kind['form'], 'configurable' if name.endswith('Z') else 'fixed')
            self.assertEqual(kind['surface'], {'B': 'black oxide', 'H': 'hard chrome plating'}.get(name[0], 'none printed'))

    def test_recipe_rows(self):
        self.assertEqual(recipe_rows('jphu-height-pin'), {k: {'param:hole_d': f'{r[3]:g}', 'param:cb_d': f'{r[4]:g}', 'param:cb_l': f'{r[5]:g}'}
                                                         for k, r in PRINTED.items()})


class Limits(unittest.TestCase):
    def test_every_type_and_size_at_the_ends_of_its_ranges(self):
        for typ in TYPES:
            for size, ((low, high), outer, (small, large), *_) in PRINTED.items():
                tail = f'-{small}' if typ.endswith('Z') else ''
                for length, ok in ((f'{low}.00', True), (f'{high}.00', True), (f'{low - 1}.99', False), (f'{high}.01', False)):
                    code = f'{typ}{size}-{length}{tail}'
                    self.assertEqual(python(code)[1] is None, ok, code)
                    self.assertEqual(solidcraft(code), python(code))
                if typ.endswith('Z'):
                    for d, ok in ((small, True), (large, True), (small - 1, False), (large + 1, False)):
                        code = f'{typ}{size}-{low}.00-{d}'
                        self.assertEqual(python(code)[1] is None, ok, code)
                        self.assertEqual(solidcraft(code), python(code))
                else:
                    self.assertEqual(GEN.parse(f'{typ}{size}-{low}').outer, outer)

    def test_one_spelling_per_part(self):
        for code in ('JPHU3-10', 'JPHU3-10.0', 'jphu3-10.00', 'JPHU-3-10.00', 'JPHU 3-10.00'):
            self.assertEqual(python(code), ('JPHU3-10.00', None))
            self.assertEqual(solidcraft(code), ('JPHU3-10.00', None))

    def test_a_missing_hyphen_is_answered_with_the_code(self):
        self.assertEqual(python('JPHUZ5-10.0020')[1], 'JPHUZ5-10.0020: did you mean JPHUZ5-10.00-20?')
        self.assertEqual(python('JPHUZ310-12')[1], 'JPHUZ310-12: did you mean JPHUZ3-10-12?')

    def test_tapped_pins_are_left_to_their_own_generator(self):
        self.assertEqual(rhai_reader.read(GEN.dir, 'JPHUF6-20.00'), (None, 'no template'))
        self.assertIsNone(python('BJPHUW10-17.00-W8')[0])


class Shape(unittest.TestCase):
    def changed(self, code, **by):
        """The failing rows when the recipe is built with other numbers."""
        design, numbers, _ = state(code)
        numbers.update(by)
        points, _ = outline(design, numbers)
        volume = abs(sum(math.pi * (b[0] - a[0]) * (a[1] ** 2 + a[1] * b[1] + b[1] ** 2) / 3 for a, b in zip(points, points[1:] + points[:1])))
        high, outer = max(p[0] for p in points), max(p[1] for p in points)
        body = {'closed': True, 'volume_mm3': volume, 'bbox': {'min': [0, -outer, -outer], 'max': [high, outer, outer]}}
        return failed(code, ({'bodies': [body]}, [circle(x, r) for x, r in points], [], []))

    def test_a_wrong_dimension_fails(self):
        self.assertEqual(self.changed('JPHU5-15.00'), set())
        for name, value, row in (('length', 15.02, 'L end face to end face'), ('outer_d', 15.2, 'D outside diameter'),
                                 ('hole_d', 5.6, 'd1 through hole, at the right end face'), ('cb_d', 9.4, 'd2 counterbore'),
                                 ('cb_l', 6.1, 'H counterbore depth from the left end face')):
            self.assertIn(row, self.changed('JPHU5-15.00', **{name: value}), name)
        self.assertIn('C0.5 or less on the left outer edge', self.changed('JPHU5-15.00', cham=.6))

    def test_swapped_letters_fail(self):
        for code in ('JPHU3-6.00', 'CJPHUZ8-30.00-30'):
            _, n, _ = state(code)
            bad = self.changed(code, hole_d=n['cb_d'], cb_d=n['hole_d'])
            self.assertLessEqual({'d1 through hole, at the right end face', 'd2 counterbore'}, bad)
            self.assertIn('H counterbore depth from the left end face', self.changed(code, cb_l=n['length'] - n['cb_l'] + .5))

    def test_a_counterbore_from_the_other_end_fails(self):
        for code in ('JPHU3-6.00', 'JPHUZ5-10.00-20'):
            self.assertIn('H counterbore depth from the left end face', failed(code, mirrored(built(code))))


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
        rng = random.Random(1639)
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
