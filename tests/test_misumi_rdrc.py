"""MISUMI hexagonal rods: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.rdrc.hexagonal-rod'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/rdrc-hexagonal-rod'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['rdrc-hexagonal-rod']
RECIPE = json.loads((PKG / 'rdrc-hexagonal-rod.recipe.json').read_text())['commands']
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
    corners, length = outline(numbers), numbers['length']
    pairs = list(zip(corners, corners[1:] + corners[:1]))
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in pairs) / 2
    faces = [{'surface_type': 'plane', 'plane_normal': [n, 0, 0], 'centroid': [x, 0, 0]} for n, x in ((-1.0, 0), (1.0, length))]
    edges = []
    for (y0, z0), (y1, z1) in pairs:                       # counterclockwise: the outside is on the right of each side
        size = math.hypot(y1 - y0, z1 - z0)
        faces.append({'surface_type': 'plane', 'plane_normal': [0, (z1 - z0) / size, (y0 - y1) / size], 'centroid': [length / 2, (y0 + y1) / 2, (z0 + z1) / 2]})
        edges += [{'start': [x, y0, z0], 'mid': [x, (y0 + y1) / 2, (z0 + z1) / 2], 'end': [x, y1, z1]} for x in (0, length)]
    cut, rims, threads = tapped(numbers, off)
    for t in threads:                                      # the flat floor of a hole that does not go through, looking back at its open end
        if t['start'] > 0 or t['end'] < length:
            normal, x = (-1.0, t['end']) if t['start'] <= 0 else (1.0, t['start'])
            faces.append({'surface_type': 'plane', 'plane_normal': [normal, 0, 0], 'centroid': [x, 0, 0]})
    ys, zs = [y for y, _ in corners], [z for _, z in corners]
    box = {'min': [0, min(ys), min(zs)], 'max': [length, max(ys), max(zs)]}
    return {'bodies': [{'closed': True, 'volume_mm3': area * length - cut, 'bbox': box}]}, edges + rims, faces, threads


def mirrored(shape):
    """The same body with its two ends exchanged."""
    measurement, edges, faces, threads = shape
    total = measurement['bodies'][0]['bbox']['max'][0]
    edges = [{k: [total - p[0], p[1], p[2]] for k, p in edge.items()} for edge in edges]
    threads = [{**t, 'start': total - t['end'], 'end': total - t['start']} for t in threads]
    faces = [{**f, 'plane_normal': [-f['plane_normal'][0], *f['plane_normal'][1:]], 'centroid': [total - f['centroid'][0], *f['centroid'][1:]]} for f in faces]
    return measurement, edges, faces, threads


def failed(code, shape=None):
    """The names of the rows that fail when `code` is asked for and `shape` was made."""
    return {r[1] for r in checker.evaluate(GEN.parse(code), *(shape or built(code))).rows if not r[0]}


# 2019 US p.2496, typed from the page a second time: B: L from, L to, (C), the thread sizes.
PRINTED = {6: (15, 400, 6.9, '3'), 7: (15, 400, 8.1, '3'), 8: (15, 400, 9.2, '3 4'), 10: (25, 600, 11.5, '3 4 5'), 12: (25, 600, 13.9, '3 4 5 6'),
           13: (25, 600, 15.0, '3 4 5 6'), 14: (35, 800, 16.2, '3 4 5 6'), 17: (35, 800, 19.6, '3 4 5 6 8'), 19: (35, 800, 21.9, '3 4 5 6 8'),
           24: (65, 1000, 27.7, '3 4 5 6 8 10 12'), 27: (65, 1000, 31.2, '3 4 5 6 8 10 12 16'), 30: (65, 1000, 34.6, '3 4 5 6 8 10 12 16'),
           32: (65, 1000, 36.9, '3 4 5 6 8 10 12 16')}


class Printed(unittest.TestCase):
    def test_every_size(self):
        self.assertEqual({int(k): (int(r['l_min']), int(r['l_max']), float(r['C']), r['taps'].replace('|', ' ')) for k, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual({t: r['sizes'] for t, r in cat.TYPES.items()}, {t: '|'.join(map(str, PRINTED)) for t in ('RDRC', 'RDRF', 'RDRS', 'RDRG', 'RDRA')})

    def test_the_flats_look_to_y_as_in_the_end_view(self):
        corners = outline({'hex_b': 32.0})
        self.assertAlmostEqual(max(y for y, _ in corners), 16)
        self.assertAlmostEqual(max(z for _, z in corners), 32 / math.sqrt(3))

    def test_a_hexagon_turned_by_30_degrees_fails(self):
        measurement, edges, faces, threads = built('RDRC32-200')
        body = measurement['bodies'][0]
        for end in ('min', 'max'):
            x, y, z = body['bbox'][end]
            body['bbox'][end] = [x, z, y]
        for face in faces:
            for key in ('plane_normal', 'centroid'):
                x, y, z = face[key]
                face[key] = [x, z, y]
        self.assertIn('side at 0 degrees from Y', failed('RDRC32-200', (measurement, edges, faces, threads)))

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
        for name in ('hex_b', 'length', 'tap_l'):
            for by in (-.1, .1):
                self.assertNotEqual(failed('RDRC32-200-WMC16', built('RDRC32-200-WMC16', **{name: state('RDRC32-200-WMC16')[0][name] + by})), set(), (name, by))

    def test_swapped_letters_fail(self):
        numbers = state('RDRC32-200-MC8')[0]
        self.assertNotEqual(failed('RDRC32-200-MC8', built('RDRC32-200-MC8', hex_b=numbers['length'], length=numbers['hex_b'])), set())

    def test_the_mirror_image_fails(self):
        self.assertNotEqual(failed('RDRC32-200-MC8', mirrored(built('RDRC32-200-MC8'))), set())

    def test_a_tap_in_one_end_is_not_a_tap_in_both(self):
        self.assertIn('threads', failed('RDRC32-200-MC8', built('RDRC32-200-MC8'.replace('MC', 'WMC'))))
        self.assertIn('threads', failed('RDRC32-200-WMC16', built('RDRC32-200-WMC16'.replace('WMC', 'MC'))))

    def test_another_thread_size_fails(self):
        self.assertNotEqual(failed('RDRC32-200-MC8', built('RDRC32-200-MC8'.replace('MC8', 'MC6'))), set())

    def test_the_tap_drill_is_a_gap(self):
        rows = {r[1]: r[0] for r in checker.evaluate(GEN.parse('RDRC32-200-MC8'), *built('RDRC32-200-MC8')).rows}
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
        for code, holes, row in (('RDRC8-16-WMC4', [(0, 16)], 'MC4'), ('RDRC8-17-WMC4', [(0, 8), (9, 17)], 'WMC4'), ('RDRC8-15-MC4', [(0, 8)], 'MC4')):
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
        code = 'RDRC10-300'
        for loose in (code.lower(), code.replace('RDRC', 'RDRC-'), code.replace('RDRC', 'RDRC ')):
            self.assertEqual(self.same(loose), (code, None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2496)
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
        for name, rows in GEN.module('tables').tables('rdrc-hexagonal-rod').items():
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
