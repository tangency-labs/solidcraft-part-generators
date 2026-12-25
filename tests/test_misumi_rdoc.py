"""MISUMI rods: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.rdoc.rod'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/rdoc-rod'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['rdoc-rod']
RECIPE = json.loads((PKG / 'rdoc-rod.recipe.json').read_text())['commands']
ROWS = {c['params']['name']: c['params']['values'] for c in RECIPE if c['command'] == 'config.row'}
CODES = [c.code for c in GEN.codes() if c.valid]
DRILLS = {3: 2.5, 4: 3.3, 5: 4.2, 6: 5, 8: 6.8, 10: 8.5, 12: 10.2, 16: 14}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READER.parse(code)[0]['properties']['part_number'], None


def state(code):
    """(the numbers SolidCraft has after the reader, the suppressed features): the defaults, then the row, then the reader's own values."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    chosen = ROWS[reply['configuration']]
    values.update({k[6:]: v for k, v in chosen.items() if k.startswith('param:')})
    values.update({k: v for k, v in reply['parameters'].items() if k in values})
    return {k: float(v) for k, v in values.items()}, {k[9:] for k, v in chosen.items() if k.startswith('suppress:') and v}


def at(value, numbers):
    return float(value) if not isinstance(value, str) else float(eval(value, {'__builtins__': {}, 'sqrt': math.sqrt}, numbers))


def outline(numbers):
    """The first sketch of the recipe."""
    points = next(c['params'] for c in RECIPE if c['command'] == 'sketch.line')['points']
    return [(at(a, numbers), at(b, numbers)) for a, b in points]


