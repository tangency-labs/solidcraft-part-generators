"""MISUMI motor joint units: the printed values, the check on the recipe's own shape, the two code readers."""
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

ID = 'misumi.bjs.motor-joint'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/motor-joint'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['motor-joint']
RECIPE = json.loads((PKG / 'motor-joint.recipe.json').read_text())['commands']

# 2019 US p.811, typed from the page a second time, one line for each letter.
NOS = '8A 8B 10A 10B 12A 12B 12C 15A 20A 20B'.split()
PRINTED = dict(
    d='8 8 10 10 12 12 12 15 20 20', B1='67 67 74 74 74 74 84 97 117 127', B2='9 9 13 13 13 13 13 15 22 22',
    D1='30 30 30 30 30 30 50 50 50 70', D2='28 28 34 34 36 36 36 40 57 57', D3='11.5 11.5 14 14 15 15 15 20 25 25',
    E='21 21 25 25 25 25 31 31 35 41', F='64 64 70 70 72 72 98 98 116 128', H1='41 41 46 46 47 47 62 61 70 82',
    H2='19 19 23 23 23 23 26 26 30 36', J='43 43 46 46 46 46 56 63 69 79', K='40 40 42 42 44 44 62 62 70 82',
    L='10 10 10 10 10 10 13 13 20 20', N='12 12 14 14 14 14 14 17 24 24', Q='12 12 14 14 14 14 18 18 23 23',
    S='6 6 7 7 7 7 9 9 11 11', T1='47 47 54 54 54 54 58 71 77 87', T2='52 52 56 56 58 58 80 80 94 106',
    W1='40 40 42 42 44 44 62 62 70 82', W2='35 35 42 42 44 44 44 52 68 68', X1='5 5 8 8 8 8 8 8 14 14',
    X2='14 14 16 16 16 16 16 18 28 28', Y1='5.5 5.5 5.5 5.5 5.5 5.5 5.5 10 11 11', Y2='6.5 6.5 8 8 8 8 8 10 13 13',
    PCD='45 46 45 46 45 46 70 70 70 90', d1='5.5 5.5 6.5 6.5 6.5 6.5 8.5 8.5 10.5 10.5')
SCREWS = dict(zip(NOS, 'M3:8 M4:10 M3:8 M4:10 M3:8 M4:10 M5:through M5:13 M5:13 M6:15'.split()))
BJSM = '10B 12B 12C 15A 20A 20B'.split()
CODES = ['BJS' + n for n in NOS] + ['BJSM' + n for n in BJSM]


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
    numbers = {k: float(v) for k, v in values.items() if k not in ('part_type', 'size_no')}
    return numbers, off


