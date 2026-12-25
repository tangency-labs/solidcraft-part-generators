"""MISUMI SSWA washers: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.sswa.washer'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / 'parametric' / d / f'{d}.recipe.json').read_text())['commands'] for d in ('sswa-washer',)}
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
    return float(value) if not isinstance(value, str) else float(eval(value, {'__builtins__': {}}, numbers))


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
    design, numbers, _ = state(code)
    numbers.update(change)
    points = profile(design, 'WasherSection', numbers)
    volume, edges = turned(points)
    return {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box(points)}]}, edges


def failed(code, shape=None):
    """The names of the rows that fail when `code` is asked for and `shape` was made."""
    return {r[1] for r in checker.evaluate(GEN.parse(code), *(shape or built(code))).rows if not r[0]}


# 2019 US p.2547, typed from the page a second time: D: d, the spring it is for.
PRINTED = {'5': (3, 6), '7': (5, 8), '9': (6, 10), '11.5': (7, 12), '13': (8, 14), '15': (9, 16), '17': (10, 18), '19': (12, 20), '21': (12, 22), '24': (14.5, 25),
           '26': (15, 27), '29': (17, 30), '34': (20, 35), '39': (23, 40)}
THICK = ('1.0', '2.0', '3.0', '4.0', '5.0')


class Printed(unittest.TestCase):
    def test_every_size(self):
        self.assertEqual({D: (float(r['d']), int(r['spring'])) for D, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual(cat.TYPES['SSWA']['t'].split('|'), list(THICK))

    def test_drawn_inside_the_printed_limits(self):
        for code in CODES:
            part = GEN.parse(code)
            self.assertAlmostEqual(part.D - part.outer, .2)
            self.assertAlmostEqual(part.hole - part.d, .2)
            self.assertAlmostEqual(part.t - part.thick, .05)


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), set(), code)

    def test_every_wrong_value_fails(self):
        for name in ('outer_d', 'hole_d', 'disc_t'):
            for by in (-.1, .1):
                self.assertNotEqual(failed('SSWA15-2.0', built('SSWA15-2.0', **{name: state('SSWA15-2.0')[1][name] + by})), set(), (name, by))

    def test_swapped_letters_fail(self):
        # outer_d and hole_d swapped draw the same section, so that pair cannot fail here; the wrong values of each one do
        for a, b in (('hole_d', 'disc_t'), ('outer_d', 'disc_t')):
            numbers = state('SSWA15-2.0')[1]
            self.assertNotEqual(failed('SSWA15-2.0', built('SSWA15-2.0', **{a: numbers[b], b: numbers[a]})), set(), (a, b))


class Readers(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_size(self):
        for n in range(8, 82):
            D = f'{n / 2:g}'
            for t in (*THICK, '6.0', '1.5'):
                self.assertEqual(self.same(f'SSWA{D}-{t}')[1] is None, D in PRINTED and t in THICK, (D, t))

    def test_a_whole_thickness_is_written_out(self):
        self.assertEqual(self.same('SSWA15-2'), ('SSWA15-2.0', None))

    def test_the_sample_codes_build_every_row(self):
        self.assertLess(len(CODES), 250)
        built_rows = {(state(c)[0], READERS[state(c)[0]].parse(c)[0]['configuration']) for c in CODES}
        self.assertEqual(built_rows, {(d, name) for d, rows in ROWS.items() for name in rows})
        self.assertEqual({GEN.parse(c).type for c in CODES}, set(cat.TYPES))

    def test_refusals_of_codes_txt(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 6)
        for line in lines:
            code, reason = line[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, reason))

    def test_small_letters_and_a_loose_separator_after_the_type(self):
        code = 'SSWA15-2.0'
        for loose in (code.lower(), code.replace('SSWA', 'SSWA-'), code.replace('SSWA', 'SSWA ')):
            self.assertEqual(self.same(loose), (code, None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2547)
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
