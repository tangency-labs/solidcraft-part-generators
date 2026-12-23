"""MISUMI ball screw nut brackets: the printed values, the check on the recipe's own shape, the two code readers."""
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

ID = 'misumi.bnf.nut-bracket'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/nut-bracket'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['nut-bracket']
RECIPE = json.loads((PKG / 'nut-bracket.recipe.json').read_text())['commands']
TYPES = ('BNFB', 'BNFM', 'BNFR', 'BNFA')

# 2019 US p.810, typed from the page by column: the H listed for each No.
FIRST = {'801X': '10 20', '802S': '18 20 23 25', '802C': '17 20 23 25'}
RANGES = {(17, 30): '802R 804R 1002R 1002X', (17, 40): '1002S 1004C 1004R 1010R 1010S', (20, 40): '1004S 1202S 1204C 1204R 1205S 1210S 1405R',
          (23, 40): '1204S', (20, 45): '1505C 1505R 1505S 1510S 1510C 1510R', (23, 45): '1520S', (25, 45): '2005C 2010C 2005S 2005R 2020R',
          (28, 55): '2505C 2505R 2010S 2525R', (30, 55): '2505S', (35, 55): '2010R 2510S 2510R 2806R 3232R', (40, 55): '3210R'}
STEPS = (20, 23, 25, 28, 30, 35, 40, 45, 55)
HEIGHTS = {**{size: [int(v) for v in text.split()] for size, text in FIRST.items()},
           **{size: ([low] if low in (17, 18) else []) + [h for h in STEPS if low <= h <= high]
              for (low, high), sizes in RANGES.items() for size in sizes.split()}}
# No. -> A, L, l2, l3 (None: the cell is empty)
BODY = {'801X': (30, 16, 3, 10), '802S': (40, 28, 8, 12), '802C': (40, 24, 6, 12), '802R': (43, 24, 6, 12), '804R': (43, 24, 6, 12),
        '1002R': (50, 24, 6, 12), '1002X': (43, 26, 7, 12), '1002S': (43, 24, 6, 12), '1004S': (52, 32, 10, 16), '1004C': (50, 27, 6, 15),
        '1004R': (52, 27, 6, 15), '1010R': (52, 27, 6, 15), '1010S': (52, 34, 7, 20), '1202S': (50, 28, 8, 14), '1204S': (50, 34, 7, 20),
        '1204C': (52, 27, 6, 15), '1204R': (60, 29, 7, 15), '1205S': (60, 36, 8, 20), '1210S': (60, 40, 10, 20), '1405R': (60, 40, 10, 20),
        '1505C': (60, 34, 7, 20), '1505R': (62, 34, 7, 20), '1505S': (62, 36, 8, 20), '1510S': (62, 42, 11, 20), '1510C': (62, 38, 7, 24),
        '1510R': (62, 44, 7, 30), '1520S': (62, 50, 10, 30), '2005C': (72, 40, 10, 20), '2010C': (72, 50, 10, 30), '2005S': (76, 55, 10, 35),
        '2005R': (68, 40, 10, 20), '2020R': (68, 70, 15, 40), '2505C': (76, None, 15, None), '2505R': (76, 60, 15, 40),
        '2010S': (82, 55, 15, 35), '2525R': (82, 90, 15, 70), '2505S': (76, 40, 15, 20), '2010R': (84, 60, 15, 40),
        '2510S': (94, 55, 15, 35), '2510R': (100, 60, 15, 40), '2806R': (87, 60, 15, 40), '3232R': (106, 75, 15, 55),
        '3210R': (116, 80, 15, 60)}
MODELED = [size for size, row in BODY.items() if row[1]]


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


