"""MISUMI idler shafts: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.ws.idler-shaft'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/ws-shaft'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['ws-shaft']
RECIPE = json.loads((PKG / 'ws-shaft.recipe.json').read_text())['commands']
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


# 2019 US p.1429, typed from the page a second time: A, B, D, l1, M1, l2, M2, E, L.
PRINTED = {'010S': '8.5 10 10 17 10 12 8 14 47.5', '112S': '9.5 12 12 20 10 14 10 14 55.5', '116S': '9.5 16 12 20 10 14 10 14 59.5',
           '122S': '9.5 22 12 20 10 14 10 14 65.5', '216S': '10.5 16 15 20 10 14 10 17 60.5', '222S': '10.5 22 15 20 10 14 10 17 66.5'}


def offered():
    return ['WS' + size for size in PRINTED]


def built(code, **change):
    '''What SolidCraft would measure on the features of the recipe with the reader's values, as far as the check reads it.'''
    n = parameters(code)
    n.update(change)
    off = suppressed(n)
    faces, edges, threads, span = [], [], [], {}
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.cylinder'):
        low, radius = value(p['base'][0], n), value(p['diameter'], n) / 2
        span[p['name']] = low, low + value(p['height'], n)
        faces.append(wall((sum(span[p['name']]) / 2, 0, 0), radius, 0))
        edges += [circle((x, 0, 0), radius, 0) for x in span[p['name']]]
    at = next(i for i, c in enumerate(RECIPE) if c['command'] == 'sketch.create')
    start = value(RECIPE[at]['params']['plane']['origin'][0], n)
    end = start + value(next(c['params']['distance'] for c in RECIPE if c['command'] == 'solid.extrude'), n)
    points = [[value(v, n) for v in p] for p in RECIPE[at + 1]['params']['points']]
    for (y0, z0), (y1, z1) in zip(points, points[1:] + points[:1]):             # counterclockwise: the outside is on the right
        run = math.hypot(y1 - y0, z1 - z0)
        faces.append(flat(((start + end) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (0, (z1 - z0) / run, -(y1 - y0) / run)))
    long = span['RightStud'][1]
    faces += [flat((x, 0, 0), (side, 0, 0)) for x, side in ((0, -1), (start, -1), (end, 1), (long, 1))]
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.thread' and c['params']['name'] not in off):
        side = math.copysign(1, -p['from'][0])                                  # the thread runs away from the point `from`
        threads.append({'designation': p['designation'], 'axis': [side, 0, 0], 'axis_point': [0 if side > 0 else long, 0, 0], 'start': 0.0, 'end': value(p['length'], n)})
    corner = max(z for _, z in points)
    across = max(y for y, _ in points)
    return {'bodies': [{'closed': True, 'bbox': {'min': [0, -across, -corner], 'max': [long, across, corner]}}]}, faces, edges, threads


def failed(code, reply=None, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *(reply or built(code))).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_table_cell(self):
        columns = ('A', 'B', 'D', 'l1', 'M1', 'l2', 'M2', 'E', 'L')
        self.assertEqual({k: ' '.join(r[c] for c in columns) for k, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual({(r[f'M{i}'], r[f'P{i}']) for r in cat.SIZES.values() for i in (1, 2)}, {('8', '1.25'), ('10', '1.5')})
        self.assertEqual(cat.DRAWING, {'D_upper': -.03, 'D_lower': -.06})

    def test_the_lengths_add_up(self):
        for key, r in cat.SIZES.items():
            self.assertAlmostEqual(float(r['L']), sum(float(r[c]) for c in ('l2', 'A', 'B', 'l1')), 9, key)

    def test_recipe_rows(self):
        names = ('seat_a', 'hex_b', 'seat_d', 'right_l', 'right_m', 'left_l', 'left_m', 'hex_e')
        self.assertEqual(ROWS, {k: dict(zip(names, v.split())) for k, v in PRINTED.items()})


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), [], code)

    def test_every_wrong_value_fails(self):
        for code in CODES:
            n = parameters(code)
            for name in 'seat_a hex_b seat_d right_l left_l hex_e'.split():
                for by in (-.1, .1):
                    self.assertNotEqual(failed(code, built(code, **{name: n[name] + by})), [], (code, name, by))
        self.assertIn('M2 on l2: thread', failed('WS010S', built('WS010S', left_m=10)))
        self.assertIn('D bearing seat, A long after l2, within -0.03 / -0.06', failed('WS116S', built('WS116S', seat_low=0)))

    def test_swapped_letters_fail(self):
        for code, letters in (('WS222S', ('A', 'B', 'D', 'l1', 'l2', 'E', 'L')), ('WS010S', ('M1', 'M2'))):
            for i, a in enumerate(letters):
                for b in letters[i + 1:]:
                    wrong, part = GEN.parse(code), GEN.parse(code)
                    setattr(wrong, a, getattr(part, b))
                    setattr(wrong, b, getattr(part, a))
                    self.assertNotEqual(failed(code, part=wrong), [], (a, b))

    def test_the_mirror_image_and_a_turned_hexagon_fail(self):
        for code in CODES:
            long = GEN.parse(code).L
            measurement, faces, edges, threads = built(code)
            for face in faces:
                face['centroid'][0] = long - face['centroid'][0]
                if 'plane_normal' in face:
                    face['plane_normal'][0] *= -1
            for edge in edges:
                for key in ('start', 'mid', 'end'):
                    edge[key][0] = long - edge[key][0]
            for thread in threads:
                thread['axis_point'][0] = long - thread['axis_point'][0]
                thread['axis'][0] *= -1
            self.assertNotEqual(failed(code, (measurement, faces, edges, threads)), [], code)
            measurement, faces, edges, threads = built(code)
            for face in faces:
                for vector in ('centroid', 'plane_normal'):
                    if vector in face:
                        face[vector][1], face[vector][2] = -face[vector][2], face[vector][1]
            self.assertIn('hexagon: directions of the flats, degrees from +Y', failed(code, (measurement, faces, edges, threads)))


class Threads(unittest.TestCase):
    def test_each_thread_is_added_on_a_row_of_its_own_size(self):
        names, seen = {}, []
        for command in RECIPE:
            kind, p = command['command'], command['params']
            if kind == 'parameters.add' and p['unit'] != 'text':
                names[p['name']] = float(p['expression'])
            elif kind == 'parameters.change':
                self.assertIn(p['changes'], list(ROWS.values()))
                names.update({k: float(v) for k, v in p['changes'].items()})
            elif kind == 'solid.thread':
                left = p['name'].startswith('Left')
                (x, y, z), far = p['faces'][0]['point'], p['from']
                start = 0 if left else names['left_l'] + names['seat_a'] + names['hex_b']
                self.assertTrue(start < x < start + names['left_l' if left else 'right_l'])
                size = names['left_m' if left else 'right_m']
                self.assertEqual((y, z, far[1:], p['designation']), (size / 2, 0, [size / 2, 0], f'M{size:g}'))
                self.assertEqual(far[0], -1000 if left else 1000)
                seen.append(p['name'])
        self.assertEqual(sorted(seen), ['LeftM10', 'LeftM8', 'RightM10'])
        self.assertEqual({k: f'{v:g}' for k, v in names.items() if k in ROWS['116S']}, ROWS['116S'])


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
        rng = random.Random(1429)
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
        for name, rows in GEN.module('tables').tables('ws-shaft').items():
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
