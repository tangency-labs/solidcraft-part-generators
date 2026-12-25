"""MISUMI washers for coil springs: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.spgcc.spring-washer'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / 'parametric' / d / f'{d}.recipe.json').read_text())['commands'] for d in ('spgcc-spring-washer', 'spgcc-tapped-spring-washer')}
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
    points = profile(design, 'WasherProfile', numbers)
    volume, edges = turned(points)
    faces, threads, half, length = [], [], None, max(x for x, _ in points)
    for c in RECIPES[design]:
        p = c['params']
        if p.get('name') in off:
            continue
        if c['command'] == 'solid.cylinder':
            r = at(p['diameter'], numbers) / 2
            volume -= math.pi * r * r * length
            edges += [circle(0, r), circle(length, r)]
        if c['command'] == 'solid.thread':
            threads.append({'designation': p['designation'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': 0, 'end': length})
        if c['command'] == 'solid.box':
            x, y, _ = (at(v, numbers) for v in p['corner'])
            near = y if y > 0 else y + at(p['width'], numbers)
            half, r = abs(near), numbers['disc_h'] / 2 + numbers['h_dev'] / 2
            volume -= (length - x) * (r * r * math.acos(half / r) - half * math.sqrt(r * r - half * half))
            faces.append({'surface_type': 'plane', 'plane_normal': [0, math.copysign(1, near), 0], 'centroid': [(x + length) / 2, near, 0]})
    return {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box(points, half)}]}, edges, faces, threads


def mirrored(shape):
    """The same body with its two ends exchanged."""
    measurement, edges, faces, threads = shape
    total = measurement['bodies'][0]['bbox']['max'][0]
    return measurement, [{k: [total - p[0], p[1], p[2]] for k, p in edge.items()} for edge in edges], faces, threads


def failed(code, shape=None):
    """The names of the rows that fail when `code` is asked for and `shape` was made."""
    return {r[1] for r in checker.evaluate(GEN.parse(code), *(shape or built(code))).rows if not r[0]}


# 2019 US pp.2546 and 2547, typed from the page a second time: H: D from, D to, N or M, L, T, B.
PRINTED = {
    'metal': {8: (6, 6, '3', 5, 2), 10: (6, 8, '3 4', 5, 2), 12: (7, 10, '4 5 6', 5, 2), 15: (7, 13, '4 5 6 8 10', 6, 2),
              20: (9, 17, '6 8 10 12', 6, 3), 25: (11, 22, '8 10 12', 8, 3), 30: (15, 25, '12 16', 8, 5)},
    'resin': {10: (6, 8, '3 4', 6, 3), 15: (7, 13, '4 5 6', 7, 3), 20: (9, 17, '6 8 10', 7, 3), 25: (11, 22, '8 10 12', 10, 5), 30: (15, 25, '12 16', 10, 5)},
    'tapped': {10: (7, 8, '4', 8, 3, 8), 15: (7, 13, '4 6', 8, 3, 13), 20: (9, 17, '4 6 8 10', 8, 3, 17), 25: (12, 20, '4 6 8 10 12', 10, 5, 22),
               30: (16, 25, '6 8 10 12 16', 10, 5, 27)}}


class Printed(unittest.TestCase):
    def test_every_size(self):
        found = {}
        for r in cat.SIZES.values():
            values = (int(r['d_min']), int(r['d_max']), r['offered'].replace('|', ' '), int(r['L']), int(r['T'])) + ((int(r['B']),) if r['B'] else ())
            found.setdefault(r['series'], {})[int(r['H'])] = values
        self.assertEqual(found, PRINTED)


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), set(), code)

    def test_every_wrong_value_fails(self):
        for code, names in (('SPGCS20-9-6', ('disc_h', 'hub_d', 'hole_n', 'total_l', 'disc_t', 'cham')),
                            ('SPGMC20-16-6', ('disc_h', 'hub_d', 'flat_b', 'total_l', 'disc_t', 'cham'))):
            for name in names:
                for by in (-.1, .1):
                    self.assertNotEqual(failed(code, built(code, **{name: state(code)[1][name] + by})), set(), (code, name, by))

    def test_swapped_letters_fail(self):
        for a, b in (('disc_h', 'hub_d'), ('hub_d', 'hole_n'), ('total_l', 'disc_t')):
            numbers = state('SPGCS20-9-6')[1]
            self.assertNotEqual(failed('SPGCS20-9-6', built('SPGCS20-9-6', **{a: numbers[b], b: numbers[a]})), set(), (a, b))

    def test_the_mirror_image_fails(self):
        for code in ('SPGCS20-9-6', 'SPGMC20-16-6', 'SPGRS25-20-12'):
            self.assertNotEqual(failed(code, mirrored(built(code))), set(), code)

    def test_flats_and_knurling_are_told_apart(self):
        self.assertIn('flats on the flange', failed('SPGMC20-16-6', built('SPGRC20-16-6')))
        self.assertIn('flats on the flange', failed('SPGRC20-16-6', built('SPGMC20-16-6')))

    def test_another_thread_size_fails(self):
        self.assertIn('M: size', failed('SPGMC20-16-6', built('SPGMC20-16-8')))

    def test_the_flats_leave_the_hub_round(self):
        for code in CODES:
            part = GEN.parse(code)
            if part.B:
                self.assertGreaterEqual(part.B - part.hub, .099, code)
                self.assertGreater(part.disc, part.B, code)

    def test_threads_are_put_on_a_wall_that_exists_at_that_step(self):
        drill = None
        for c in RECIPES['spgcc-tapped-spring-washer']:
            p = c['params']
            if c['command'] == 'parameters.change':
                drill = float(p['changes']['tap_d'])
            if c['command'] == 'solid.thread':
                self.assertEqual((2 * p['faces'][0]['point'][1], 2 * p['from'][1]), (drill, drill), p['name'])
                self.assertEqual(drill, float(cat.TAPS[p['designation']]['drill']), p['name'])

    def test_rows_switch_on_one_thread_and_the_flats(self):
        for name, values in ROWS['spgcc-tapped-spring-washer'].items():
            kind, size = name.split('-')
            on = {k[9:] for k, v in values.items() if k.startswith('suppress:') and not v}
            self.assertEqual(on, {'Thread' + size} | ({'FlatPlusY', 'FlatMinusY'} if kind == 'FLAT' else set()), name)


class Readers(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_type_and_size(self):
        for typ, kind in cat.TYPES.items():
            for disc in (8, 10, 12, 15, 20, 25, 30, 35):
                row = PRINTED[kind['series']].get(disc)
                for hub in range(5, 27):
                    for inner in (3, 4, 5, 6, 8, 10, 12, 16):
                        ok = bool(row) and row[0] <= hub <= row[1] and str(inner) in row[2].split() and hub - inner >= 3
                        code = f'{typ}{disc}-{hub}-{inner}'
                        self.assertEqual(self.same(code)[1] is None, ok, code)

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
        code = 'SPGCS20-9-6'
        for loose in (code.lower(), code.replace('SPGCS', 'SPGCS-'), code.replace('SPGCS', 'SPGCS ')):
            self.assertEqual(self.same(loose), (code, None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2546)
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