def built(code):
    """The recipe followed by calculation for `code`: the section [(y, z)], the length, the cylinders {name: (diameter, base, axis, height)}
    and the threads {name: [designation, mouth, axis, depth]}, without what the configuration row suppresses."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items() if k.startswith('param:')})
    values['H'] = str(reply['parameters']['H'])
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    numbers = {k: float(v) for k, v in values.items() if k not in ('part_type', 'size_no')}
    at = lambda v: float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)
    section, cylinders, threads = [], {}, {}
    for command in RECIPE:
        p = command['params']
        if p.get('name') in off:
            continue
        if command['command'] == 'sketch.line':
            section = [(at(y), at(z)) for y, z in p['points']]
        elif command['command'] == 'solid.cylinder':
            cylinders[p['name']] = [at(p['diameter']), [at(v) for v in p['base']], p['axis'], at(p['height'])]
        elif command['command'] == 'solid.thread':
            name = p['name']
            drill = cylinders[name[:-1] + 'Drill' + name[-1]]
            axis = 'XYZ'.index(drill[2])
            mouth = list(drill[1])                                 # the drill starts or ends 1 outside its face
            mouth[axis] = -numbers['length'] / 2 if axis == 0 else numbers['H']
            threads[name] = [p['designation'], mouth, axis, p['length']]
    return section, numbers['length'], cylinders, threads


def circle(center, axis, r):
    a, b = [i for i in range(3) if i != axis]

    def point(t):
        p = list(center)
        p[a] += r * math.cos(t)
        p[b] += r * math.sin(t)
        return p
    return {'start': point(0), 'mid': point(1), 'end': point(2)}


def line(a, b):
    return {'start': a, 'mid': [(u + v) / 2 for u, v in zip(a, b)], 'end': b}


def measured(section, length, cylinders, threads):
    """inspect.measure, model.faces, model.edges and model.threads of the shape the recipe describes."""
    bore = cylinders['Bore'][0] / 2
    ys, zs = [p[0] for p in section], [p[1] for p in section]
    width, top, bottom = max(ys) - min(ys), max(zs), min(zs)
    half = max(y for y, z in section if z == 0)
    chord = math.sqrt(bore**2 - half**2)
    opening = math.pi * bore**2 + 2 * half * -bottom - (half * chord + bore**2 * math.asin(half / bore))
    volume = (width * (top - bottom) - opening) * length
    faces = [{'cylinder': {'radius': bore, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}}]
    edges = []
    for x in (-length / 2, length / 2):
        for y in (-width / 2, width / 2):
            edges.append(line([x, y, bottom], [x, y, top]))
        for y in (-half, half):
            edges.append(line([x, y, bottom], [x, y, -chord]))
    for name, (diameter, base, axis, height) in cylinders.items():
        if 'Drill' not in name:
            continue
        i = 'XYZ'.index(axis)
        low = max(base[i], -length / 2 if i == 0 else bottom)
        high = min(base[i] + height, length / 2 if i == 0 else top)
        volume -= math.pi * diameter**2 / 4 * (high - low)
        origin = list(base)
        origin[i] = low
        faces.append({'cylinder': {'radius': diameter / 2, 'origin': origin, 'axis': [1.0 if k == i else 0.0 for k in range(3)]}})
        for end in (low, high):
            center = list(base)
            center[i] = end
            edges.append(circle(center, i, diameter / 2))
    found = []
    for designation, mouth, axis, depth in threads.values():
        inward = 1 if axis == 0 else -1
        point = list(mouth)
        point[axis] -= inward
        found.append({'designation': designation, 'axis_point': point, 'axis': [inward if k == axis else 0 for k in range(3)],
                      'start': 1, 'end': 1 + depth})
    bodies = [{'name': 'Bracket', 'closed': True, 'volume_mm3': volume,
               'bbox': {'min': [-length / 2, min(ys), bottom], 'max': [length / 2, max(ys), top]}}]
    return {'bodies': bodies}, faces, edges, found


def failed(code, change=None, after=None):
    section, length, cylinders, threads = built(code)
    if change:
        change(section, cylinders, threads)
    model = measured(section, length, cylinders, threads)
    if after:
        after(*model)
    return {r[1] for r in checker.evaluate(GEN.parse(code), *model).rows if not r[0]}


def offered():
    return [f'BNFB{size}-{h}' for size in MODELED for h in HEIGHTS[size]]


class Printed(unittest.TestCase):
    def test_heights(self):
        self.assertEqual({size: cat.heights(size) for size in cat.SIZES}, HEIGHTS)

    def test_body_columns(self):
        number = lambda v: float(v) if v else None
        self.assertEqual({k: tuple(number(r[c]) for c in ('A', 'L', 'l2', 'l3')) for k, r in cat.SIZES.items()}, BODY)

    def test_the_row_outside_the_table_check(self):
        row = cat.SIZES['2505C']
        self.assertEqual([row[c] for c in ('A', 'B', 'pcd', 'K', 'M1', 'D', 'l1', 'F', 'L', 'l2', 'l3', 'M2')],
                         ['76', 'H+24', '53', '30', 'M6 x 10', '42.4', '64', '32', '', '15', '', 'M8 x 16'])

    def test_types(self):
        self.assertEqual({k: (t['material'], t['surface']) for k, t in cat.TYPES.items()},
                         {'BNFB': ('1045 carbon steel equivalent', 'black oxide'),
                          'BNFM': ('1045 carbon steel equivalent', 'electroless nickel plating'),
                          'BNFR': ('1045 carbon steel equivalent', 'low temperature black chrome plating'),
                          'BNFA': ('5052 aluminum alloy', 'clear anodize')})


class Shape(unittest.TestCase):
    def test_every_offered_code_passes_its_check(self):
        for code in offered():
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_1004s_followed_by_hand(self):
        section, length, cylinders, threads = built('BNFM1004S-30')
        self.assertEqual(length, 32)
        self.assertEqual(section, [(-26, 30), (26, 30), (26, -14), (11, -14), (11, 0), (-11, 0), (-11, -14), (-26, -14)])
        self.assertEqual(cylinders['Bore'][0], 26.4)
        front = sorted((round(t[1][1], 3), round(t[1][2], 3)) for t in threads.values() if t[2] == 0)
        self.assertEqual(front, [(y, z) for y in (-15.588, 15.588) for z in (-9, 9)])
        top = sorted((t[1][0], t[1][1]) for t in threads.values() if t[2] == 2)
        self.assertEqual(top, [(x, y) for x in (-6, 10) for y in (-21, 21)])
        self.assertEqual({(t[0], t[2], t[3]) for t in threads.values()}, {('M4', 0, 7), ('M5', 2, 10)})

    def test_802r_has_two_nut_holes(self):
        threads = built('BNFB802R-20')[3]
        self.assertEqual(sorted((t[1][1], t[1][2]) for t in threads.values() if t[2] == 0), [(-15, 0), (15, 0)])
        self.assertEqual(len(threads), 6)

    def test_walls_around_every_hole(self):
        for code in offered():
            p = GEN.parse(code)
            for y, z in cat.m1_places(p):
                r = p.m1_tap / 2
                self.assertGreater(math.hypot(y, z) - r, p.bore / 2, code)
                self.assertGreater(p.A / 2 - abs(y), r, code)
                self.assertGreater(abs(y) - r, p.slot / 2, code)
                self.assertTrue(r < p.H - z and r < p.B - p.H + z, code)
            for x, y in cat.m2_places(p):
                r = p.m2_tap / 2
                self.assertGreater(abs(y) - r, p.bore / 2, code)
                self.assertGreater(p.A / 2 - abs(y), r, code)
                self.assertTrue(-p.length / 2 + r < x < p.length / 2 - r, code)

    def test_a_wrong_outline_fails_by_its_letter(self):
        def move(index, dy=0.0, dz=0.0):
            def change(section, cylinders, threads):
                y, z = section[index]
                section[index] = (y + dy, z + dz)
            return change
        self.assertIn('F slot wall, +Y side, datum face A', failed('BNFB1004S-30', move(3, dy=.3)) | failed('BNFB1004S-30', lambda s, c, t: (move(3, dy=.3)(s, c, t), move(4, dy=.3)(s, c, t))))
        self.assertIn('H mounting face above the bore axis', failed('BNFB1004S-30', lambda s, c, t: (move(0, dz=1)(s, c, t), move(1, dz=1)(s, c, t))))
        self.assertIn('A width', failed('BNFB1004S-30', move(1, dy=1)))

    def test_a_wrong_hole_or_thread_fails(self):
        def edit(name, part, index, by):
            def change(section, cylinders, threads):
                if part == 'base':
                    cylinders[name][1][index] += by
                else:
                    cylinders[name][part] += by
            return change
        self.assertIn('M1 hole +Y upper: P.C.D. and K place, tap drill', failed('BNFB1004S-30', edit('Tap1M4DrillA', 'base', 1, .5)))
        self.assertIn('M2 hole -Y, second row: l2, l3 and l1 place, tap drill', failed('BNFB1004S-30', edit('Tap2M5DrillH', 'base', 0, .5)))
        self.assertIn('M2 hole +Y, first row: ell deep from the mounting face', failed('BNFB1004S-30', edit('Tap2M5DrillE', 3, None, -1)
                                                                                 ) | failed('BNFB1004S-30', edit('Tap2M5DrillE', 'base', 2, -2)))

        def deeper(section, cylinders, threads):
            threads['Tap1M4A'][3] += 2

        def other(section, cylinders, threads):
            threads['Tap2M5E'][0] = 'M4'

        def gone(section, cylinders, threads):
            del threads['Tap1M4D']
        self.assertIn('M1 hole +Y upper: thread ell deep', failed('BNFB1004S-30', deeper))
        self.assertIn('M2 hole +Y, first row: thread', failed('BNFB1004S-30', other))
        self.assertLessEqual({'M1 hole -Y lower: thread', 'threads in the part'}, failed('BNFB1004S-30', gone))

    def test_a_block_turned_end_for_end_or_upside_down_fails(self):
        def mirror(axis):
            def after(measurement, faces, edges, threads):
                for body in measurement['bodies']:
                    box = body['bbox']
                    box['min'][axis], box['max'][axis] = -box['max'][axis], -box['min'][axis]
                for face in faces:
                    face['cylinder']['origin'][axis] *= -1
                for edge in edges:
                    for key in ('start', 'mid', 'end'):
                        edge[key] = [-v if i == axis else v for i, v in enumerate(edge[key])]
                for thread in threads:
                    thread['axis_point'] = [-v if i == axis else v for i, v in enumerate(thread['axis_point'])]
                    thread['axis'] = [-v if i == axis else v for i, v in enumerate(thread['axis'])]
            return after
        # 1004S has its M2 rows off center, so both the nut face and l2 show the end.
        self.assertLessEqual({'M1 hole +Y upper: ell deep from datum face A', 'M2 hole +Y, first row: l2, l3 and l1 place, tap drill'},
                             failed('BNFB1004S-30', after=mirror(0)))
        self.assertIn('H mounting face above the bore axis', failed('BNFB1004S-30', after=mirror(2)))
        self.assertEqual(failed('BNFB1004S-30', after=mirror(1)), set(), 'the part is the same across its width')


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_type_size_and_h_from_8_to_60(self):
        for i, (size, heights) in enumerate(HEIGHTS.items()):
            listed = ', '.join(map(str, heights))
            typ = TYPES[i % 4]
            for h in range(8, 61):
                code = f'{typ}{size}-{h}'
                got = self.same(code)
                if size not in MODELED:
                    self.assertIn('is not modeled, the page prints no L and no l3', got[1])
                elif h in heights:
                    self.assertEqual(got, (code, None))
                else:
                    self.assertEqual(got[1], f'{code}: H {h} is not listed for {size}; listed: {listed} (2019 US catalog p.810)')

    def test_codes_txt_builds_every_size_and_refuses_as_written(self):
        valid = {l.code for l in GEN.codes() if l.valid}
        self.assertEqual({GEN.parse(c).size for c in valid}, set(MODELED))
        for size in MODELED:
            have = {GEN.parse(c).H for c in valid if GEN.parse(c).size == size}
            self.assertEqual(have, {HEIGHTS[size][0], HEIGHTS[size][-1]}, size)
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreaterEqual(len(lines), 8)
        for text in lines:
            code, message = text[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_missing_h_and_near_codes(self):
        self.assertEqual(self.same('BNFB802S')[1], 'BNFB802S: H is missing; 802S is listed with H 18, 20, 23, 25, for example BNFB802S-18 '
                                                   '(2019 US catalog p.810)')
        for code in ('BNFB802S-H20', 'BNFB802S-020', 'BNFB802S--20', 'BNFB802S-20.0'):
            self.assertEqual(self.same(code)[1], f'{code}: did you mean BNFB802S-20?')

    def test_one_separator_between_the_parts(self):
        for code in ('bnfb802s-20', 'BNFB-802S-20', 'BNFB802S20', 'BNFB802S 20'):
            self.assertEqual(self.same(code), ('BNFB802S-20', None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(810)
        for _ in range(900):
            code = (rng.choice(['BNFB', 'bnfm', 'BNFR', 'BNFA', 'BNFX', 'BNF']) + rng.choice(['', '', '-', ' ', '--'])
                    + rng.choice([*cat.SIZES, '803S', '802', '12345R']) + rng.choice(['', '-', '-', ' ', '-H', '--'])
                    + rng.choice(['', '10', '17', '20', '30', '55', '020', '20.0', '200', '20L']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-HRS0.W ') + code[at:]]).strip()
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('nut-bracket').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), [[str(v) for v in row] for row in rows], name)

    def test_recipe_is_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        for code in ('BNFB802S-20', 'BNFA3210R-55'):
            reply = READER.parse(code)[0]
            values = reply['parameters']
            self.assertEqual(f"{values['part_type']}{values['size_no']}-{values['H']}", code)


if __name__ == '__main__':
    unittest.main()
