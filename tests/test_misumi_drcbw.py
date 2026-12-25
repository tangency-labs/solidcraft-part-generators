"""MISUMI idler sprockets with hub: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.drcbw.idler-sprocket'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/drcbw-idler'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['drcbw-idler']
RECIPE = json.loads((PKG / 'drcbw-idler.recipe.json').read_text())['commands']
ROWS = {c['params']['name']: {k.removeprefix('param:'): v for k, v in c['params']['values'].items()} for c in RECIPE if c['command'] == 'config.row'}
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
    return READER.parse(code)[0]['properties']['part_number'], None


def value(expression, names):
    if not isinstance(expression, str):
        return float(expression)
    return float(eval(expression.replace(' mm', '').replace(' deg', '*pi/180'), {'__builtins__': {}, 'sqrt': math.sqrt, 'sin': math.sin, 'cos': math.cos, 'tan': math.tan, 'pi': math.pi}, names))


def parameters(code):
    """The numbers SolidCraft has after the reader: the defaults, then the row, then the reader's own values, then the expressions."""
    reply = READER.parse(code)[0]
    raw = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    for source in (ROWS[reply['configuration']], reply['parameters']):
        raw.update({k: v for k, v in source.items() if k in raw})
    names = {}
    for name, expression in raw.items():
        names[name] = value(expression, names)
    return names


def holds(condition, names):
    if condition['type'] == 'not':
        return not holds(condition['condition'], names)
    if condition['type'] in ('all', 'any'):
        return {'all': all, 'any': any}[condition['type']](holds(c, names) for c in condition['conditions'])
    got, wanted = names[condition['parameter']], float(condition['expression'])
    return {'eq': got == wanted, 'ge': got >= wanted}[condition['operator']]


def suppressed(names):
    return {r['effect']['feature'] for c in RECIPE if c['command'] == 'config.rule' for r in c['params']['rules']
            if r['effect']['value'] and holds(r['condition'], names)}


def circle(center, radius, axis):
    """A closed edge as SolidCraft gives it: start and end are one point, mid is opposite."""
    across = 1 if axis == 0 else 0
    start, mid = list(center), list(center)
    start[across] += radius
    mid[across] -= radius
    return {'start': start, 'mid': mid, 'end': list(start)}


def wall(center, radius, axis):
    return {'surface_type': 'cylinder', 'centroid': list(center),
            'cylinder': {'radius': radius, 'origin': list(center), 'axis': [float(i == axis) for i in range(3)]}}


def flat(center, normal, area=1.0):
    return {'surface_type': 'plane', 'centroid': list(center), 'plane_normal': [float(v) for v in normal], 'area': area}


# 2019 US pp.1527 and 1528, typed from the pages a second time, column by column.
TEETH = {'35': '10 12 13 14 15 16 18 20 21 25 32', '40': '10 11 12 13 14 15 16 17 18 19 20 24 25 26', '50': '12 14 15 17 18 20 24 28',
         '60': '12 14 15 17 19 20 22 25 30', '2040': '21 23 25', '2050': '19 21 25', '2060': '19 25'}
PITCH = {'35': '30.82 36.8 39.8 42.81 45.81 48.82 54.85 60.89 63.91 76 97.18',
         '40': '41.1 45.08 49.07 53.07 57.07 61.08 65.1 69.12 73.14 77.16 81.18 97.3 101.33 105.36',
         '50': '61.34 71.34 76.35 86.39 91.42 101.48 121.62 141.79', '60': '73.6 85.61 91.62 103.67 115.74 121.78 133.86 151.99 182.25',
         '2040': '86.17 94.15 102.14', '2050': '97.78 107.72 127.67', '2060': '117.34 153.2'}
OUTSIDE = {'35': '34 41 44 47 51 54 60 66 69 81 102', '40': '46 51 55 59 63 67 71 76 80 84 88 104 108 112', '50': '69 79 84 94 100 110 130 150',
           '60': '83 95 101 113 126 132 144 162 193', '2040': '92 100 108', '2050': '105 115 135', '2060': '126 162'}
HUB = {'35': '24.5 30.5 32 32 35 37 44 50 53 53 53', '40': '32 36 40 37 42 46 50 54 57 62 67 63 63 63', '50': '50 52 57 67 72 73 73 73',
       '60': '51 62 68 73 83 83 83 83 83', '2040': '69 77 63', '2050': '73 73 73', '2060': '83 80'}
