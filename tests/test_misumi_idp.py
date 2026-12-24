"""MISUMI idler pins: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.idp.idler-pin'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/idp-pin'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['idp-pin']
RECIPE = json.loads((PKG / 'idp-pin.recipe.json').read_text())['commands']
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


# 2019 US p.1526, typed from the page a second time.
BODIES = {'6000': '10 16 6.2 8', '6001': '12 16 8.2 8', '6201': '12 16 8.2 10', '6202': '15 20 10.5 11', '6203': '17 25 10.5 12', '6204': '20 25 14.5 14'}   # V, D, d, b
OVER = {'6000': ('3.8', '7.8', '11.8', '15.8'), '6001': ('3.8', '7.8', '11.8', '15.8'), '6201': ('4.8', '9.8', '14.8', '19.8'),
        '6202': ('5.3', '10.8', '16.3', '21.8'), '6203': ('5.8', '11.8', '17.8', '23.8'), '6204': ('6.8', '13.8', '20.8', '27.8')}       # L - A and F for S, for W
SHORTEST = {'6000S': {12: 30, 14: 35, 16: 35, 18: 40, 20: 40}, '6000W': {12: 40, 14: 40, 16: 45, 18: 45, 20: 50},
            '6001S': {14: 35, 16: 40, 18: 40, 20: 40, 22: 45}, '6001W': {14: 45, 16: 45, 18: 50, 20: 50, 22: 50},
            '6201S': {14: 35, 16: 40, 18: 40, 20: 45, 22: 45}, '6201W': {14: 45, 16: 50, 18: 50, 20: 55, 22: 55},
            '6202S': {16: 45, 18: 45, 20: 45, 22: 50, 24: 50}, '6202W': {16: 55, 18: 55, 20: 60, 22: 60, 24: 65},
            '6203S': {16: 45, 18: 45, 20: 50, 22: 50, 24: 50}, '6203W': {16: 55, 18: 60, 20: 60, 22: 60, 24: 65},
            '6204S': {20: 55, 22: 55, 24: 60, 26: 60, 28: 65, 30: 65}, '6204W': {20: 70, 22: 70, 24: 75, 26: 75, 28: 75, 30: 80}}


def offered():
    for pin, places in SHORTEST.items():
        for a, shortest in places.items():
            for b in (shortest, shortest + 5, shortest + 10):
                yield f'IDP{pin}-{a}-{b}'
                if pin.endswith('S'):
                    yield f'IDPS{pin}-{a}-{b}'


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
    '''What SolidCraft would measure on the profile of the recipe with the reader's values, as far as the check reads it.'''
    n = parameters(code)
    n.update(change)
    if 'total_l' not in change:
        n['total_l'] = n['dim_a'] + n['over_a']
    box, faces, edges = turned(profile('PinProfile', n))
    return {'bodies': [{'name': 'Main', 'closed': True, 'bbox': box}]}, faces, edges


def failed(code, reply=None, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *(reply or built(code))).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_table_cell(self):
        for bearing, body in BODIES.items():
            for kind, (over, seat) in (('S', OVER[bearing][:2]), ('W', OVER[bearing][2:])):
                row = cat.PINS[bearing + kind]
                self.assertEqual((' '.join(row[c] for c in ('V', 'D', 'd', 'b')), row['over_a'], row['F']), (body, over, seat), bearing + kind)
        found = {}
        for r in cat.LENGTHS.values():
            found.setdefault(r['pin'], {})[int(r['A'])] = int(r['B_min'])
            self.assertEqual((int(r['B_max']) - int(r['B_min']), r['B_step']), (10, '5'), r['key'])
        self.assertEqual(found, SHORTEST)

    def test_a_is_measured_from_the_middle_of_the_bearing(self):
        for key, r in cat.PINS.items():
            self.assertAlmostEqual(float(r['over_a']) - float(r['F']) + float(r['b']) / 2, 0, 9, key)
            self.assertAlmostEqual(float(r['F']), (2 if r['kind'] == 'W' else 1) * float(r['b']) - .2, 9, key)

    def test_the_number_of_codes_the_readme_states(self):
        codes = list(offered())
        self.assertEqual(len(codes), len(set(codes)))
        plain = [c for c in codes if not c.startswith('IDPS')]
        self.assertIn(f'That is {len(plain)} codes for IDP and {len(codes) - len(plain)} for IDPS', (GEN.dir / 'README.md').read_text())

    def test_recipe_rows(self):
        names = {'over_a': 'over_a', 'seat_f': 'F', 'seat_v': 'V', 'body_d': 'D', 'bore_d': 'd'}
        self.assertEqual(ROWS, {key: {name: r[column] for name, column in names.items()} for key, r in cat.PINS.items()})


class Selection(unittest.TestCase):
    def test_no_other_length_is_taken(self):
        '''Every A from 10 to 32 and every B from 25 to 95 of every pin: only the printed pairs are read, and both readers agree.'''
        good = set(offered())
        for pin in SHORTEST:
            for a in range(10, 33, 2):
                for b in range(25, 100, 5):
                    code = f'IDP{pin}-{a}-{b}'
                    self.assertEqual(python(code)[0] is not None, code in good, code)
                    self.assertEqual(solidcraft(code), python(code), code)

    def test_stainless_steel_only_for_one_bearing(self):
        for bearing in BODIES:
            a, b = next(iter(SHORTEST[f'{bearing}W'].items()))
            code = f'IDPS{bearing}W-{a}-{b}'
            want = (None, f'{code}: IDPS is offered as type S only (2019 US catalog p.1526); in carbon steel the type is IDP{bearing}W')
            self.assertEqual((python(code), solidcraft(code)), (want, want))

    def test_the_screw_length_is_stored_and_changes_no_size(self):
        short, long = (READER.parse(f'IDP6000S-16-{b}')[0] for b in (35, 45))
        self.assertEqual((short['properties']['screw'], long['properties']['screw']), ('M6 x 35', 'M6 x 45'))
        self.assertEqual(parameters('IDP6000S-16-35'), parameters('IDP6000S-16-45'))


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in offered():
            self.assertEqual(failed(code), [], code)

    def test_every_wrong_value_fails(self):
        for code in ('IDP6000S-16-35', 'IDP6204W-30-90'):
            n = parameters(code)
            for name in 'over_a seat_f seat_v body_d bore_d dim_a'.split():
                for by in (-.1, .1):
                    self.assertNotEqual(failed(code, built(code, **{name: n[name] + by})), [], (code, name, by))

    def test_one_bearing_and_two_are_told_apart(self):
        self.assertIn('V bearing seat from the x = 0 end to F', failed('IDP6000S-16-45', built('IDP6000W-16-45')))

    def test_swapped_letters_fail(self):
        code = 'IDP6202S-20-50'
        letters = ('A', 'L', 'F', 'V', 'D', 'd')
        for i, a in enumerate(letters):
            for b in letters[i + 1:]:
                wrong, part = GEN.parse(code), GEN.parse(code)
                if getattr(part, a) != getattr(part, b):
                    setattr(wrong, a, getattr(part, b))
                    setattr(wrong, b, getattr(part, a))
                    self.assertNotEqual(failed(code, part=wrong), [], (a, b))

    def test_the_mirror_image_fails(self):
        for code in CODES:
            long = parameters(code)['total_l']
            measurement, faces, edges = built(code)
            for edge in edges:
                for key in ('start', 'mid', 'end'):
                    edge[key][0] = long - edge[key][0]
            self.assertIn('V bearing seat from the x = 0 end to F', failed(code, (measurement, faces, edges)))

    def test_unprinted_values_are_gaps(self):
        rows = checker.evaluate(GEN.parse('IDP6000S-16-35'), *built('IDP6000S-16-35')).rows
        self.assertEqual([r[1] for r in rows if r[0] == 'GAP'], ['chamfers of the bore and the outer edges', 'screw M6 x 35, washers, spring washer and nut'])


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
        rng = random.Random(1526)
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
        for name, rows in GEN.module('tables').tables('idp-pin').items():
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
