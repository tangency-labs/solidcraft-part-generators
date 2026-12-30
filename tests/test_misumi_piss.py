"""MISUMI pipes: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.piss.pipe'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / 'parametric' / d / f'{d}.recipe.json').read_text())['commands'] for d in ('piss-pipe',)}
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
    (x0, inner), (_, outer), (x1, _), _ = profile(design, 'PipeProfile', numbers)
    top = [(x0, outer), (x1, outer)]
    if 'ChamferLeft' not in off:
        (ax, ar), _, _ = profile(design, 'LeftCorner', numbers)          # 45 degrees: from (ax, ar) up to the right
        top[:1] = [(x0, ar + x0 - ax), (ax + outer - ar, outer)]
    if 'ChamferRight' not in off:
        (ax, ar), _, _ = profile(design, 'RightCorner', numbers)
        top[-1:] = [(ax - outer + ar, outer), (x1, ar + ax - x1)]
    points = [(x0, inner)] + top + [(x1, inner)]
    volume, edges = turned(points)
    threads, shoulders = [], []
    for command in RECIPES[design]:
        p = command['params']
        if command['command'] == 'solid.cylinder' and p['name'] not in off:
            start = at(p['base'][0], numbers)
            low, high = max(x0, start), min(x1, start + at(p['height'], numbers))
            radius = at(p['diameter'], numbers) / 2
            mouth, shoulder = (low, high) if start < x0 else (high, low)
            volume -= math.pi * (radius ** 2 - inner ** 2) * (high - low)
            edges = [e for e in edges if e != circle(mouth, inner)]
            edges += [circle(mouth, radius), circle(shoulder, radius), circle(shoulder, inner)]
            shoulders.append(shoulder)
        if command['command'] == 'solid.thread' and p['name'] not in off:
            depth = at(p['length'], numbers)
            low, high = (x0, x0 + depth) if p['from'][0] < 0 else (x1 - depth, x1)
            threads.append({'designation': p['designation'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': low, 'end': high})
    if threads:
        faces = [{'surface_type': 'plane', 'plane_normal': [1, 0, 0], 'centroid': [x, 0, 0]} for x in [x0, x1] + shoulders]
        return {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box(points)}]}, edges, faces, threads
    return {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box(points)}]}, edges


def failed(code, shape=None):
    """The names of the rows that fail when `code` is asked for and `shape` was made."""
    return {r[1] for r in checker.evaluate(GEN.parse(code), *(shape or built(code))).rows if not r[0]}


# 2019 US p.2497, typed from the page a second time.
BORE = {6: '3 4', 8: '3 4 5 6', 10: '3 4 5 6 8', 12: '3 4 5 6 8 10', 13: '5 6 8 10', 14: '4 5 6 8 10', 15: '4 5 6 8 10 12', 16: '4 5 6 8 10 12',
        20: '5 6 8 10 12 15 16', 25: '8 10 12 15 16 20', 30: '10 20 25'}
WALL = {3: (250, '0.5 1'), 4: (250, '0.5 1'), 5: (250, '0.5 1 1.5'), 6: (500, '0.5 1 1.5 2'), 8: (500, '0.5 1 1.5 2'), 10: (500, '0.5 1 1.5 2 2.5 3'),
        13: (900, '0.5 1 1.5 2 2.5 3'), 15: (900, '1 1.5 2 2.5 3 4'), 16: (900, '1.5 2 2.5 3 4 5'), 20: (1000, '2 2.5 3 4 5'), 25: (1000, '2.5 3 4 5 6'),
        30: (1000, '4 5 6')}


class Printed(unittest.TestCase):
    def test_every_size(self):
        rows = {(r['second'], int(r['D'])): (int(r['l_min']), int(r['l_max']), r['offered'].replace('|', ' ')) for r in cat.SIZES.values()}
        self.assertEqual({d: r for (s, d), r in rows.items() if s == 'bore'}, {d: (10, 1000, v) for d, v in BORE.items()})
        self.assertEqual({d: r for (s, d), r in rows.items() if s == 'wall'}, {d: (10, most, t) for d, (most, t) in WALL.items()})


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), set(), code)

    def test_every_wrong_value_fails(self):
        for code, names in (('PISS20-10-400', ('pipe_d', 'hole_d', 'length')), ('PIPS30-4-200', ('pipe_d', 'hole_d', 'length', 'cham'))):
            for name in names:
                for by in (-.1, .1):
                    self.assertNotEqual(failed(code, built(code, **{name: state(code)[1][name] + by})), set(), (code, name, by))

    def test_untapped_outline_and_volume_stay_checked(self):
        for code in ('PISS20-10-400', 'PISK20-10-400', 'PISN20-10-400', 'PIPS30-4-200'):
            shape = built(code)
            rows = {r[1]: r for r in checker.evaluate(GEN.parse(code), *shape).rows}
            self.assertIs(rows['volume from the printed letters'][0], True, code)
            self.assertIs(rows['circular edges of the outline'][0], True, code)
            shape[0]['bodies'][0]['volume_mm3'] += 100
            self.assertIn('volume from the printed letters', failed(code, shape))
            shape = built(code)
            shape[1].pop()
            self.assertIn('circular edges of the outline', failed(code, shape))

    def test_swapped_letters_fail(self):
        self.assertNotEqual(failed('PISS20-10-400', built('PISS20-10-400', pipe_d=10, hole_d=20)), set())
        self.assertNotEqual(failed('PIPS10-3-100', built('PIPS10-3-100', hole_d=3)), set())             # t is the wall, not the bore

    def test_a_chamfer_on_one_end_only_fails(self):
        measurement, edges = built('PIPS20-3-100')
        for keep in (0, 100):                              # the other end left sharp
            wrong = [e for e in edges if e['start'][0] == keep or abs(e['start'][0] - 50) == 49 and abs(e['start'][0] - keep) < 2 or e['start'][1] == 7]
            self.assertIn('circular edges of the outline', failed('PIPS20-3-100', (measurement, wrong + [circle(100 - keep, 10)])))

    def test_drawn_inside_the_printed_limits(self):
        part = GEN.parse('PISS20-10-400')
        self.assertAlmostEqual(part.outer, 19.85)
        self.assertAlmostEqual(part.bore, 10.2)


class Readers(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_type_and_size_at_the_ends_of_its_range(self):
        walls = ['0.5'] + [f'{n / 2:g}' for n in range(2, 13)]
        for typ in cat.TYPES:
            for d in range(1, 32):
                row = cat.SIZES.get(f"{cat.second(typ)}-{d}")
                for inner in walls if typ == 'PIPS' else map(str, range(2, 27)):
                    ok = bool(row) and inner in row['offered'].split('|') and (typ, inner) != ('PIPS', '0.5')
                    high = int(row['l_max']) if row else 1000
                    for length, inside in ((10, True), (high, True), (9, False), (high + 1, False)):
                        code = f'{typ}{d}-{inner}-{length}'
                        self.assertEqual(self.same(code)[1] is None, ok and inside, code)

    def test_lkc_is_a_tolerance(self):
        for length, ok in ((99, False), (100, True), (500, True), (501, False)):
            self.assertEqual(self.same(f'PISK20-10-{length}-LKC')[1] is None, ok, length)
        self.assertEqual(state('PISK20-10-300-LKC')[1], state('PISK20-10-300')[1])

    def test_the_sample_codes_build_every_row(self):
        self.assertLess(len(CODES), 250)
        built_rows = {(state(c)[0], READERS[state(c)[0]].parse(c)[0]['configuration']) for c in CODES}
        self.assertEqual(built_rows, {(d, name) for d, rows in ROWS.items() for name in rows})
        self.assertEqual({GEN.parse(c).type for c in CODES}, set(cat.TYPES))

    def test_refusals_of_codes_txt(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 11)
        for line in lines:
            code, reason = line[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, reason))

    def test_small_letters_and_a_loose_separator_after_the_type(self):
        code = 'PISS20-10-400'
        for loose in (code.lower(), code.replace('PISS', 'PISS-'), code.replace('PISS', 'PISS ')):
            self.assertEqual(self.same(loose), (code, None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2497)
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