LENGTH = {'35': '20 20 20 20 20 20 20 20 20 22 22', '40': '22 22 22 22 22 22 22 22 22 22 25 25 25 25', '50': '25 25 25 25 28 28 28 28',
          '60': '32 32 32 32 40 40 40 40 40', '2040': '25 25 25', '2050': '28 28 28', '2060': '40 45'}
BEARING = {'35': '6700 6801 6801 6901 6001 6001 6002 6002 6002 6904 6904',
           '40': '6801 6901 6001 6001 6001 6002 6002 6904 6904 6904 6905 6905 6905 6905', '50': '6202 6202 6904 6904 6005 6005 6006 6907',
           '60': '6202 6204 6204 6205 6206 6206 6206 6207 6207', '2040': '6904 6905 6905', '2050': '6005 6006 6006', '2060': '6206 6206'}
SIZE = {'6700': '10 13 15 4', '6801': '12 18 21 5', '6901': '12 21 24 6', '6001': '12 24 28 8', '6002': '15 28 32 9', '6904': '20 34 37 9', '6905': '25 36 42 9',
        '6202': '15 29 35 11', '6005': '25 41 47 12', '6006': '30 48 55 13', '6907': '35 49 55 10', '6204': '20 40 47 14', '6205': '25 45 52 15',
        '6206': '30 55 62 16', '6207': '35 60 72 17'}                                   # d, Dh, D1, b
WIDTH = {'35': 4.3, '40': 7.2, '50': 8.7, '60': 11.7, '2040': 7.2, '2050': 8.7, '2060': 11.7}
ROLLER = {'35': 5.08, '40': 7.92, '50': 10.16, '60': 11.91, '2040': 7.95, '2050': 10.16, '2060': 11.91}
GROOVED = {'35-10', '35-12', '35-13', '40-10', '40-11', '40-12', '50-12'}


def offered():
    for no, teeth in TEETH.items():
        for count in teeth.split():
            yield f'DRCBW{no}-{count}'
            if no in ('35', '40', '50'):
                yield f'DRCSBW{no}-{count}'


def turned(points):
    """Bounding box, faces and edges of a closed profile of (x, radius) points turned about the X axis."""
    faces, edges = [], [circle((x, 0, 0), r, 0) for x, r in points]
    for (x0, r0), (x1, r1) in zip(points, points[1:] + points[:1]):
        if r0 == r1:
            faces.append(wall(((x0 + x1) / 2, 0, 0), r0, 0))
        else:
            faces.append(flat((x0, 0, 0), (1, 0, 0)))
    xs, outer = [x for x, _ in points], max(r for _, r in points)
    return {'min': [min(xs), -outer, -outer], 'max': [max(xs), outer, outer]}, faces, edges


def profile(name, n):
    """The points of the sketch called `name`, with the numbers n."""
    at = next(i for i, c in enumerate(RECIPE) if c['command'] == 'sketch.create' and c['params']['name'] == name)
    return [tuple(value(v, n) for v in p) for p in RECIPE[at + 1]['params']['points']]


def middle(a, b, c):
    '''Center and radius of the circle through three points.'''
    (ax, ay), (bx, by), (cx, cy) = a, b, c
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    p, q, r = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    x, y = (p * (by - cy) + q * (cy - ay) + r * (ay - by)) / d, (p * (cx - bx) + q * (ax - cx) + r * (bx - ax)) / d
    return x, y, math.hypot(ax - x, ay - y)


