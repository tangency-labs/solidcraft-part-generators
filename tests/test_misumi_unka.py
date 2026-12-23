"""MISUMI universal joints: the printed values, the check on the recipe's own shape, the two code readers."""
import copy
import dataclasses
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.unka.universal-joint'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/universal-joint'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['universal-joint']
RECIPE = json.loads((PKG / 'universal-joint.recipe.json').read_text())['commands']

# 2019 US p.1130, typed from the page a second time, one line for each letter.
NOS = '10 12 14 16 20'.split()
PRINTED = dict(d='10 12 14 16 20', D='19 23 26 30 36', L='42 52 59 74 87', LD='67.5 83 94.5 117.5 139',
               A='25.5 31 35.5 43.5 52', ell='21 26 29.5 37 43.5', C='12 15 17 22 25', E='6 7.5 8.5 11 12.5',
               b='3 4 5 5 6', t='1.4 1.8 2.3 2.3 2.8')
SCREWS = dict(zip(NOS, 'M5 M5 M6 M6 M6'.split()))
CODES = [t + n for t in ('UNKA', 'UNKW') for n in NOS]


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


def recipe_row(code):
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items() if k.startswith('param:')})
    values.update(reply['parameters'])
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    return {k: float(v) for k, v in values.items() if k != 'part_type'}, off


def built(code):
    """What SolidCraft measures, calculated from the recipe's own features with the row and parameters the reader gives."""
    numbers, off = recipe_row(code)
    space = dict(numbers, sqrt=math.sqrt)
    at = lambda v: float(eval(v, {'__builtins__': {}}, space)) if isinstance(v, str) else float(v)
    faces, threads, holes = [], [], {}
    low, high = [math.inf] * 3, [-math.inf] * 3
    live = [(c['command'], c['params']) for c in RECIPE
            if c['command'].startswith('solid.') and c['params']['name'] not in off]

    def grow(a, b):
        for i in range(3):
            low[i], high[i] = min(low[i], a[i]), max(high[i], b[i])

    def plane(axis, way, centroid):
        normal = [0.0, 0.0, 0.0]
        normal[axis] = way
        faces.append({'plane_normal': normal, 'centroid': centroid})

    for command, p in live:
        if command == 'solid.cylinder':
            axis = 'XYZ'.index(p['axis'])
            base = [at(v) for v in p['base']]
            radius, height = at(p['diameter']) / 2, at(p['height'])
            direction = [0.0, 0.0, 0.0]
            direction[axis] = 1.0
            faces.append({'cylinder': {'radius': radius, 'axis': direction, 'origin': base}})
            if p['operation'] == 'cut':
                holes[p['name']] = (axis, base, height)
                if p['name'] == 'LeftBore':
                    plane(0, -1.0, [base[0] + height, 0, 0])
                if p['name'] == 'RightBore':
                    plane(0, 1.0, [base[0], 0, 0])
            else:
                lo = [base[i] - (0 if i == axis else radius) for i in range(3)]
                grow(lo, [base[i] + (height if i == axis else radius) for i in range(3)])
        elif command == 'solid.box':
            corner = [at(v) for v in p['corner']]
            size = [at(p['length']), at(p['width']), at(p['height'])]
            far = [a + b for a, b in zip(corner, size)]
            if p['operation'] != 'cut':
                grow(corner, far)
                continue
            middle = [(a + b) / 2 for a, b in zip(corner, far)]
            side = 2 if abs(corner[2]) < 1e-9 else 1                # a keyway starts on the axis
            way = 1 if middle[side] > 0 else -1
            floor = far[side] if way > 0 else corner[side]
            plane(side, -way, [middle[0], *[floor if i == side else 0 for i in (1, 2)]])
            across = 3 - side
            for wall, value in ((-1, corner[across]), (1, far[across])):
                centroid = list(middle)
                centroid[across] = value
                plane(across, -wall, centroid)
        elif command == 'solid.thread':
            axis, base, height = holes['Hole' + p['name'][3:]]
            point = [at(v) for v in p['faces'][0]['point']]
            way = 1 if point[axis] > 0 else -1
            direction = [0.0, 0.0, 0.0]
            direction[axis] = 1.0
            origin = list(base)
            origin[axis] = 0.0
            ends = sorted((way * numbers['d'] / 2, way * numbers['D'] / 2))
            assert base[axis] - 1e-9 <= ends[0] and ends[1] <= base[axis] + height + 1e-9, (code, p['name'])
            threads.append({'designation': p['designation'], 'axis': direction, 'axis_point': origin,
                            'start': ends[0], 'end': ends[1]})
    return {'bodies': [{'name': 'Joint', 'closed': True, 'bbox': {'min': low, 'max': high}}]}, faces, threads


def failures(part, shape):
    return [r[1] for r in checker.evaluate(part, *shape).rows if not r[0]]


def mirrored(part, shape, axis):
    """The same joint with one coordinate turned over (x: end for end)."""
    measurement, faces, threads = copy.deepcopy(shape)
    shift = part.length if axis == 0 else 0.0
    box = measurement['bodies'][0]['bbox']
    box['min'][axis], box['max'][axis] = shift - box['max'][axis], shift - box['min'][axis]
    for face in faces:
        if 'centroid' in face:
            face['centroid'][axis] = shift - face['centroid'][axis]
            face['plane_normal'][axis] *= -1
        else:
            face['cylinder']['origin'][axis] = shift - face['cylinder']['origin'][axis]
    for thread in threads:
        if abs(thread['axis'][axis]) > .5:
            thread['start'], thread['end'] = -thread['end'], -thread['start']
        thread['axis_point'][axis] = shift - thread['axis_point'][axis] if thread['axis'][axis] < .5 else 0.0
    return measurement, faces, threads


