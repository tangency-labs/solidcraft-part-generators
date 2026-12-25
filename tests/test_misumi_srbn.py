"""MISUMI disk springs: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.srbn.disk-spring'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / 'parametric' / d / f'{d}.recipe.json').read_text())['commands'] for d in ('srbn-disk-spring',)}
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
    points = profile(design, 'SpringSection', numbers)
    volume, edges = turned(points)
    return {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box(points)}]}, edges


def mirrored(shape):
    """The same spring turned over."""
    measurement, edges = shape
    total = measurement['bodies'][0]['bbox']['max'][0]
    return measurement, [{k: [total - p[0], p[1], p[2]] for k, p in edge.items()} for edge in edges]


def failed(code, shape=None):
    """The names of the rows that fail when `code` is asked for and `shape` was made."""
    return {r[1] for r in checker.evaluate(GEN.parse(code), *(shape or built(code))).rows if not r[0]}


# 2019 US p.2523, typed from the page a second time: D: d, then t, H, h of A, then of B.
PRINTED = {
    '8': (4.2, .3, .55, .25, .4, .6, .2), '10': (5.2, .4, .7, .3, .5, .75, .25), '12.5': (6.2, .5, .85, .35, .7, 1, .3), '14': (7.2, .5, .9, .4, .8, 1.1, .3),
    '16': (8.2, .6, 1.05, .45, .9, 1.25, .35), '18': (9.2, .7, 1.2, .5, 1, 1.4, .4), '20': (10.2, .8, 1.35, .55, 1.1, 1.55, .45),
    '22.5': (11.2, .8, 1.45, .65, 1.25, 1.75, .5), '25': (12.2, .9, 1.6, .7, 1.5, 2.05, .55), '28': (14.2, 1, 1.8, .8, 1.5, 2.15, .65),
    '31.5': (16.3, 1.25, 2.15, .9, 1.75, 2.45, .7), '35.5': (18.3, 1.25, 2.25, 1, 2, 2.8, .8), '40': (20.4, 1.5, 2.65, 1.15, 2.25, 3.15, .9),
    '45': (22.4, 1.75, 3.05, 1.3, 2.5, 3.5, 1), '50': (25.4, 2, 3.4, 1.4, 3, 4.1, 1.1)}


class Printed(unittest.TestCase):
    def test_every_size(self):
        self.assertEqual(len(cat.SIZES), 30)
        for size, (d, *rest) in PRINTED.items():
            for load, values in (('A', rest[:3]), ('B', rest[3:])):
                row = cat.SIZES[f'{size}-{load}']
                self.assertEqual([float(row[k]) for k in ('d', 't', 'H', 'h')], [d, *values], (size, load))
                self.assertAlmostEqual(float(row['t']) + float(row['h']), float(row['H']))


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), set(), code)

    def test_every_wrong_value_fails(self):
        for code in ('SRBN22.5-A', 'SSRBN50-B'):
            for name in ('outer_d', 'inner_d', 'free_h', 'edge_r', 'edge_x'):
                for by in (-.03, .03):
                    self.assertNotEqual(failed(code, built(code, **{name: state(code)[1][name] + by})), set(), (code, name, by))

    def test_swapped_diameters_fail(self):
        self.assertNotEqual(failed('SRBN22.5-A', built('SRBN22.5-A', outer_d=11.2, inner_d=22.5)), set())

    def test_the_other_load_type_fails(self):
        self.assertNotEqual(failed('SRBN22.5-A', built('SRBN22.5-B')), set())

    def test_the_spring_turned_over_fails(self):
        self.assertIn('the wide side is at x = 0', failed('SRBN22.5-A', mirrored(built('SRBN22.5-A'))))

    def test_upright_edges_fail(self):
        """The simple drawing, with D and d on upright walls of height t, is not the printed one."""
        points = [(0, 11.25), (.8, 11.25), (1.45, 5.6), (.65, 5.6)]
        volume, edges = turned(points)
        shape = {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box(points)}]}, edges
        self.assertIn('the four corners are different ones', failed('SRBN22.5-A', shape))


class Readers(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_size(self):
        for typ in cat.TYPES:
            for n in range(10, 104):
                size = f'{n / 2:g}'
                for load in 'ABC':
                    self.assertEqual(self.same(f'{typ}{size}-{load}')[1] is None, size in PRINTED and load != 'C', (typ, size, load))

    def test_large_carbon_steel_springs_are_not_treated(self):
        for code, surface in (('SRBN40-A', 'black oxide'), ('SRBN45-A', 'none (D 45 and 50 are not treated)'), ('SSRBN45-A', 'none printed')):
            self.assertEqual(GEN.parse(code).surface, surface)
            self.assertEqual(READERS['srbn-disk-spring'].parse(code)[0]['properties']['surface'], surface)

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
        code = 'SRBN22.5-A'
        for loose in (code.lower(), code.replace('SRBN', 'SRBN-'), code.replace('SRBN', 'SRBN ')):
            self.assertEqual(self.same(loose), (code, None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2523)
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