def built(code):
    """What SolidCraft measures, calculated from the recipe's own features with the row and parameters the reader gives."""
    numbers, off = recipe_row(code)
    space = dict(numbers, sqrt=math.sqrt)
    at = lambda v: float(eval(v, {'__builtins__': {}}, space)) if isinstance(v, str) else float(v)
    features = {c['params']['name']: c['params'] for c in RECIPE if 'name' in c['params'] and c['command'].startswith('solid.')
                and c['params']['name'] not in off}
    n, b1 = numbers['dim_N'], numbers['B1']
    faces = {'Bracket': [], 'Support unit': []}
    edges = {'Bracket': [], 'Support unit': []}

    def circle(body, axis, where, centre, radius):
        others = [i for i in range(3) if i != axis]
        found = []
        for angle in (0, math.pi / 2, math.pi):
            p = [0.0, 0.0, 0.0]
            p[axis] = where
            p[others[0]] = centre[0] + radius * math.cos(angle)
            p[others[1]] = centre[1] + radius * math.sin(angle)
            found.append(p)
        edges[body].append(dict(zip(('start', 'mid', 'end'), found)))

    def line(body, along, centre, a, b):
        others = [i for i in range(3) if i != along]
        ends = []
        for where in (a, b):
            p = [0.0, 0.0, 0.0]
            p[along], p[others[0]], p[others[1]] = where, centre[0], centre[1]
            ends.append(p)
        edges[body].append({'start': ends[0], 'end': ends[1]})

    def plane(body, axis, way, centroid):
        normal = [0.0, 0.0, 0.0]
        normal[axis] = way
        faces[body].append({'plane_normal': normal, 'centroid': centroid})

    def cylinder(body, axis, radius, origin):
        direction = [0.0, 0.0, 0.0]
        direction[axis] = 1.0
        faces[body].append({'cylinder': {'radius': radius, 'axis': direction, 'origin': origin}})

    # the sketched solids
    low, high = [math.inf] * 3, [-math.inf] * 3
    sketch = None
    for command in RECIPE:
        kind, p = command['command'], command['params']
        if kind == 'sketch.create':
            sketch = (p['plane'], at(p['offset']))
        if kind == 'sketch.line':
            plane_name, offset = sketch
            outline = [[at(u), at(v)] for u, v in p['points']]
            extrude = next(x['params'] for x in RECIPE[RECIPE.index(command):] if x['command'] == 'solid.extrude')
            deep = at(extrude['distance'])
            for u, v in outline:
                corners = [(u, v, offset), (u, v, offset + deep)] if plane_name == 'XY' else [(offset, u, v), (offset + deep, u, v)]
                for corner in corners:
                    low = [min(a, b) for a, b in zip(low, corner)]
                    high = [max(a, b) for a, b in zip(high, corner)]
                if plane_name == 'XY':
                    line('Bracket', 2, (u, v), offset, offset + deep)
                else:
                    line('Bracket', 0, (u, v), offset, offset + deep)
    deck = -numbers['E'] + at(features['BasePlate']['distance'])
    for side in (-1, 1):
        plane('Bracket', 2, 1.0, [b1 / 2, side * (numbers['F'] + numbers['K']) / 4, deck])
    # the window
    along, across = features['WindowAlong'], features['WindowAcross']
    y = at(along['corner'][1])
    for side, where in ((-1, y), (1, y + at(along['width']))):
        plane('Bracket', 1, -side, [b1 / 2, where, 0])
    x = at(across['corner'][0])
    plane('Bracket', 0, 1.0, [x, 0, 0])
    plane('Bracket', 0, -1.0, [x + at(across['length']), 0, 0])
    walls = [(0.0, n), (b1 - n, b1)]
    threads = []
    for name, p in features.items():
        if name.startswith(('WindowCorner', 'MountHole')):
            centre = (at(p['base'][0]), at(p['base'][1]))
            radius = at(p['diameter']) / 2
            cylinder('Bracket', 2, radius, [centre[0], centre[1], 0])
            if name.startswith('MountHole'):
                circle('Bracket', 2, -numbers['E'], centre, radius)
                circle('Bracket', 2, deck, centre, radius)

    def clip(p, wall):
        a = at(p['base'][0])
        return max(a, wall[0]), min(a + at(p['height']), wall[1])

    a, b = clip(features['SupportBore'], walls[0])
    for where in (a, b):
        circle('Bracket', 0, where, (0, 0), at(features['SupportBore']['diameter']) / 2)
    a, b = clip(features['PilotBore'], walls[1])
    d1 = at(features['PilotBore']['diameter']) / 2
    for name in ('PilotChamferOuter', 'PilotChamferInner'):
        if name in features:
            cone = features[name]
            x, deep = at(cone['base'][0]), at(cone['height'])
            r0, r1 = at(cone['diameter']) / 2, at(cone['top_diameter']) / 2
            circle('Bracket', 0, x, (0, 0), r0)
            circle('Bracket', 0, x + deep, (0, 0), r1)
            a, b = (a, min(b, x)) if name.endswith('Outer') else (max(a, x + deep), b)
    if 'Counterbore' in features:
        start, end = clip(features['Counterbore'], walls[1])
        for where in (start, end):
            circle('Bracket', 0, where, (0, 0), at(features['Counterbore']['diameter']) / 2)
        a = end
    for where in (a, b):
        circle('Bracket', 0, where, (0, 0), d1)
    for command in RECIPE:
        p = command['params']
        if command['command'] == 'solid.thread' and p['name'] not in off:
            hole = features['Hole' + p['name'][3:]]
            y, z = at(hole['base'][1]), at(hole['base'][2])
            start = b1 - n if p['extent'] == 'full' else b1 - at(p['length'])
            assert at(hole['base'][0]) <= start + 1e-9 and at(hole['base'][0]) + at(hole['height']) >= b1
            radius = at(hole['diameter']) / 2
            if p['extent'] == 'full' and z < numbers['H2'] - numbers['E']:    # in the base, where the window has round corners
                corner = features['WindowCorner3']
                x0, y0, turn = at(corner['base'][0]), abs(at(corner['base'][1])), at(corner['diameter']) / 2
                if abs(y) + radius > y0:
                    start = min(start, x0 + math.sqrt(turn ** 2 - (abs(y) + radius - y0) ** 2))
            threads.append({'designation': p['designation'], 'axis': [1, 0, 0], 'axis_point': [0, y, z], 'start': start, 'end': b1,
                            'radius': radius})
    # the support unit
    flange, spigot = features['UnitFlange'], features['UnitSpigot']
    ulow = [at(v) for v in flange['corner']]
    uhigh = [ulow[0] + at(flange['length']), ulow[1] + at(flange['width']), ulow[2] + at(flange['height'])]
    uhigh[0] = max(uhigh[0], at(spigot['base'][0]) + at(spigot['height']))
    circle('Support unit', 0, uhigh[0], (0, 0), at(spigot['diameter']) / 2)
    for name in ('UnitOuterBore', 'UnitBearingBore', 'UnitInnerBore'):
        p = features[name]
        a, b = clip(p, (ulow[0], uhigh[0]))
        for where in (a, b):
            circle('Support unit', 0, where, (0, 0), at(p['diameter']) / 2)
    bodies = [{'name': 'Bracket', 'closed': True, 'bbox': {'min': low, 'max': high}},
              {'name': 'Support unit', 'closed': True, 'bbox': {'min': ulow, 'max': uhigh}}]
    return {'bodies': bodies}, faces, edges, threads