class Data(unittest.TestCase):
    def test_every_letter_as_printed(self):
        for letter, line in PRINTED.items():
            for no, value in zip(NOS, line.split()):
                self.assertEqual(float(cat.SIZES[no][letter]), float(value), (letter, no))
        self.assertEqual({n: r['M'] for n, r in cat.SIZES.items()}, SCREWS)
        self.assertEqual([cat.COVER[n]['KC'] for n in NOS], '32 35 40 46 58'.split())

    def test_the_sums_the_rows_keep(self):
        for no in NOS:
            r = {k: float(cat.SIZES[no][k]) for k in PRINTED}
            self.assertEqual((r['L'], r['LD']), (2 * r['ell'], r['L'] + r['A']), no)


class Shape(unittest.TestCase):
    def test_every_code_passes(self):
        for code in CODES:
            self.assertEqual(failures(GEN.parse(code), built(code)), [], code)

    def test_wrong_values_fail(self):
        for code in ('UNKA10', 'UNKW20'):
            part, shape = GEN.parse(code), built(code)
            names = ['d', 'D', 'length', 'ell', 'C', 'E', 'b', 't'] + (['A'] if code.startswith('UNKW') else [])
            for name in names:
                wrong = dataclasses.replace(part, **{name: getattr(part, name) + 0.05})
                self.assertNotEqual(failures(wrong, shape), [], (code, name))
            self.assertNotEqual(failures(dataclasses.replace(part, M='M4'), shape), [], code)

    def test_swapped_letters_fail(self):
        for code in CODES:
            part, shape = GEN.parse(code), built(code)
            for a, b in (('d', 'D'), ('C', 'E'), ('C', 'ell'), ('b', 't'), ('ell', 'A')):
                if getattr(part, a) != getattr(part, b) and (b != 'A' or part.joints == 2):
                    wrong = dataclasses.replace(part, **{a: getattr(part, b), b: getattr(part, a)})
                    self.assertNotEqual(failures(wrong, shape), [], (code, a, b))

    def test_every_mirror_image_fails(self):
        for code in CODES:
            part, shape = GEN.parse(code), built(code)
            for axis in (0, 1, 2):
                self.assertNotEqual(failures(part, mirrored(part, shape, axis)), [], (code, axis))

    def test_single_is_not_double(self):
        for n in NOS:
            self.assertNotEqual(failures(GEN.parse('UNKA' + n), built('UNKW' + n)), [], n)
            self.assertNotEqual(failures(GEN.parse('UNKW' + n), built('UNKA' + n)), [], n)

    def test_the_keyways_are_as_drawn(self):
        for code, right in (('UNKA12', (1, -1)), ('UNKW12', (2, 1))):
            self.assertEqual([k[3] for k in checker.keyways(GEN.parse(code))], [(2, 1), right], code)
        self.assertAlmostEqual(GEN.parse('UNKA10').floor, math.sqrt(25 - 2.25) + 1.4)


class Note(unittest.TestCase):
    def test_the_stated_keyway_difference(self):
        """not_guaranteed states how much shallower the drawn corner reading is than t above the bore."""
        parts = [GEN.parse(code) for code in CODES]
        less = [p.d / 2 + p.t - p.floor for p in parts]
        self.assertEqual((round(min(less), 2), round(max(less), 2)), (0.23, 0.46))
        self.assertIn('0.23 to 0.46 mm deeper', (GEN.dir / 'generator.toml').read_text())


class Readers(unittest.TestCase):
    def test_codes_txt_reads_the_same(self):
        valid = []
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            code = line.split('#')[0].strip()
            if not code:
                continue
            bare = code.lstrip('!')
            self.assertEqual(python(bare), solidcraft(bare), bare)
            self.assertEqual(python(bare)[0] is None, code.startswith('!'), bare)
            if not code.startswith('!'):
                valid.append(code)
        self.assertEqual(valid, CODES)

    def test_both_readers_agree_on_near_codes(self):
        texts = [t + n for t in ('UNKA', 'UNKW', 'unkw', 'CSC') for n in
                 ['8', '010', '10', '11', '15', '20', '25', '100', '1000', '-12', ' 12', '_16', '16A', '12-KC']]
        for text in texts:
            self.assertEqual(python(text), solidcraft(text), text)

    def test_refusals_say_why(self):
        for code, text in (('CSC12', 'outside diameter KC (35 for d 12)'), ('CSC20', '(58 for d 20)'),
                           ('CSC15', 'd 15 is not listed for CSC'), ('UNKA15', 'listed: 10, 12, 14, 16, 20'),
                           ('UNKW010', 'did you mean UNKW10?'), ('UNKA16A', 'is not a MISUMI universal joints ordering code')):
            self.assertIn(text, python(code)[1], code)

    def test_static(self):
        self.assertEqual(recipe_static.check(PKG), [])


if __name__ == '__main__':
    unittest.main()
