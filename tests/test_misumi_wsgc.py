"""MISUMI sponge washers: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.wsgc.sponge-washer'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / 'parametric' / d / f'{d}.recipe.json').read_text())['commands'] for d in ('wsgc-sponge-washer',)}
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
    design, numbers, off = state(code)
    numbers.update(change)
    points = profile(design, 'DiscProfile', numbers)
    volume, edges = turned(points)
    if 'Hole' not in off:
        r = at(next(c['params'] for c in RECIPES[design] if c['params'].get('name') == 'Hole')['diameter'], numbers) / 2
        volume -= math.pi * r * r * numbers['thick']
        edges += [circle(0, r), circle(numbers['thick'], r)]
    return {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box(points)}]}, edges


def failed(code, shape=None):
    """The names of the rows that fail when `code` is asked for and `shape` was made."""
    return {r[1] for r in checker.evaluate(GEN.parse(code), *(shape or built(code))).rows if not r[0]}


# 2019 US p.2573, typed from the page a second time (with and without adhesive the same): D: V, T of the selectable types.
PRINTED = {6: ('2', '3'), 8: ('2 3 4', '3'), 10: ('3 4 5 6', '3 5'), 12: ('4 5 6 8', '3 5'), 15: ('4 5 6 8 10', '3 5'), 20: ('5 6 8 10 12', '3 5 10'),
           25: ('5 6 8 10 12 16 20', '3 5 10'), 30: ('5 6 8 10 12 16 20', '3 5 10'), 35: ('8 10 12 16 20 25', '5 10'), 40: ('8 10 12 16 20 25 30', '5 10'),
           50: ('8 10 12 16 20 25 30', '5 10'), 60: ('12 16 20 25 30 40', '5 10')}
PLAIN = 'WSGC WSGP WSGB WSEA WSGA WSGF'.split()
SELECTABLE = PLAIN + [t + 'A' for t in PLAIN]
CONFIGURABLE = [t + a for a in ('', 'A') for t in 'WSGNC WSGNP WSGNB WSEPA WSGNA WSGNF'.split()]


def holes(outside):
    """The holes printed for a D of the configurable types, V0 among them."""
    return [0] + [v for v in range(5, 81) if outside - v >= (5 if outside <= 40 else 8)]


def smallest(typ, thick):
    """The smallest D printed with a dot for this T, 0 without one."""
    if typ.startswith('WSGNF'):
        return {2: 10, 3: 10, 5: 10, 10: 41}.get(thick, 0)
    return {3: 10, 5: 10, 8: 10, 10: 21}.get(thick, 0)


class Printed(unittest.TestCase):
    def test_every_size(self):
        self.assertEqual({int(d): (r['V'].replace('|', ' '), r['T'].replace('|', ' ')) for d, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual([t for t, r in cat.TYPES.items() if r['kind'] == 'selectable'], SELECTABLE)
        self.assertEqual([t for t, r in cat.TYPES.items() if r['kind'] == 'configurable'], CONFIGURABLE)


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), set(), code)

    def test_every_wrong_value_fails(self):
        for code in ('WSGPA15-6-5', 'WSGNA5-D19-V6'):
            for name in ('outer_d', 'hole_v', 'thick'):
                for by in (-.1, .1):
                    self.assertNotEqual(failed(code, built(code, **{name: state(code)[1][name] + by})), set(), (code, name, by))

    def test_swapped_letters_fail(self):
        for a, b in (('outer_d', 'hole_v'), ('outer_d', 'thick'), ('hole_v', 'thick')):
            numbers = state('WSGPA15-6-5')[1]
            self.assertNotEqual(failed('WSGPA15-6-5', built('WSGPA15-6-5', **{a: numbers[b], b: numbers[a]})), set(), (a, b))

    def test_a_hole_is_told_from_no_hole(self):
        self.assertIn('circular edges of the outline', failed('WSGNA5-D19-V0', built('WSGNA5-D19-V6')))
        self.assertIn('circular edges of the outline', failed('WSGNA5-D19-V6', built('WSGNA5-D19-V0')))


class Readers(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_selectable_size(self):
        for typ in SELECTABLE:
            for outside in [*PRINTED, 7, 18, 70]:
                for hole in (1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 25, 30, 40):
                    for thick in (1, 2, 3, 4, 5, 10):
                        ok = outside in PRINTED and all(str(v) in PRINTED[outside][i].split() for i, v in enumerate((hole, thick)))
                        code = f'{typ}{outside}-{hole}-{thick}'
                        self.assertEqual(self.same(code)[1] is None, ok, code)

    def test_every_configurable_diameter_and_hole(self):
        for outside in range(9, 102):
            for hole in range(0, 83):
                code = f'WSGNC5-D{outside}-V{hole}'
                self.assertEqual(self.same(code)[1] is None, 10 <= outside <= 100 and hole in holes(outside), code)

    def test_every_configurable_type_and_thickness(self):
        for typ in CONFIGURABLE:
            for thick in range(1, 12):
                for outside in (10, 20, 21, 40, 41, 100):
                    code = f'{typ}{thick}-D{outside}-V5'
                    self.assertEqual(self.same(code)[1] is None, 0 < smallest(typ, thick) <= outside, code)

    def test_the_adhesive_film_is_named_not_drawn(self):
        self.assertEqual(state('WSGPA15-6-5')[1], state('WSGP15-6-5')[1])
        rows = {r[1]: r[0] for r in checker.evaluate(GEN.parse('WSGPA15-6-5'), *built('WSGPA15-6-5')).rows}
        self.assertEqual(rows['adhesive film on one face'], 'GAP')

    def test_the_sample_codes_build_every_row(self):
        self.assertLess(len(CODES), 250)
        built_rows = {(state(c)[0], READERS[state(c)[0]].parse(c)[0]['configuration']) for c in CODES}
        self.assertEqual(built_rows, {(d, name) for d, rows in ROWS.items() for name in rows})
        self.assertEqual({GEN.parse(c).type for c in CODES}, set(cat.TYPES))

    def test_refusals_of_codes_txt(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 9)
        for line in lines:
            code, reason = line[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, reason))

    def test_small_letters_and_a_loose_separator_after_the_type(self):
        code = 'WSGPA15-6-5'
        for loose in (code.lower(), code.replace('WSGPA', 'WSGPA-'), code.replace('WSGPA', 'WSGPA ')):
            self.assertEqual(self.same(loose), (code, None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2573)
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
