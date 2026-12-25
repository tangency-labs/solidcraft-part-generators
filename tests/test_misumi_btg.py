"""MISUMI timing belt guides: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.btg.belt-guide'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/btg-guide'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['btg-guide']
RECIPE = json.loads((PKG / 'btg-guide.recipe.json').read_text())['commands']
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
    return float(eval(expression.replace(' mm', ''), {'__builtins__': {}, 'sqrt': math.sqrt, 'tan': math.tan, 'pi': math.pi}, names))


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
    assert condition['operator'] == 'eq'
    return names[condition['parameter']] == float(condition['expression'])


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


# 2019 US p.1446, typed from the page a second time: nominal, A, B, C, D, E.
PRINTED = '''100 12 8.6 20 10 1.4 | 150 17 8.6 23 10 1.4 | 150A 17 9 23 12 3 | 200 22 8.6 30 10 1.4 | 200A 22 9 30 12 3
250 27 9 35 12 3 | 250B 27 8.6 35 10 1.4 | 300 32 9 42 12 3 | 400 43 9 53 12 3 | 500 53 9 63 12 3'''
SCREWS = {'4': (4.5, 8, 5), '5': (5.5, 9.5, 6), '6': (6.5, 11, 7)}


def typed():
    return [row.split() for line in PRINTED.splitlines() for row in line.split('|')]


def offered():
    for nominal, *_ in typed():
        for length in (200, 210, 1790, 1800):
            yield f'BTG{nominal}-{length}'
            if nominal != '100':
                for screw in SCREWS:
                    yield f'BTGZ{nominal}-{length}-P50-H4-K{screw}'


def built(code, **change):
    '''What SolidCraft would measure on the features of the recipe with the reader's values, as far as the check reads it.'''
    n = parameters(code)
    n.update(change)
    n['first_x'] = change.get('first_x', value(next(c['params']['expression'] for c in RECIPE if c['params'].get('name') == 'first_x'), n))
    points = [[value(v, n) for v in p] for p in next(c['params']['points'] for c in RECIPE if c['command'] == 'sketch.line')]
    length = value(next(c['params']['distance'] for c in RECIPE if c['command'] == 'solid.extrude'), n)
    faces, edges = [], []
    for (y0, z0), (y1, z1) in zip(points, points[1:] + points[:1]):             # counterclockwise: the outside is on the right
        run = math.hypot(y1 - y0, z1 - z0)
        faces.append(flat((length / 2, (y0 + y1) / 2, (z0 + z1) / 2), (0, (z1 - z0) / run, -(y1 - y0) / run)))
    if 'Through' not in suppressed(n):
        floor = points[4][1]
        for i in range(int(n['hole_count'])):
            x = n['first_x'] + i * n['hole_pitch']
            step = floor - n['cb_h']
            for radius, low, high in ((n['hole_d'] / 2, 0.0, step), (n['cb_d'] / 2, step, floor)):
                faces.append(wall((x, 0, (low + high) / 2), radius, 2))
                edges += [circle((x, 0, low), radius, 2), circle((x, 0, high), radius, 2)]
    ys, zs = [p[0] for p in points], [p[1] for p in points]
    return {'bodies': [{'closed': True, 'bbox': {'min': [0, min(ys), min(zs)], 'max': [length, max(ys), max(zs)]}}]}, faces, edges


def failed(code, reply=None, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *(reply or built(code))).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_table_cell(self):
        self.assertEqual([[r['key']] + [r[c] for c in 'ABCDE'] for r in cat.SIZES.values()], typed())
        self.assertEqual({k: (float(r['d']), float(r['d1']), float(r['h'])) for k, r in cat.SCREWS.items()}, SCREWS)
        self.assertEqual({k: (r['low'], r['high'], r['step']) for k, r in cat.RANGES.items()},
                         {'L': ('200', '1800', '10'), 'P': ('50', '500', '5'), 'H': ('2', '10', '1')})

    def test_height_is_floor_and_depth(self):
        for r in cat.SIZES.values():
            self.assertAlmostEqual(float(r['D']), float(r['B']) + float(r['E']), 9, r['key'])

    def test_recipe_rows(self):
        self.assertEqual(ROWS, {n: {'chan_a': a, 'floor_b': b, 'wide_c': c, 'high_d': d} for n, a, b, c, d, _ in typed()})


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), [], code)

    def test_every_wrong_value_fails(self):
        code = 'BTGZ200A-1200-P160-H8-K5'
        n = parameters(code)
        for name in 'chan_a floor_b wide_c high_d bar_l hole_pitch hole_d cb_d cb_h first_x'.split():
            for by in (-.1, .1):
                self.assertNotEqual(failed(code, built(code, **{name: n[name] + by})), [], (name, by))
        self.assertNotEqual(failed(code, built(code, hole_count=7)), [])
        self.assertNotEqual(failed(code, built(code, drilled=0)), [])
        self.assertNotEqual(failed('BTG200A-1200', built(code)), [])

    def test_swapped_letters_fail(self):
        code = 'BTGZ200A-1200-P160-H8-K5'
        for a, b in (('A', 'C'), ('B', 'D'), ('B', 'E'), ('D', 'E'), ('C', 'D'), ('d', 'd1'), ('d', 'h'), ('d1', 'h')):
            wrong, part = GEN.parse(code), GEN.parse(code)
            setattr(wrong, a, getattr(part, b))
            setattr(wrong, b, getattr(part, a))
            self.assertNotEqual(failed(code, part=wrong), [], (a, b))

    def test_the_channel_and_the_counterbores_are_on_one_side(self):
        # Turned over, the channel opens toward -Z. With the counterbores alone turned over, they start at the back.
        code = 'BTGZ200A-1200-P160-H8-K5'
        high = parameters(code)['high_d']
        measurement, faces, edges = built(code)
        turned = json.loads(json.dumps(faces))
        for face in turned:
            face['centroid'][2] = high - face['centroid'][2]
            if 'plane_normal' in face:
                face['plane_normal'][2] *= -1
        rings = json.loads(json.dumps(edges))
        for edge in rings:
            for key in ('start', 'mid', 'end'):
                edge[key][2] = 9 - edge[key][2]                                 # floor and back change places
        bad = failed(code, (measurement, turned, edges))
        self.assertIn('lip faces on both sides at D', bad)
        self.assertIn('B channel floor above the back', bad)
        self.assertIn('hole 1: d1, h deep from the channel floor', failed(code, (measurement, faces, rings)))

    def test_the_lead_in_is_a_gap(self):
        rows = checker.evaluate(GEN.parse('BTG150-300'), *built('BTG150-300')).rows
        self.assertEqual([r[1] for r in rows if r[0] == 'GAP'], ['lead-in slope at both ends of the channel floor'])

    def test_every_hole_leaves_the_printed_wall(self):
        for nominal, a, *_ in typed():
            for d, d1, h in SCREWS.values():
                if nominal != '100':
                    self.assertGreaterEqual(float(a), d1 + 6)
                    self.assertGreater(float(cat.SIZES[nominal]['B']), h)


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
        rng = random.Random(1446)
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
        for name, rows in GEN.module('tables').tables('btg-guide').items():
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