def circle(x, r):
    return {'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]}


def tapped(numbers, off):
    """The tapped bores the recipe cuts, clipped to the body: (volume, edges, threads)."""
    volume, edges, threads = 0, [], []
    for c in RECIPE:
        p = c['params']
        if c['command'] != 'solid.cylinder' or p['name'] in off:
            continue
        start = at(p['base'][0], numbers)
        low, high = max(0, start), min(numbers['length'], start + at(p['height'], numbers))
        r = at(p['diameter'], numbers) / 2
        volume += math.pi * r * r * (high - low)
        edges += [circle(low, r), circle(high, r)]
        threads += [{'designation': t['params']['designation'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': low, 'end': high}
                    for t in RECIPE if t['command'] == 'solid.thread' and t['params']['name'] not in off
                    and t['params']['name'].startswith('Thread' + p['name'][3:])]
    return volume, edges, threads


def built(code, **change):
    """What SolidCraft measures on the recipe for `code`, worked out from the recipe's own expressions."""
    numbers, off = state(code)
    numbers.update(change)
    points = outline(numbers)
    loop = points + points[:1]
    volume = abs(sum(math.pi * (b[0] - a[0]) * (a[1] ** 2 + a[1] * b[1] + b[1] ** 2) / 3 for a, b in zip(loop, loop[1:])))
    cut, edges, threads = tapped(numbers, off)
    outer = max(r for _, r in points)
    box = {'min': [0, -outer, -outer], 'max': [max(x for x, _ in points), outer, outer]}
    edges += [circle(x, r) for x, r in points if r > 1e-9]
    return {'bodies': [{'closed': True, 'volume_mm3': volume - cut, 'bbox': box}]}, edges, [], threads


def mirrored(shape):
    """The same body with its two ends exchanged."""
    measurement, edges, faces, threads = shape
    total = measurement['bodies'][0]['bbox']['max'][0]
    edges = [{k: [total - p[0], p[1], p[2]] for k, p in edge.items()} for edge in edges]
    threads = [{**t, 'start': total - t['end'], 'end': total - t['start']} for t in threads]
    return measurement, edges, faces, threads


def failed(code, shape=None):
    """The names of the rows that fail when `code` is asked for and `shape` was made."""
    return {r[1] for r in checker.evaluate(GEN.parse(code), *(shape or built(code))).rows if not r[0]}


# 2019 US pp.2490 and 2491, typed from the page a second time.
COMMON = '3 4 5 6 8 10 12 13 15 16 18 20 25 30'
SIZES = {'RDOC': COMMON + ' 35 40 50 60', 'RDOB': COMMON + ' 35 40 50', 'RDOF': COMMON + ' 50 60 80', 'RDOS': COMMON + ' 50 60 80',
         'RD435S': '4 5 6 8 10 12 13 15 16 18 20', 'RD52A': '5 6 8 10 12 15 16 18 20', 'RDOT': '3 4 5 6', 'FRDOC': ' '.join(map(str, range(6, 31))),
         'FRDOS': ' '.join(map(str, range(6, 31)))}
LENGTHS = ((5, 10, 250), (10, 10, 500), (15, 10, 750), (17, 10, 900), (30, 20, 1000), (60, 30, 1000), (80, 30, 200))      # up to this D: L from, to
TAPS = ((5, ''), (7, '3'), (9, '3 4'), (11, '3 4 5'), (14, '3 4 5 6'), (19, '3 4 5 6 8'), (24, '3 4 5 6 8 10 12'), (30, '3 4 5 6 8 10 12 16'), (80, ''))


class Printed(unittest.TestCase):
    def test_sizes_of_every_type(self):
        self.assertEqual(len(cat.TYPES), 17)
        for typ, row in cat.TYPES.items():
            self.assertEqual(row['sizes'].replace('|', ' '), SIZES.get(typ, COMMON), typ)

    def test_lengths_chamfers_and_taps(self):
        for size, row in cat.SIZES.items():
            d = int(size)
            self.assertEqual((int(row['l_min']), int(row['l_max'])), next(line[1:] for line in LENGTHS if d <= line[0]), size)
            self.assertEqual(float(row['C']), .5 if d <= 16 else 1, size)
            self.assertEqual(row['taps'].replace('|', ' '), next(line[1] for line in TAPS if d <= line[0]), size)

    def test_recipe_rows(self):
        self.assertEqual(set(ROWS), {'PLAIN'} | {end + str(m) for end in ('MC', 'WMC') for m in DRILLS})
        for name, values in ROWS.items():
            on = {k[9:] for k, v in values.items() if k.startswith('suppress:') and not v}
            m = name.lstrip('WMC')
            want = set() if name == 'PLAIN' else {'TapLeft', f'ThreadLeftM{m}'} | ({'TapRight', f'ThreadRightM{m}'} if name[0] == 'W' else set())
            self.assertEqual(on, want, name)
            self.assertEqual(sum(k.startswith('suppress:') for k in values), 18, name)
            if m.isdigit():
                self.assertEqual(float(values['param:tap_d']), DRILLS[int(m)], name)

    def test_each_thread_is_put_on_a_wall_that_exists_at_that_step(self):
        now = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
        for c in RECIPE:
            p = c['params']
            if c['command'] == 'parameters.change':
                now.update(p['changes'])
            if c['command'] == 'solid.thread':
                m = int(p['designation'][1:])
                (x, y, z), start = p['faces'][0]['point'], p['from']
                self.assertEqual((float(now['tap_d']), 2 * y, z, start[1]), (DRILLS[m], DRILLS[m], 0, y), p['name'])
                length, depth = float(now['length']), float(now['tap_l'])
                left = p['name'].startswith('ThreadLeft')
                self.assertTrue(0 < x < depth if left else length - depth < x < length, p['name'])
                self.assertTrue(start[0] < -1000 if left else start[0] > 2000, p['name'])


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), set(), code)

    def test_every_wrong_value_fails(self):
        for name in ('rod_d', 'length', 'cham', 'tap_l'):
            for by in (-.1, .1):
                self.assertNotEqual(failed('RDOC30-200-WMC16', built('RDOC30-200-WMC16', **{name: state('RDOC30-200-WMC16')[0][name] + by})), set(), (name, by))

    def test_swapped_letters_fail(self):
        numbers = state('RDOC30-200-MC8')[0]
        self.assertNotEqual(failed('RDOC30-200-MC8', built('RDOC30-200-MC8', rod_d=numbers['length'], length=numbers['rod_d'])), set())

    def test_the_mirror_image_fails(self):
        self.assertNotEqual(failed('RDOC30-200-MC8', mirrored(built('RDOC30-200-MC8'))), set())

    def test_a_tap_in_one_end_is_not_a_tap_in_both(self):
        self.assertIn('threads', failed('RDOC30-200-MC8', built('RDOC30-200-MC8'.replace('MC', 'WMC'))))
        self.assertIn('threads', failed('RDOC30-200-WMC16', built('RDOC30-200-WMC16'.replace('WMC', 'MC'))))

    def test_another_thread_size_fails(self):
        self.assertNotEqual(failed('RDOC30-200-MC8', built('RDOC30-200-MC8'.replace('MC8', 'MC6'))), set())

    def test_the_tap_drill_is_a_gap(self):
        rows = {r[1]: r[0] for r in checker.evaluate(GEN.parse('RDOC30-200-MC8'), *built('RDOC30-200-MC8')).rows}
        self.assertEqual(rows['tap drill and the end of the pilot hole'], 'GAP')


class Readers(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_type_and_size_at_the_ends_of_its_range(self):
        for typ, kind in cat.TYPES.items():
            write = (lambda d, l: f'{typ}{d}-{l}') if kind['kind'] == 'selectable' else (lambda d, l: f'{typ}-D{d}-L{l}')
            for d in range(1, 82):
                offered = str(d) in kind['sizes'].split('|')
                low, high = (int(cat.SIZES[str(d)][k]) for k in ('l_min', 'l_max')) if offered else (100, 100)
                for length, ok in ((low, offered), (high, offered), (low - 1, False), (high + 1, False)):
                    self.assertEqual(self.same(write(d, length))[1] is None, ok, write(d, length))

    def test_a_short_rod_is_tapped_through(self):
        for code, holes, row in (('RDOC30-32-MC16', [(0, 32)], 'MC16'), ('RDOC30-33-MC16', [(0, 32)], 'MC16'), ('RDOC30-64-WMC16', [(0, 64)], 'MC16'),
                                  ('RDOC30-65-WMC16', [(0, 32), (33, 65)], 'WMC16'), ('RDOC6-12-WMC3', [(0, 12)], 'MC3'), ('RDOC6-10-MC3', [(0, 6)], 'MC3')):
            self.assertEqual(self.same(code), (code, None))
            self.assertEqual([hole[1:] for hole in GEN.parse(code).bores], holes, code)
            self.assertEqual(READER.parse(code)[0]['configuration'], row, code)
            self.assertEqual(failed(code), set(), code)

    def test_the_sample_codes_build_every_row(self):
        self.assertLess(len(CODES), 150)
        self.assertEqual({READER.parse(c)[0]['configuration'] for c in CODES}, set(ROWS))
        self.assertEqual({GEN.parse(c).type for c in CODES}, set(cat.TYPES))

    def test_refusals_of_codes_txt(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 9)
        for line in lines:
            code, reason = line[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, reason))

    def test_small_letters_and_a_loose_separator_after_the_type(self):
        code = 'RDOC15-700'
        for loose in (code.lower(), code.replace('RDOC', 'RDOC-'), code.replace('RDOC', 'RDOC ')):
            self.assertEqual(self.same(loose), (code, None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2490)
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
            reply = READER.parse(code)[0]
            again = READER.call('fields', reply['configuration'], reply['parameters'])
            written = again['part_type'] + ('-' + again['code'] if 'code' in again else again['joined'])
            self.assertEqual(written, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in CODES:
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('rdoc-rod').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), [[str(v) for v in row] for row in rows], name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        names = [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add']
        self.assertLess(len(names), 64)
        self.assertNotIn('g', names)
        self.assertNotIn('Body', [c['params'].get('body_name') for c in RECIPE])


if __name__ == '__main__':
    unittest.main()