def built(code, **change):
    '''What SolidCraft would measure on the features of the recipe with the reader's values, as far as the check reads it.'''
    n = parameters(code)
    n.update(change)
    for c in RECIPE:                                                            # the derived numbers follow a changed one
        p = c['params']
        if c['command'] == 'parameters.add' and p['name'] in ('gap_a', 'seat_u', 'seat_v', 'gap_out', 'end_u', 'end_v', 'root_r'):
            n[p['name']] = value(p['expression'], n)
    solid = {}
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.cylinder'):
        start = value(p['base'][0], n)
        solid[p['name']] = (value(p['diameter'], n) / 2, start, start + value(p['height'], n))
    (tip, _, plate), (hub, foot, end) = solid['Blank'], solid['Hub']
    (inner, *_), (seat, _, first), (_, second, _) = solid['MiddleBore'], solid['PlateSeat'], solid['HubSeat']
    faces, edges = {'Main': []}, {'Main': []}
    for radius, places in ((hub, (foot, end)), (seat, (0, first)), (seat, (second, end)), (inner, (first, second))):
        faces['Main'].append(wall((sum(places) / 2, 0, 0), radius, 0))
        edges['Main'] += [circle((x, 0, 0), radius, 0) for x in places]
    faces['Main'] += [flat((x, 0, 0), (side, 0, 0)) for x, side in ((0, -1), (plate, 1), (end, 1), (first, -1), (second, 1))]
    arc = next(c['params'] for c in RECIPE if c['command'] == 'sketch.arc.three_point')
    y, z, radius = middle(*([value(v, n) for v in arc[k]] for k in ('start', 'through', 'end')))
    count = int(value(next(c['params']['count'] for c in RECIPE if c['command'] == 'solid.pattern.circular'), n))
    for i in range(count):
        a = 2 * math.pi * i / count
        faces['Main'].append(wall((plate / 2, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)), radius, 0))
        faces['Main'].append({'surface_type': 'cylinder', 'centroid': [plate / 2, tip * math.cos(a), tip * math.sin(a)],
                              'cylinder': {'radius': tip, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}})
        for x in (0, plate):                                                    # the land of the tooth, a short arc on Do
            edges['Main'].append({k: [x, tip * math.cos(a + b), tip * math.sin(a + b)] for k, b in (('start', -.01), ('mid', 0), ('end', .01))})
    bodies = [{'name': 'Main', 'closed': True, 'bbox': {'min': [0, -tip, -tip], 'max': [end, tip, tip]}}]
    for i in (1, 2):
        box, faces[f'Bearing {i}'], edges[f'Bearing {i}'] = turned(profile(f'Bearing{i}Profile', n))
        bodies.append({'name': f'Bearing {i}', 'closed': True, 'bbox': box})
    return {'bodies': bodies}, faces, edges


