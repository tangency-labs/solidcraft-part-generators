"""MISUMI mini rods: the printed values, the two code readers and the check on what the recipe draws."""
import csv
import json
import math
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.mrs.mini-rod'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / 'parametric' / d / f'{d}.recipe.json').read_text())['commands'] for d in ('mrs-mini-rod',)}
ROWS = {d: {c['params']['name']: c['params']['values'] for c in recipe if c['command'] == 'config.row'} for d, recipe in RECIPES.items()}
CODES = [c.code for c in GEN.codes() if c.valid]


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


def state(code):
    """(design, the numbers SolidCraft has after the reader, the suppressed features): the defaults, then the row, then the reader's values."""
    design = rhai_reader.read(GEN.dir, code)[0]
    reply = READERS[design].parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPES[design] if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    chosen = ROWS[design][reply['configuration']]
    values.update({k[6:]: v for k, v in chosen.items() if k.startswith('param:')})
    values.update({k: v for k, v in reply['parameters'].items() if k in values})
    return design, {k: float(v) for k, v in values.items()}, {k[9:] for k, v in chosen.items() if k.startswith('suppress:') and v}


def at(value, numbers):
    return float(value) if not isinstance(value, str) else float(eval(value.replace('tan(15 deg)', repr(math.tan(math.radians(15)))), {'__builtins__': {}}, numbers))


def profile(design, sketch, numbers):
    """The points of one sketch of the recipe, as (x, radius)."""
    found, inside = [], False
    for c in RECIPES[design]:
        if c['command'] == 'sketch.create':
            inside = c['params']['name'] == sketch
        if c['command'] == 'sketch.line' and inside:
            found = [(at(a, numbers), at(b, numbers)) for a, b in c['params']['points']]
    return found


def circle(x, r):
    return {'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]}


def turned(points):
    """(volume, circular edges) of a closed outline turned about the X axis."""
    pairs = list(zip(points, points[1:] + points[:1]))
    volume = abs(sum(math.pi * (b[0] - a[0]) * (a[1] ** 2 + a[1] * b[1] + b[1] ** 2) / 3 for a, b in pairs))
    return volume, [circle(x, r) for x, r in points if r > 0]


def box(points, half=None):
    xs, r = [x for x, _ in points], max(r for _, r in points)
    return {'min': [min(xs), -(half or r), -r], 'max': [max(xs), half or r, r]}


def built(code, **change):
    """What SolidCraft measures on the recipe for `code`, worked out from the recipe's own expressions."""
    design, numbers, off = state(code)
    numbers.update(change)
    points = profile(design, 'RodProfile', numbers)
    if 'PointTaper' not in off:
        (ax, ar), (bx, br), _ = profile(design, 'TaperSection', numbers)
        slope, outer = (br - ar) / (bx - ax), points[1][1]
        points[1:2] = [(0, ar - ax * slope), (ax + (outer - ar) / slope, outer)]
    volume, edges = turned(points)
    return {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box(points)}]}, edges


def mirrored(shape):
    """The same rod with its two ends exchanged."""
    measurement, edges = shape
    total = measurement['bodies'][0]['bbox']['max'][0]
    return measurement, [{k: [total - p[0], p[1], p[2]] for k, p in edge.items()} for edge in edges]


def failed(code, shape=None):
    """The names of the rows that fail when `code` is asked for and `shape` was made."""
    return {r[1] for r in checker.evaluate(GEN.parse(code), *(shape or built(code))).rows if not r[0]}


# 2019 US p.2493, typed from the page a second time: up to this D: the longest L.
LONGEST = ((1.1, 50), (1.3, 60), (1.4, 70), (1.5, 75), (1.7, 80), (1.9, 90), (2.9, 100), (5.0, 150))


def longest(d):
    return next(most for upto, most in LONGEST if d <= upto)


