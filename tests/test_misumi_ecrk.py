"""MISUMI electroconductive rubber feet: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.ecrk.rubber-foot'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/ecrk-foot'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['ecrk-foot']
RECIPE = json.loads((PKG / 'ecrk-foot.recipe.json').read_text())['commands']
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


def parameters(code, **change):
    """The numbers SolidCraft has after the reader: the defaults, then the row, then the reader's own values, then the expressions."""
    reply = READER.parse(code)[0]
    raw = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    for source in (ROWS[reply['configuration']], reply['parameters']):
        raw.update({k: v for k, v in source.items() if k in raw})
    names = {}
    for name, expression in raw.items():
        names[name] = change.get(name, value(expression, names))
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


# 2019 US p.1537, typed from the page a second time: H, h, D, D1, d, d1.
PRINTED = {'ECRKC15': '9 4 15 14 3 6', 'ECRKC20': '12 7 20 16 3 6', 'ECRKC30': '19 10 29 23 4 9', 'ECRKC3225': '25 13 32 27 5 14', 'ECRKC3520': '20 8 35 29 5 14',
           'ECRK10': '5 3 10 10 3 5', 'ECRK15': '8 5 15 14 3 6', 'ECRK16': '10 5 16 14 3 6', 'ECRK18': '11 7 18 15 4 7', 'ECRK20': '12 7 20 16 4 7',
           'ECRK24': '10 5 24 19 4 9', 'ECRK26': '15 10 26 20 4 10', 'ECRK30': '19 10 30 24 4 14', 'ECRK3225': '25 9 32 28 5 14', 'ECRK3617': '17 9 36 20 6 17'}
# Place of D1 from the narrow face and washer thickness, worked out from the drawn points: smaller of the scales of H and h, rounded down to 0.1.
SCALED = {'ECRKC15': '1.3 0', 'ECRKC20': '2.1 0', 'ECRKC30': '3.3 0', 'ECRKC3225': '4.3 0', 'ECRKC3520': '2.7 0',
          'ECRK10': '0 0', 'ECRK15': '1 0.6', 'ECRK16': '1 0.6', 'ECRK18': '1.4 0.8', 'ECRK20': '1.4 0.8', 'ECRK24': '1 0.6', 'ECRK26': '2 1.2', 'ECRK30': '2 1.2',
          'ECRK3225': '1.8 1.1'}
LETTERS = ('H', 'h', 'D', 'D1', 'd', 'd1')


def offered():
    return [code for code in PRINTED if code != 'ECRK3617']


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
    n = parameters(code, **change)
    box, faces, edges = turned(profile('FootProfile', n))              # the cone is listed as a flat face; the check reads no flats here
    return {'bodies': [{'name': 'Main', 'closed': True, 'bbox': box}]}, faces, edges


def failed(code, reply=None, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *(reply or built(code))).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_table_cell(self):
        self.assertEqual({k: ' '.join(r[c] for c in LETTERS) for k, r in cat.SIZES.items()}, PRINTED)

    def test_recipe_rows(self):
        names = ('high_h', 'deep_h', 'wide_d', 'narrow_d', 'hole_d', 'large_d')
        names += ('edge_x', 'washer_t')
        self.assertEqual(ROWS, {k: dict(zip(names, (PRINTED[k] + ' ' + SCALED[k]).split())) for k in offered()})

    def test_scaled_values(self):
        """D1 lies where the rounded edge starts, and h of ECRK 15 to 3225 ends at the far side of the washer."""
        drawn = {'ECRKC': (44.91, 23.64, 7.98, 0), 'ECRK': (18.20, 12.13, 2.54, 1.51)}
        for code in offered():
            p, (high, deep, edge, washer) = GEN.parse(code), drawn[GEN.parse(code).type]
            self.assertEqual(f'{p.edge_x:g} {p.washer_t:g}', SCALED[code], code)
            if code == 'ECRK10':
                continue
            for got, points in ((p.edge_x, edge), (p.washer_t, washer)):
                exact = points * min(p.H / high, p.h / deep)
                self.assertTrue(exact - .1 < got <= exact + 1e-9, (code, got, exact))

    def test_every_size_leaves_a_wall(self):
        for code in offered():
            p = GEN.parse(code)
            self.assertTrue(p.d < p.d1 < p.D1 <= p.D and p.h < p.H, code)
            self.assertGreater(parameters(code)['face_d'], p.d1 + 1, code)


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), [], code)

    def test_every_wrong_value_fails(self):
        for code in ('ECRKC3225', 'ECRK3225', 'ECRK10'):
            n = parameters(code)
            for name in 'high_h deep_h wide_d narrow_d hole_d large_d'.split() + ['edge_x', 'washer_t'] * (code != 'ECRK10'):
                for by in (-.1, .1):
                    self.assertNotEqual(failed(code, built(code, **{name: n[name] + by})), [], (code, name, by))

    def test_swapped_letters_fail(self):
        code = 'ECRKC3225'
        for i, a in enumerate(LETTERS):
            for b in LETTERS[i + 1:]:
                wrong, part = GEN.parse(code), GEN.parse(code)
                setattr(wrong, a, getattr(part, b))
                setattr(wrong, b, getattr(part, a))
                self.assertNotEqual(failed(code, part=wrong), [], (a, b))

    def test_the_mirror_image_fails(self):
        for code in CODES:
            high = parameters(code)['high_h']
            measurement, faces, edges = built(code)
            for edge in edges:
                for key in ('start', 'mid', 'end'):
                    edge[key][0] = high - edge[key][0]
            self.assertTrue([r for r in failed(code, (measurement, faces, edges)) if r.startswith('d1 large hole')], code)

    def test_unprinted_shapes_are_gaps(self):
        for code, insert in (('ECRKC15', ['place of D1 from the narrow face', 'rounded edge at the narrow end', 'collar']),
                             ('ECRK15', ['place of D1 from the narrow face', 'thickness of the washer inside h', 'rounded edge at the narrow end', 'washer'])):
            rows = checker.evaluate(GEN.parse(code), *built(code)).rows
            self.assertEqual([r[1] for r in rows if r[0] == 'GAP'], insert)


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
        rng = random.Random(1537)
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
        for name, rows in GEN.module('tables').tables('ecrk-foot').items():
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