def failed(code, reply=None, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *(reply or built(code))).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_table_cell(self):
        columns = {'teeth': TEETH, 'Dp': PITCH, 'Do': OUTSIDE, 'H': HUB, 'L': LENGTH}
        for no in TEETH:
            rows = [r for r in cat.SIZES.values() if r['no'] == no]
            for column, printed in columns.items():
                self.assertEqual([float(r[column]) for r in rows], [float(v) for v in printed[no].split()], (no, column))
            self.assertEqual([r['bearing'] for r in rows], [('B' if len(no) == 4 else '') + b + 'ZZ' for b in BEARING[no].split()])
            for r, bearing in zip(rows, BEARING[no].split()):
                self.assertEqual(' '.join(r[c] for c in ('d', 'Dh', 'D1', 'b')), SIZE[bearing], r['key'])
                self.assertEqual((float(r['T']), r['page']), (WIDTH[no], '1528' if len(no) == 4 else '1527'))
        self.assertEqual({k for k, r in cat.SIZES.items() if r['groove'] == 'yes'}, GROOVED)
        self.assertEqual({k: float(r['roller_d']) for k, r in cat.ROLLERS.items()}, ROLLER)

    def test_the_pitch_circle_fits_the_chain(self):
        '''Dp = pitch / sin(180 degrees / teeth); on a double pitch sprocket the chain takes every second tooth.'''
        pitch = {'35': 9.525, '40': 12.7, '50': 15.875, '60': 19.05}
        for r in cat.SIZES.values():
            double = len(r['no']) == 4
            step = pitch[r['no'][-2:]] * (2 if double else 1)
            self.assertAlmostEqual(float(r['Dp']), step / math.sin(math.pi * (2 if double else 1) / int(r['teeth'])), delta=.03, msg=r['key'])

    def test_recipe_rows(self):
        names = {'teeth': 'teeth', 'bore_d': 'd', 'ref_d': 'Dp', 'tip_d': 'Do', 'mid_d': 'Dh', 'hub_d': 'H', 'total_l': 'L', 'tooth_w': 'T', 'seat_d': 'D1', 'bear_b': 'b'}
        self.assertEqual(ROWS, {key: {**{name: r[column] for name, column in names.items()}, 'roller_d': f"{ROLLER[r['no']]:g}"} for key, r in cat.SIZES.items()})

    def test_every_size_leaves_a_solid(self):
        '''The gaps stay outside the hub, a land is left on every tooth, and a wall is left around the bearings and between them.'''
        for key, r in cat.SIZES.items():
            v = {k: float(r[k]) for k in ('d', 'Dp', 'Do', 'Dh', 'H', 'L', 'T', 'D1', 'b')}
            roller = ROLLER[r['no']]
            self.assertGreater(v['Dp'] - roller, v['H'], key)
            self.assertTrue(v['d'] < v['Dh'] < v['D1'] < v['H'] < v['Dp'] < v['Do'] and 2 * v['b'] < v['L'] and v['T'] < v['L'], key)
            u, w = v['Dp'] / 2 - roller / 4, roller / 2 * math.cos(math.radians(30))
            t = -(u * math.cos(math.radians(30)) + w / 2) + math.sqrt((u * math.cos(math.radians(30)) + w / 2) ** 2 + (v['Do'] / 2) ** 2 - u * u - w * w)
            self.assertLess(math.atan2(w + t / 2, u + t * math.cos(math.radians(30))), math.pi / int(r['teeth']), key)


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), [], code)

    def test_every_wrong_value_fails(self):
        code = 'DRCBW40-15'
        n = parameters(code)
        for name in 'bore_d ref_d tip_d mid_d hub_d total_l tooth_w seat_d bear_b'.split():
            for by in (-.1, .1):
                self.assertNotEqual(failed(code, built(code, **{name: n[name] + by})), [], (name, by))
        for teeth in (14, 16):
            self.assertIn('number of teeth', failed(code, built(code, teeth=teeth)))

    def test_swapped_letters_fail(self):
        code = 'DRCBW50-20'
        letters = ('d', 'Dp', 'Do', 'Dh', 'H', 'L', 'T', 'D1', 'b')
        for i, a in enumerate(letters):
            for b in letters[i + 1:]:
                wrong, part = GEN.parse(code), GEN.parse(code)
                setattr(wrong, a, getattr(part, b))
                setattr(wrong, b, getattr(part, a))
                self.assertNotEqual(failed(code, part=wrong), [], (a, b))

    def test_the_mirror_image_fails(self):
        for code in ('DRCBW40-15', 'DRCBW2060-25'):
            long = parameters(code)['total_l']
            measurement, faces, edges = built(code)
            for body in measurement['bodies']:
                lo, hi = body['bbox']['min'], body['bbox']['max']
                lo[0], hi[0] = long - hi[0], long - lo[0]
            for edge in (e for es in edges.values() for e in es):
                for key in ('start', 'mid', 'end'):
                    edge[key][0] = long - edge[key][0]
            self.assertIn('H hub from the plate to the +X end', failed(code, (measurement, faces, edges)))

    def test_the_groove_is_a_gap_only_where_it_is_marked(self):
        for key in cat.SIZES:
            rows = checker.evaluate(GEN.parse(f'DRCBW{key}'), *built(f'DRCBW{key}')).rows
            self.assertEqual('groove on the hub' in [r[1] for r in rows if r[0] == 'GAP'], key in GROOVED, key)


class Readers(unittest.TestCase):
    def refused(self, code, message):
        self.assertEqual(python(code), (None, message))
        self.assertEqual(solidcraft(code), (None, message))

    def test_offered_codes(self):
        for code in CODES + list(offered()):
            self.assertEqual(python(code), (code, None))
            self.assertEqual(solidcraft(code), (code, None))

    def test_the_sample_codes_build_every_row(self):
        self.assertLess(len(CODES), 150)
        self.assertEqual({READER.parse(c)[0]['configuration'] for c in CODES}, set(ROWS))
        self.assertEqual({GEN.parse(c).type for c in CODES}, set(cat.TYPES))

    def test_refusals_of_codes_txt(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 8)
        for line in lines:
            code, reason = line[1:].split('  # ')
            with self.subTest(code=code):
                self.refused(code, reason)

    def test_small_letters_and_one_separator_after_the_type(self):
        code = CODES[0]
        typ = GEN.parse(code).type
        for loose in (code.lower(), f'{typ} {code[len(typ):]}', f'{typ}-{code[len(typ):]}'):
            self.assertEqual((python(loose), solidcraft(loose)), ((code, None),) * 2)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1527)
        letters = sorted(set(''.join(CODES))) + [' ', '.', '/']
        for _ in range(800):
            code = rng.choice(CODES)
            for _ in range(rng.randint(1, 2)):
                at = rng.randrange(len(code) + 1)
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice(letters) + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in CODES:
            reply = READER.parse(code)[0]
            again = READER.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['part_type'] + again['code'], code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in CODES:
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('drcbw-idler').items():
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
