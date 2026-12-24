"""MISUMI straight locating pins: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.lpsta.locating-pin'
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


# 2019 US p.1612 and p.1613, typed from the pages: row -> (D, L range, C, thread, its depth); MH: D -> (thread, depth, shortest L + E)
PRINTED = {'D1': (1, (3, 10), .1, None, None), 'D2': (2, (3, 20), .5, None, None), 'D3': (3, (3, 20), .5, None, None), 'D4': (4, (3, 25), 1, None, None),
           'D5': (5, (4, 30), 1, None, None), 'D6': (6, (5, 40), 1, None, None), 'D8': (8, (5, 40), 1.5, None, None), 'D10': (10, (5, 40), 2, None, None),
           'T5': (5, (10, 30), .5, 'M2', 3), 'T6': (6, (10, 40), .5, 'M3', 5), 'T8': (8, (15, 40), .5, 'M5', 8), 'T10': (10, (15, 40), .5, 'M5', 8)}
MH = {6: ('M3', 4, 12), 8: ('M4', 6, 14), 10: ('M4', 6, 14)}
DRILLS = {'M2': 1.6, 'M3': 2.5, 'M4': 3.3, 'M5': 4.2}
TYPES = [a + b for a in ('', 'G', 'B', 'S', 'H', 'C') for b in ('LPSTA', 'LPSTTA', 'LPSQA', 'LPSQTA')]


def tip(d, e, a):
    return d - 2 * e * math.tan(math.radians(a))


class Printed(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual({k: (r['D'], (r['L_min'], r['L_max']), r['C'], r['M'] or None, r['l'] or None) for k, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual({int(k): (r['M'], r['l2'], r['l2'] + 8) for k, r in cat.TIP_TAPS.items()}, MH)
        self.assertEqual(cat.DRAWING, {'E_min': .5, 'E_max': 10, 'tip_min': .73, 'tap_wall': 2, 'tap_rest': 8})
        self.assertEqual(sorted(cat.TYPES), sorted(TYPES))
        for angle, row in cat.ANGLES.items():
            self.assertAlmostEqual(row['tan'], math.tan(math.radians(int(angle))), 11)

    def test_limits_of_d(self):
        for d in PRINTED.values():
            r = cat.LIMITS[str(d[0])]
            want = ((.008, .002, .012, .006, -.002, -.008, 0, -.010) if d[0] <= 3 else (.012, .004, .020, .012, -.004, -.012, 0, -.012) if d[0] <= 6
                    else (.015, .006, .024, .015, -.005, -.014, 0, -.015))
            self.assertEqual(tuple(r[f'{g}_{side}'] for g in 'mpgh' for side in ('upper', 'lower')), want)

    def test_recipe_rows(self):
        def want(key, tipped, taper):
            d, _, c, m, l = PRINTED[key]
            values = {'param:pin_d': str(d), 'param:cham': f'{c:g}', 'param:tap_d': f'{DRILLS[m or "M3"]:g}', 'param:tap_l': str(l or 5), 'suppress:TapBore': m is None,
                      **{f'suppress:TapThread{t}': t != m for t in ('M2', 'M3', 'M5')}}
            if taper:
                size, depth, _ = MH[d] if tipped else (None, 4, 0)
                values |= {'param:mh_d': f'{DRILLS[size or "M3"]:g}', 'param:mh_l': str(depth), 'suppress:TipBore': not tipped,
                           **{f'suppress:TipThread{t}': t != size for t in ('M3', 'M4')}}
            return values
        self.assertEqual(recipe_rows('lpsta-sphere'), {k: want(k, False, False) for k in PRINTED})
        self.assertEqual(recipe_rows('lpsta-taper'), {**{k: want(k, False, True) for k in PRINTED},
                                                      **{f'{k}-MH': want(k, True, True) for k in PRINTED if PRINTED[k][0] in MH}})


class Limits(unittest.TestCase):
    def test_every_type_and_size_at_the_ends_of_its_ranges(self):
        for typ in TYPES:
            for d in (1, 2, 3, 4, 5, 6, 7, 8, 10, 12):
                row = PRINTED.get(('T' if typ.endswith(('LPSTTA', 'LPSQTA')) else 'D') + str(d))
                tail = '-E0.5-A15' if 'LPST' in typ else ''
                low, high = row[1] if row else (10, 10)
                for length, ok in ((f'{low}.0', True), (f'{high}.0', True), (f'{low - 1}.9', False), (f'{high}.1', False)):
                    code = f'{typ}M{d}-L{length}{tail}'
                    self.assertEqual(python(code)[1] is None, ok and row is not None, code)
                    self.assertEqual(solidcraft(code), python(code))

    def test_the_longest_tip_for_every_d_and_angle(self):
        for d in (1, 2, 3, 4, 5, 6, 8, 10):
            for a in (15, 30, 45, 60):
                for tenths in range(4, 103):
                    code = f'LPSTAG{d}-L10.0-E{tenths / 10:.1f}-A{a}'
                    ok = 5 <= tenths <= 100 and tip(d, tenths / 10, a) >= .73 - 1e-9
                    self.assertEqual(python(code)[1] is None, ok, code)
                    if tenths % 7 == 0 or ok:
                        self.assertEqual(solidcraft(code), python(code))

    def test_the_tap_in_the_tip(self):
        for key, (d, (low, high), *_) in PRINTED.items():
            stem = 'LPSTTA' if key[0] == 'T' else 'LPSTA'
            for a in (15, 30, 45, 60):
                for tenths in (5, 6, 8, 9, 10, 11, 12, 17, 18, 19, 20, 21, 37, 38):
                    for length in sorted({low * 10, high * 10, 115, 120, 125, 135}):
                        if not low * 10 <= length <= high * 10:
                            continue
                        code = f'{stem}H{d}-L{length / 10:.1f}-E{tenths / 10:.1f}-A{a}-MH'
                        thread, depth, shortest = MH.get(d, ('M9', 0, 0))
                        ok = d in MH and tip(d, tenths / 10, a) >= int(thread[1:]) + 2 - 1e-9 and length + tenths >= shortest * 10
                        self.assertEqual(python(code)[1] is None, ok, code)
                        self.assertEqual(solidcraft(code), python(code))

    def test_alterations_that_are_not_modeled(self):
        for tail in ('GDC', 'AC', 'DKM18', 'DKP10', 'DKG5', 'DKH12'):
            for code in ('LPSTAM6-L20.0-E1.0-A30', 'LPSQAM6-L20.0'):
                self.assertIn(f'the alteration {tail} is printed but not modeled', python(f'{code}-{tail}')[1])
                self.assertEqual(solidcraft(f'{code}-{tail}'), python(f'{code}-{tail}'))
        self.assertIn('printed but not modeled', python('LPSTAM6-L20.0-E0.5-A30-MH-AC')[1])

    def test_the_grade_of_d_is_told(self):
        self.assertEqual(reply('LPSTAM6-L14.0-E2.5-A30')[1]['properties']['d_tolerance'], 'm6, +0.004 to +0.012 mm')
        self.assertEqual(reply('BLPSQTAG8-L29.3')[1]['properties']['d_tolerance'], 'g6, -0.014 to -0.005 mm')

    def test_one_spelling_per_part(self):
        for code in ('LPSTAM6-L14-E2.5-A30', 'lpstam6-l14.0-e2.5-a30', 'LPSTA-M6-L14.0-E2.5-A30', 'LPSTA M6-L14.0-E2.5-A30'):
            self.assertEqual(python(code), ('LPSTAM6-L14.0-E2.5-A30', None))
            self.assertEqual(solidcraft(code), ('LPSTAM6-L14.0-E2.5-A30', None))

    def test_a_missing_hyphen_is_answered_with_the_code(self):
        self.assertEqual(python('LPSTAM6-L14.0-E2.5A30')[1], 'LPSTAM6-L14.0-E2.5A30: did you mean LPSTAM6-L14.0-E2.5-A30?')
        self.assertEqual(python('LPSQAM6L14.0')[1], 'LPSQAM6L14.0: did you mean LPSQAM6-L14.0?')


class Shape(unittest.TestCase):
    def changed(self, code, **by):
        """The failing rows when the recipe is built with other numbers (pins without a tap)."""
        design, numbers, _ = state(code)
        numbers.update(by)
        points, arc = outline(design, numbers)
        loop = points + points[:1]
        volume = abs(sum(math.pi * (b[0] - a[0]) * (a[1] ** 2 + a[1] * b[1] + b[1] ** 2) / 3 for a, b in zip(loop, loop[1:])))
        if arc:
            volume += math.pi * arc[2] ** 3 / 3                        # a half sphere in place of its cone
        high, outer = max(p[0] for p in points), max(p[1] for p in points)
        body = {'closed': True, 'volume_mm3': volume, 'bbox': {'min': [0, -outer, -outer], 'max': [high, outer, outer]}}
        return failed(code, ({'bodies': [body]}, [circle(x, r) for x, r in points if r], [], []))

    def test_a_wrong_dimension_fails(self):
        code = 'LPSTAM6-L14.0-E2.5-A30'
        self.assertEqual(self.changed(code), set())
        for name, value, row in (('pin_d', 6.1, 'D diameter'), ('length', 14.1, 'L back end to the start of the tip'), ('cham', .9, 'C chamfer on the back end'),
                                 ('tip_e', 2.6, 'E start of the tip to its end face'), ('tip_d', 3.3, 'A angle of the tip to the axis')):
            self.assertIn(row, self.changed(code, **{name: value}), name)
        self.assertEqual(self.changed('LPSQAM6-L14.0'), set())
        self.assertIn('L back end to the start of the tip', self.changed('LPSQAM6-L14.0', length=14.1))
        self.assertIn('SR D/2, end of L to the end of the pin', self.changed('LPSQAM6-L14.0', pin_d=6.2))

    def test_an_l_that_includes_the_tip_fails(self):
        for code, tip_l in (('LPSTAM6-L14.0-E2.5-A30', 2.5), ('LPSQAM6-L14.0', 3)):
            self.assertIn('L back end to the start of the tip', self.changed(code, length=14 - tip_l))

    def test_swapped_letters_fail(self):
        bad = self.changed('LPSTAM6-L14.0-E2.5-A30', length=2.5, tip_e=14)
        self.assertLessEqual({'L back end to the start of the tip', 'E start of the tip to its end face'}, bad)

    def test_an_angle_taken_as_included_fails(self):
        for a in (15, 30, 45, 60):
            code = f'LPSTAM10-L14.0-E0.5-A{a}'
            self.assertIn('A angle of the tip to the axis', self.changed(code, tip_d=10 - math.tan(math.radians(a / 2))))

    def test_threads_at_the_wrong_end_or_of_the_wrong_size_fail(self):
        code = 'SLPSTTAH6-L11.5-E0.5-A45-MH'
        measurement, edges, faces, threads = built(code)
        self.assertEqual(failed(code, (measurement, edges, faces, threads)), set())
        self.assertIn('threads', failed(code, (measurement, edges, faces, threads[:1])))
        turned = [{**t, 'start': 12 - t['end'], 'end': 12 - t['start']} for t in threads]
        self.assertIn('M thread in the back end: to x', failed(code, (measurement, edges, faces, turned)))
        wrong = [{**t, 'designation': 'M4'} for t in threads]
        self.assertLessEqual({'M thread in the back end: size', 'MH thread in the tip: size'}, failed(code, (measurement, edges, faces, wrong)))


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
                    pin = GEN.parse(line.code)
                    same_ends = (pin.tip_l, pin.angle) == (pin.chamfer, 45) and not (pin.thread or pin.tip_thread)
                    self.assertEqual(bool(failed(line.code, mirrored(built(line.code)))), not same_ends)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1612)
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
