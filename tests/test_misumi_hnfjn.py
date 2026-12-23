"""MISUMI compact mounts (HNFJN, HNFJR, SQCM, HFDANK): the printed values, the check, the recipes and the code readers."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.hnfjn.compact-mounts'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
FOLDERS = {'hnfjn-leveling-mount', 'hnfjn-door-caster', 'hnfjn-anchor-foot'}

# 2019 US p.2930, typed from the page: (D, M) -> A, H of HNFJN, H of HNFJR, l1, l2, B
MOUNTS = {(28, 8): ((20, 50, 100), 17.7, 28.2, 5.2, 6.5, 13), (38, 12): ((30, 80, 100), 23, 35.4, 7.4, 10, 19),
          (48, 8): ((20, 50, 100), 20.7, 33.2, 5.2, 6.5, 13), (48, 12): ((30, 80, 100), 23, 35.4, 7.4, 10, 19),
          (58, 8): ((20, 50, 100), 20.7, 33.2, 5.2, 6.5, 13), (58, 12): ((30, 80, 100), 23, 35.4, 7.4, 10, 19)}


def commands(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def values(code):
    """Every recipe parameter for `code`: the defaults, the configuration row and what the reader sends, then the expressions."""
    part = GEN.parse(code)
    reply = rhai_reader.readers(GEN.dir)[part.design].parse(code)[0]
    raw = {c['params']['name']: (c['params']['expression'], c['params']['unit'])
           for c in commands(part.design) if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in commands(part.design)
               if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    for k, v in row['values'].items():
        raw[k.removeprefix('param:')] = (v, raw[k.removeprefix('param:')][1])
    for k, v in reply['parameters'].items():
        raw[k] = (str(v), raw[k][1])
    env = {'sqrt': math.sqrt}
    for name, (expression, unit) in raw.items():
        env[name] = expression if unit == 'text' else eval(expression, {'__builtins__': {}}, env)
    return env


def cyl(axis, origin, radius):
    return {'cylinder': {'axis': [int(i == axis) for i in range(3)], 'origin': list(origin), 'radius': radius}}


def pts(*points):
    return [{'start': list(p), 'mid': list(p), 'end': list(p)} for p in points]


def body(lo, hi, name='Main'):
    return {'name': name, 'closed': True, 'bbox': {'min': list(lo), 'max': list(hi)}}


def thread(size, base, length):
    return {'designation': size, 'axis': [0, 0, 1], 'axis_point': list(base), 'start': 0, 'end': length}


def mount_shape(v):
    h, a, m, af, d = v['h'], v['stud_a'], v['thread_d'], v['hex_af'], v['pad_d']
    c, low = af / math.sqrt(3), h - v['hex_l']
    hexagon = [(x, y, z) for z in (low, h) for x, y in ((c, 0), (c / 2, af / 2), (-c / 2, af / 2), (-c, 0),
                                                        (-c / 2, -af / 2), (c / 2, -af / 2))]
    main = [cyl(2, (0, 0, 0), d / 2), cyl(2, (0, 0, 0), v['neck_f'] * m / 2), cyl(2, (0, 0, 0), m / 2)]
    nz = v['nut_z']
    measurement = {'bodies': [body((-d / 2, -d / 2, 0), (d / 2, d / 2, h + a)),
                              body((-c, -af / 2, nz), (c, af / 2, nz + v['nut_l']), 'Nut')]}
    return measurement, [main, [cyl(2, (0, 0, 0), m / 2)]], [pts(*hexagon), []], [thread(v['thread_size'], (0, 0, h), a)]


def door_shape(v):
    b, t, d, h, leg = v['plate_b'], v['plate_t'], v['hole_d'], v['plate_h'], v['leg']
    zs = [h - v['edge'], h - v['edge'] - v['pitch']]
    edges = [(x, y, z) for y in (-b / 2, b / 2) for x, z in ((0, 0), (leg, 0), (leg, t), (0, h), (t, h), (t, t))]
    edges += [(x, d / 2, zs[0]) for x in (0, t)]
    faces = [cyl(0, (0, 0, z), d / 2) for z in zs]
    faces += [cyl(1, (v['wheel_x'], 0, v['axle_z']), v['wheel_d'] / 2), cyl(1, (v['wheel_x'], 0, v['axle_z']), v['axle_d'] / 2),
              cyl(2, (v['stud_x'], 0, 0), v['stud_d'] / 2), cyl(2, (v['stud_x'], 0, 0), v['race_d'] / 2)]
    measurement = {'bodies': [body((-26, -b / 2, v['axle_z'] - v['wheel_d'] / 2), (leg + 1, b / 2, h))]}
    return measurement, [faces], [pts(*edges)], [thread('M8', (v['stud_x'], 0, 0), v['stud_len'])]


def anchor_shape(v):
    h, depth, fw, tw = v['height'], v['depth'], v['foot_w'], v['top_w']
    lo, up, lt = v['slot_lo'], v['slot_lo'] + v['slot_len'], v['leg_t']
    hz, rt, re_ = up + v['hole_gap'], v['r_top'], v['r_end']
    faces = [cyl(0, (0, s * (tw / 2 - rt), h - rt), rt) for s in (-1, 1)]
    faces += [cyl(0, (0, 0, hz), v['hole_d'] / 2), cyl(0, (0, 0, lo), v['slot_w'] / 2), cyl(0, (0, 0, up), v['slot_w'] / 2),
              cyl(0, (0, 0, lo), v['face_w'] / 2)]
    faces += [cyl(2, (depth - re_, s * (fw / 2 - re_), 0), re_) for s in (-1, 1)]
    faces += [cyl(2, (v['hole_x'], 0, 0), v['foot_hole'] / 2)]
    edges = [(0, 0, h), (lt - v['ledge'], 0, h), (v['relief'], -fw / 2, 0), (v['relief'], fw / 2, 0), (depth, 0, 0),
             (0, v['hole_d'] / 2, hz), (lt, v['hole_d'] / 2, hz), (lt, 0, lo - v['face_w'] / 2),
             (v['hole_x'] + v['foot_hole'] / 2, 0, 0), (v['hole_x'] + v['foot_hole'] / 2, 0, v['foot_t'])]
    measurement = {'bodies': [body((0, -fw / 2, 0), (depth, fw / 2, h))]}
    return measurement, [faces], [pts(*edges)], []


SHAPES = {'hnfjn-leveling-mount': mount_shape, 'hnfjn-door-caster': door_shape, 'hnfjn-anchor-foot': anchor_shape}


def failed(code, **changed):
    """The rows the check fails for `code` on the shape its recipe parameters describe, with some of them changed."""
    part = GEN.parse(code)
    v = values(code)
    v.update(changed)
    rows = checker.evaluate(part, *SHAPES[part.design](v))
    return {r[1] for r in rows.rows if not r[0]}


def valid_codes():
    return [line.code for line in GEN.codes() if line.valid]


class Printed(unittest.TestCase):
    def test_leveling_mount_table(self):
        got = {(r['D'], r['M']): (tuple(int(a) for a in r['A'].split('|')), r['H_HNFJN'], r['H_HNFJR'], r['l1'], r['l2'], r['B'])
               for r in cat.MOUNTS.values()}
        self.assertEqual(got, MOUNTS)

    def test_door_caster_table(self):
        self.assertEqual({k: (r['B'], r['W'], r['T'], r['d'], r['D'], r['H']) for k, r in cat.DOOR.items()},
                         {'6': (30, 15, 6, 7, 50, 68), '8': (40, 20, 6, 8.5, 50, 68)})

    def test_anchor_drawings(self):
        keys = 'height hole_x end_x foot_w half_w top_w foot_t leg_t ledge relief hole_d slot_w slot_lo slot_len hole_gap face_w'.split()
        self.assertEqual({k: tuple(r[c] for c in keys) for k, r in cat.ANCHOR.items()},
                         {'6': (135, 50, 20, 34, 17, 28, 13, 13, 5, 15, 7, 7, 66, 38, 18, 13),
                          '8': (169, 55, 20, 38, 19, 38, 16, 16, 6, 20, 10, 9, 70.5, 55, 28.5, 16)})

    def test_every_printed_code_is_offered(self):
        want = {f'{t}{d}-{m}-{a}' for t in ('HNFJN', 'HNFJR') for (d, m), row in MOUNTS.items() for a in row[0]}
        want |= {'SQCM6', 'SQCM8'} | {f'HFDANK{n}{s}' for n in (6, 8) for s in ('', '-SET', '-SST')}
        self.assertEqual(set(valid_codes()), want)


class Refusals(unittest.TestCase):
    CASES = {'HNFJN30-8-50': 'D 30 is not listed', 'HNFJN28': 'M and A are missing', 'HNFJN28-8-30': 'A 30 is not listed', 'HNFJN28-12-50': 'M12 is not listed',
             'HNFJN38-8-50': 'M8 is not listed', 'HNFJR28-8': 'A is missing', 'HNFJN48-8-30': 'did you mean HNFJN48-12-30?',
             'HNFJR58-12-50': 'did you mean HNFJR58-8-50?', 'HNFJN28-8-50-X': 'ordering code', 'SQCM5': 'No. 5 is not listed',
             'SQCM6-SET': 'did you mean SQCM6?', 'HFDANK5': 'No. 5 is not listed', 'HFDANK6-ABC': 'alteration ABC is not printed',
             'HFDANK6SET': 'did you mean HFDANK6-SET?', 'HFSANK6': 'isometric sketch', 'HFSANK8-SST': 'HFSANK is not modeled',
             'HFSANKW6': 'HFSANKW is not modeled', 'HFSANKW8-SET': 'isometric sketch'}

    def test_both_readers_refuse_with_the_same_words(self):
        self.assertEqual(set(self.CASES), {line.code for line in GEN.codes() if not line.valid})
        for code, words in self.CASES.items():
            with self.assertRaises(ValueError, msg=code) as caught:
                GEN.parse(code)
            self.assertIn(words, str(caught.exception), code)
            design, message = rhai_reader.read(GEN.dir, code)
            self.assertIsNone(design, code)
            self.assertEqual(message, str(caught.exception), code)

    def test_both_readers_accept_every_code(self):
        for code in valid_codes():
            design, message = rhai_reader.read(GEN.dir, code.lower())
            self.assertEqual(design, GEN.parse(code).design, f'{code}: {message}')


class Recipes(unittest.TestCase):
    def test_static_rules(self):
        for design in FOLDERS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)

    def test_every_sketch_is_a_closed_outline(self):
        for code in valid_codes():
            v, ends, name = values(code), {}, ''
            for c in commands(GEN.parse(code).design):
                p = c['params']
                if c['command'] == 'sketch.create':
                    name = p['name']
                if c['command'] not in ('sketch.line', 'sketch.arc.three_point'):
                    continue
                at = [tuple(round(eval(str(e), {'__builtins__': {}}, v), 6) for e in q)
                      for q in (p['points'] if 'points' in p else [p['start'], p['end']])]
                chain = list(zip(at, at[1:])) + ([(at[-1], at[0])] if p.get('closed') else [])
                for a, b in chain:
                    self.assertNotEqual(a, b, f'{code} {name}: a segment of no length')
                    for point in (a, b):
                        ends[name, point] = ends.get((name, point), 0) + 1
            self.assertEqual([k for k, n in ends.items() if n != 2], [], code)


    def test_unsized_caster_features_are_named_appearance(self):
        # the stud's thread M8 is printed, its place and length are not; the wheel's D is printed
        printed = {'Upright', 'Leg', 'UpperHole', 'LowerHole', 'Wheel', 'StudThread'}
        unmarked = [c['params']['name'] for c in commands('hnfjn-door-caster') if c['command'].startswith('solid.')
                    and c['params']['name'] not in printed and not c['params']['name'].endswith('(appearance, approximate)')]
        self.assertEqual(unmarked, [])


class Check(unittest.TestCase):
    def test_every_code_passes(self):
        for code in valid_codes():
            self.assertEqual(failed(code), set(), code)

    def test_mount_letters_swapped(self):
        v = values('HNFJN28-8-50')
        self.assertIn('l1 thickness of the lower hexagon', failed('HNFJN28-8-50', hex_l=v['nut_l'], nut_l=v['hex_l']))
        self.assertIn('l2 thickness of the loose nut', failed('HNFJN28-8-50', nut_l=v['hex_l']))
        self.assertIn('H pad bottom to the top of the lower hexagon', failed('HNFJN28-8-50', h=28.2))
        self.assertIn('A stud above the lower hexagon', failed('HNFJN28-8-50', stud_a=50 - v['h']))
        self.assertIn('D pad diameter', failed('HNFJR48-12-80', pad_d=58))

    def test_door_mirrored_and_swapped(self):
        v = values('SQCM6')
        self.assertIn('wheel trails the stud toward the upright side (-x)', failed('SQCM6', wheel_x=v['stud_x'] + v['trail']))
        self.assertIn('15 top edge to the upper hole', failed('SQCM6', edge=35, pitch=15))
        self.assertIn('H leg bottom face to the wheel bottom', failed('SQCM6', axle_z=-68))

    def test_anchor_letters_swapped(self):
        self.assertIn('floor to the lower slot end center', failed('HFDANK6', slot_lo=38, slot_len=66))
        self.assertIn('round hole above the upper slot end', failed('HFDANK8', hole_gap=55))
        self.assertIn('floor hole axis from the back face', failed('HFDANK6', hole_x=20, end_x=50, depth=70))
        self.assertIn('back face to the end of the floor face', failed('HFDANK8', relief=55))
        self.assertIn('top chamfer width, on the front side', failed('HFDANK6', ledge=8))
        self.assertIn('width of the upright at the top (R5 axes + 2 R)', failed('HFDANK6', top_w=34))

    def test_anchor_mirrored_front_to_back(self):
        part = GEN.parse('HFDANK6')
        measurement, faces, edges, threads = anchor_shape(values('HFDANK6'))
        for face in faces[0]:
            face['cylinder']['origin'][0] = 70 - face['cylinder']['origin'][0]
        for edge in edges[0]:
            for key in ('start', 'mid', 'end'):
                edge[key] = [70 - edge[key][0], *edge[key][1:]]
        bad = {r[1] for r in checker.evaluate(part, measurement, faces, edges, threads).rows if not r[0]}
        self.assertTrue({'floor hole axis from the back face', 'top chamfer width, on the front side',
                         'back face to the end of the floor face'} <= bad, bad)

    def test_scaled_values_are_gaps(self):
        part = GEN.parse('HFDANK6')
        rows = checker.evaluate(part, *anchor_shape(values('HFDANK6')))
        self.assertTrue(any(r[0] == checker.GAP and 'back curve' in r[1] for r in rows.rows))


if __name__ == '__main__':
    unittest.main()