class Printed(unittest.TestCase):
    def test_every_size(self):
        self.assertEqual(list(cat.SIZES), [f'{n / 10:.1f}' for n in range(5, 51)])
        for d, row in cat.SIZES.items():
            self.assertEqual((float(row['l_min']), float(row['l_max'])), (5, longest(float(d))), d)

    def test_the_longest_taper_keeps_the_printed_tip(self):
        """D - 2(AC tan 15) is at least 0.2, and 0.1 mm more AC would break that."""
        for d, row in cat.SIZES.items():
            tip = lambda ac: float(d) - 2 * ac * math.tan(math.radians(15))
            self.assertGreaterEqual(tip(float(row['ac_max'])), .2, d)
            self.assertLess(tip(float(row['ac_max']) + .1), .2, d)


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), set(), code)

    def test_every_wrong_value_fails(self):
        for name in ('rod_d', 'length', 'point_l'):
            for by in (-.1, .1):
                self.assertNotEqual(failed('MRS5.0-50.0-AC4.0', built('MRS5.0-50.0-AC4.0', **{name: state('MRS5.0-50.0-AC4.0')[1][name] + by})), set(), (name, by))

    def test_swapped_letters_fail(self):
        self.assertNotEqual(failed('MRS5.0-10.0', built('MRS5.0-10.0', rod_d=10, length=5)), set())
        self.assertNotEqual(failed('MRS5.0-9.0-AC4.0', built('MRS5.0-9.0-AC4.0', length=4, point_l=9)), set())

    def test_the_taper_on_the_other_end_fails(self):
        self.assertNotEqual(failed('MRS5.0-50.0-AC4.0', mirrored(built('MRS5.0-50.0-AC4.0'))), set())

    def test_a_missing_or_extra_taper_fails(self):
        self.assertIn('circular edges of the outline', failed('MRS5.0-50.0-AC4.0', built('MRS5.0-50.0')))
        self.assertIn('circular edges of the outline', failed('MRS5.0-50.0', built('MRS5.0-50.0-AC4.0')))

    def test_the_taper_section_stays_off_the_axis(self):
        for d, row in cat.SIZES.items():
            numbers = state(f"MRS{d}-20-AC{row['ac_max']}")[1]
            self.assertGreater(min(r for _, r in profile('mrs-mini-rod', 'TaperSection', numbers)), 0, d)


class Readers(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_diameter_at_the_ends_of_its_range(self):
        for typ in cat.TYPES:
            for n in range(3, 53):
                d, offered = f'{n / 10:.1f}', 5 <= n <= 50
                most = longest(n / 10) if offered else 50
                for length, ok in (('4.9', False), ('5.0', True), (f'{most}.0', True), (f'{most}.1', False)):
                    self.assertEqual(self.same(f'{typ}{d}-{length}')[1] is None, ok and offered, (typ, d, length))

    def test_every_taper(self):
        for d in cat.SIZES:
            for n in range(3, 102, 1):
                ok = n >= 5 and float(d) - 2 * n / 10 * math.tan(math.radians(15)) >= .2
                self.assertEqual(self.same(f'MRS{d}-20.0-AC{n / 10:.1f}')[1] is None, ok, (d, n))

    def test_a_taper_as_long_as_the_rod_is_refused(self):
        for length, ok in (('5.9', False), ('6.0', False), ('6.1', True)):
            self.assertEqual(self.same(f'MRS5.0-{length}-AC6.0')[1] is None, ok, length)

    def test_whole_numbers_are_written_out(self):
        self.assertEqual(self.same('MRS1-60')[0], None)
        self.assertEqual(self.same('MRS2-60-AC1'), ('MRS2.0-60.0-AC1.0', None))

    def test_the_sample_codes_build_every_row(self):
        self.assertLess(len(CODES), 250)
        built_rows = {(state(c)[0], READERS[state(c)[0]].parse(c)[0]['configuration']) for c in CODES}
        self.assertEqual(built_rows, {(d, name) for d, rows in ROWS.items() for name in rows})
        self.assertEqual({GEN.parse(c).type for c in CODES}, set(cat.TYPES))

    def test_refusals_of_codes_txt(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 8)
        for line in lines:
            code, reason = line[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, reason))

    def test_small_letters_and_a_loose_separator_after_the_type(self):
        code = 'MRS1.2-60.0'
        for loose in (code.lower(), code.replace('MRS', 'MRS-'), code.replace('MRS', 'MRS ')):
            self.assertEqual(self.same(loose), (code, None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2493)
        letters = sorted(set(''.join(CODES))) + [' ', '.', '/']
        for _ in range(800):
            code = rng.choice(CODES)
            for _ in range(rng.randint(1, 2)):
                i = rng.randrange(len(code) + 1)
                code = rng.choice([code[:i] + code[i + 1:], code[:i] + rng.choice(letters) + code[i:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in CODES:
            reader = READERS[state(code)[0]]
            reply = reader.parse(code)[0]
            again = reader.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['part_type'] + ('-' + again['code'] if 'code' in again else again['joined']), code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in CODES:
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in RECIPES:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), [[str(v) for v in row] for row in rows], name)

    def test_recipe_and_reader_are_sound(self):
        for design, recipe in RECIPES.items():
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [])
            names = [c['params']['name'] for c in recipe if c['command'] == 'parameters.add']
            self.assertLess(len(names), 64)
            self.assertNotIn('g', names)
            self.assertNotIn('Body', [c['params'].get('body_name') for c in recipe])


if __name__ == '__main__':
    unittest.main()