def failures(part, shape):
    return [r[1] for r in checker.evaluate(part, *shape).rows if not r[0]]


def mirrored(shape):
    """The same unit turned end for end."""
    measurement, faces, edges, threads = copy.deepcopy(shape)
    for body in measurement['bodies']:
        box = body['bbox']
        box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
    for group in faces.values():
        for face in group:
            if 'centroid' in face:
                face['centroid'][0] *= -1
                face['plane_normal'][0] *= -1
            else:
                face['cylinder']['origin'][0] *= -1
    for group in edges.values():
        for edge in group:
            for point in edge.values():
                point[0] *= -1
    for thread in threads:
        thread['start'], thread['end'] = -thread['end'], -thread['start']
    return measurement, faces, edges, threads


class Data(unittest.TestCase):
    def test_every_letter_as_printed(self):
        for letter, line in PRINTED.items():
            for no, value in zip(NOS, line.split()):
                self.assertEqual(float(cat.SIZES[no][letter]), float(value), (letter, no))
        for no, screw in SCREWS.items():
            self.assertEqual(f"{cat.SIZES[no]['M2']}:{cat.SIZES[no]['depth']}", screw, no)

    def test_which_type_sells_which(self):
        self.assertEqual(cat.listed('BJS'), NOS)
        self.assertEqual(cat.listed('BJSM'), BJSM)

    def test_the_sums_the_rows_keep(self):
        for no in NOS:
            r = {k: float(cat.SIZES[no][k]) for k in PRINTED}
            self.assertEqual((r['J'], r['F'], r['F'], r['B1']),
                             (r['B1'] - 2 * r['N'], r['K'] + 2 * r['Q'], r['T2'] + 2 * r['S'], r['T1'] + 2 * r['L']), no)
            self.assertEqual(r['W1'], r['K'], no)


