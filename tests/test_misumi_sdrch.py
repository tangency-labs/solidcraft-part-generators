"""MISUMI small idlers: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.sdrch.small-idler'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/sdrch-idler'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['sdrch-idler']
RECIPE = json.loads((PKG / 'sdrch-idler.recipe.json').read_text())['commands']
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
    return float(eval(expression.replace(' mm', '').replace(' deg', '*pi/180'), {'__builtins__': {}, 'sqrt': math.sqrt, 'tan': math.tan, 'pi': math.pi}, names))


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


# 2019 US p.1528, typed from the page a second time, column by column: No.-D, then d, L, T, dh, H, S, bearing, D1, B.
KEYS = '35-30 35-40 35-50 40-40 40-50 40-60 50-50 50-60 50-70 60-60 60-70'.split()
BEARINGS = {'606ZZ': ('6', '13', '17', '6', 'RTWN17'), '6000ZZ': ('10', '22', '26', '8', 'RTWN26'), '6201ZZ': ('12', '26', '32', '10', 'RTWN32'),
            '6202ZZ': ('15', '29', '35', '11', 'RTWN35')}          # d, dh, D1, B, ring
BEARING = '606ZZ 6000ZZ 6201ZZ 6000ZZ 6201ZZ 6202ZZ 6000ZZ 6201ZZ 6202ZZ 6201ZZ 6202ZZ'.split()
LENGTH = '12 15 16 15 16 19 19 19 19 23 23'.split()
SIDE = '3 3.5 3 3.5 3 4 5.5 4.5 4 6.5 6'.split()
CHAIN = {'35': ('4.4', '2.2'), '40': ('7.5', '2.2'), '50': ('9', '2.7'), '60': ('11.8', '3.5')}          # T, H


def offered():
    return [f'SDRCH{key}' for key in KEYS]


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


def built(code, **change):
    '''What SolidCraft would measure on the profiles of the recipe with the reader's values, as far as the check reads it.'''
    n = parameters(code)
    n.update(change)
    bodies, faces, edges = [], {}, {}
    for sketch, name in (('IdlerProfile', 'Main'), ('BearingProfile', 'Bearing')):
        box, faces[name], edges[name] = turned(profile(sketch, n))
        bodies.append({'name': name, 'closed': True, 'bbox': box})
    return {'bodies': bodies}, faces, edges


def failed(code, reply=None, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *(reply or built(code))).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_table_cell(self):
        self.assertEqual(list(cat.SIZES), KEYS)
        for key, bearing, length, side in zip(KEYS, BEARING, LENGTH, SIDE):
            row, (no, outside) = cat.SIZES[key], key.split('-')
            self.assertEqual((row['no'], row['D'], row['L'], row['S'], row['bearing'], row['T'], row['H']), (no, outside, length, side, bearing, *CHAIN[no]))
            self.assertEqual((row['d'], row['dh'], row['D1'], row['B'], row['ring']), BEARINGS[bearing], key)

    def test_length_is_bearing_and_both_sides(self):
        for key, r in cat.SIZES.items():
            self.assertAlmostEqual(float(r['L']), float(r['B']) + 2 * float(r['S']), 9, key)

    def test_the_letters_nest(self):
        for key, r in cat.SIZES.items():
            v = {k: float(r[k]) for k in ('D', 'd', 'L', 'T', 'dh', 'H', 'D1')}
            self.assertTrue(v['d'] < v['dh'] < v['D1'] < v['D'] - 2 * v['H'] and v['T'] < v['L'], key)

    def test_recipe_rows(self):
        names = {'land_d': 'D', 'bore_d': 'd', 'total_l': 'L', 'land_t': 'T', 'open_d': 'dh', 'step_h': 'H', 'side_s': 'S', 'seat_d': 'D1', 'bear_b': 'B'}
        self.assertEqual(ROWS, {key: {name: r[column] for name, column in names.items()} for key, r in cat.SIZES.items()})


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), [], code)

    def test_every_wrong_value_fails(self):
        code = 'SDRCH40-60'
        n = parameters(code)
        for name in 'land_d bore_d total_l land_t open_d step_h side_s seat_d bear_b'.split():
            for by in (-.1, .1):
                self.assertNotEqual(failed(code, built(code, **{name: n[name] + by})), [], (name, by))

    def test_swapped_letters_fail(self):
        code = 'SDRCH50-60'
        letters = ('D', 'd', 'L', 'T', 'dh', 'H', 'S', 'D1', 'B')
        for i, a in enumerate(letters):
            for b in letters[i + 1:]:
                wrong, part = GEN.parse(code), GEN.parse(code)
                setattr(wrong, a, getattr(part, b))
                setattr(wrong, b, getattr(part, a))
                self.assertNotEqual(failed(code, part=wrong), [], (a, b))

    def test_the_mirror_image_fails(self):
        for code in CODES:
            long = parameters(code)['total_l']
            measurement, faces, edges = built(code)
            for body in measurement['bodies']:
                lo, hi = body['bbox']['min'], body['bbox']['max']
                lo[0], hi[0] = long - hi[0], long - lo[0]
            for edge in (e for es in edges.values() for e in es):
                for key in ('start', 'mid', 'end'):
                    edge[key][0] = long - edge[key][0]
            bad = failed(code, (measurement, faces, edges))
            self.assertIn('D1 bearing seat from the x = 0 end to S + B', bad)
            self.assertIn('dh opening from S + B to the +X end', bad)

    def test_unprinted_values_are_gaps(self):
        rows = checker.evaluate(GEN.parse('SDRCH40-60'), *built('SDRCH40-60')).rows
        self.assertEqual([r[1] for r in rows if r[0] == 'GAP'], ['middle of the land along L', 'retaining ring RTWN35 and its groove',
                                                                 'balls, cage, shields and edge radii of the bearing'])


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
        rng = random.Random(1528)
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
        for name, rows in GEN.module('tables').tables('sdrch-idler').items():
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