class Shape(unittest.TestCase):
    def test_a_hole_that_opens_on_a_window_corner_still_goes_through(self):
        # SolidCraft's starts for BJS12C: the two holes under the deck open 0.073 before the face, on the R5 corners
        measurement, faces, edges, threads = built('BJS12C')
        for thread in threads:
            thread['start'] = 70.0 if thread['axis_point'][2] > 0 else 69.9276
        self.assertEqual(failures(GEN.parse('BJS12C'), (measurement, faces, edges, threads)), [])
        for short in (0, 2):        # a hole that stops in the wall is still found, above the deck and under it
            stopped = copy.deepcopy(threads)
            stopped[short]['start'] = 70.5
            self.assertEqual(len(failures(GEN.parse('BJS12C'), (measurement, faces, edges, stopped))), 1)

    def test_every_code_passes(self):
        for code in CODES:
            self.assertEqual(failures(GEN.parse(code), built(code)), [], code)

    def test_wrong_values_fail(self):
        for code in ('BJS8A', 'BJSM20A'):
            part, shape = GEN.parse(code), built(code)
            for name in ('d', 'B1', 'B2', 'D1', 'D2', 'D3', 'E', 'F', 'H1', 'H2', 'J', 'K', 'L', 'N', 'T1', 'T2', 'W1', 'W2',
                         'X1', 'X2', 'PCD', 'd1', 'depth'):
                wrong = dataclasses.replace(part, **{name: getattr(part, name) + 0.05})
                self.assertNotEqual(failures(wrong, shape), [], (code, name))

    def test_swapped_letters_fail(self):
        for code in ('BJS12C', 'BJS20B'):
            part, shape = GEN.parse(code), built(code)
            for a, b in (('D1', 'D2'), ('W1', 'W2'), ('H1', 'F'), ('H2', 'E'), ('T1', 'T2'), ('X1', 'X2'), ('J', 'K'), ('B2', 'N')):
                if getattr(part, a) != getattr(part, b):
                    wrong = dataclasses.replace(part, **{a: getattr(part, b), b: getattr(part, a)})
                    self.assertNotEqual(failures(wrong, shape), [], (code, a, b))

    def test_the_mirror_image_fails(self):
        for code in CODES:
            self.assertNotEqual(failures(GEN.parse(code), mirrored(built(code))), [], code)

    def test_the_counterbore_is_on_no_20a_only(self):
        for code in CODES:
            self.assertEqual('Counterbore' not in recipe_row(code)[1], code.endswith('20A'), code)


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
        texts = [t + n for t in ('BJS', 'BJSM', 'bjs', 'BJSN') for n in
                 ['8', '08A', '8a', '8C', '10', '12', '12C', '15B', '20', '20B', '25A', '100A', '-8A', ' 8A', '-M10B',
                  '8AB', 'M10B', '12-C']]
        for text in texts:
            self.assertEqual(python(text), solidcraft(text), text)

    def test_refusals_say_why(self):
        for code, text in (('BJS15B', 'W1 70'), ('BJSM15B', 'D1 70'), ('BJSM8A', 'sold as BJS only; the same dimensions: BJS8A'),
                           ('BJSM12A', 'BJS12A'), ('BJS8', 'did you mean BJS8A or BJS8B?'), ('BJS-M10B', 'did you mean BJSM10B?'), ('BJS08A', 'did you mean BJS8A?'),
                           ('BJS25A', 'No. 25A is not listed'), ('BJSM6A', 'listed: 10B, 12B')):
            self.assertIn(text, python(code)[1], code)

    def test_one_separator_after_the_type(self):
        for text in ('BJS-8A', 'bjsm 10b', 'BJS_20A'):
            self.assertEqual(python(text), solidcraft(text), text)
            self.assertIsNotNone(python(text)[0], text)

    def test_properties(self):
        for code, surface in (('BJS10B', 'black oxide'), ('BJSM10B', 'electroless nickel plating')):
            props = READER.parse(code)[0]['properties']
            self.assertIn(surface, props['surface'])
            self.assertEqual(props['motor_thread'], 'M4')

    def test_static(self):
        self.assertEqual(recipe_static.check(PKG), [])


if __name__ == '__main__':
    unittest.main()
