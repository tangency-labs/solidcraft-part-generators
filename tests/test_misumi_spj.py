"""MISUMI hollow linear shafts: the printed values, the two code readers, the recipe and the spec check."""
import json
from math import acos, pi, sqrt
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.spj.hollow-shaft')
PKG = GEN.dir / 'parametric/hollow-shaft'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['hollow-shaft']
RECIPE = json.loads((PKG / 'hollow-shaft.recipe.json').read_text())['commands']
ROWS = {c['params']['name']: c['params']['values'] for c in RECIPE if c['command'] == 'config.row'}

# 2019 US p.276, typed from the page: D: (L min, L max, stainless L max, threads, stainless threads, d, stainless d, W, l1, C)
PRINTED = {
    6: (20, 600, None, '3', '', 2, None, 5, 8, .5), 8: (20, 800, 300, '4 5', '5', 3, 3, 7, 8, .5),
    10: (20, 800, 400, '5 6', '6', 4, 4, 8, 8, .5), 12: (20, 1000, 500, '8 T1', '8 T1', 6, 5, 10, 10, .5),
    13: (25, 1000, 500, '10 T1', '10 T1', 7, 5, 11, 10, .5), 16: (30, 1200, 600, '12 T2', '12 T2', 10, 6, 14, 10, .5),
    20: (30, 1200, 800, '16 T3', '16 T3', 14, 8, 17, 10, 1), 25: (35, 1200, 1000, '20', '20', 16, 10, 22, 10, 1),
    30: (35, 1500, 1000, '20', '20', 17, 12, 27, 15, 1), 35: (35, 1500, None, '24', '', 19, None, 30, 15, 1),
    40: (50, 1500, None, '24 30', '', 20, None, 36, 20, 1), 50: (60, 1500, None, '30', '', 26, None, 41, 20, 1),
}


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


def rings(x, radius):
    return {'start': [x, radius, 0], 'mid': [x, -radius, 0], 'end': [x, radius, 0]}


def measured(code, **wrong):
    """What SolidCraft would measure on a shaft with the printed values of `code`; `wrong` changes one feature."""
    p = GEN.parse(code)
    g = dict(L=p.length, D=p.D, d=p.d, c=p.chamfer, drill=p.drill, tap=p.tap_length, sc=p.sc, W=p.W, l1=p.l1,
             M=p.thread, mirror=False)
    g.update(wrong)
    L, R, c, hole = g['L'], g['D'] / 2, g['c'], g['d'] / 2
    pilot = g['drill'] / 2 if g['drill'] > g['d'] else None
    cylinder = lambda r: {'surface_type': 'cylinder', 'cylinder': {'radius': r, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}}
    faces = [cylinder(R), cylinder(hole)]
    edges = [rings(0, R - c), rings(c, R), rings(L - c, R), rings(L, R - c), rings(L, hole), rings(0, pilot or hole)]
    total = pi * R * R * (L - 2 * c) + 2 * pi * c / 3 * (R * R + R * (R - c) + (R - c) ** 2) - pi * hole ** 2 * L
    if pilot:
        faces.append(cylinder(pilot))
        faces.append({'surface_type': 'plane', 'plane_normal': [-1, 0, 0], 'centroid': [g['tap'], 0, 0],
                      'area': pi * (pilot ** 2 - hole ** 2)})
        total -= pi * (pilot ** 2 - hole ** 2) * g['tap']
    if pilot and g['tap'] >= L:                          # the tap drill takes the whole bore and its floor
        faces = [f for f in faces if f['surface_type'] == 'cylinder' and f['cylinder']['radius'] != hole]
        edges = [e for e in edges if abs(e['start'][1]) != hole] + [rings(L, pilot)]
    if g['sc'] is not None:
        half, a, b = g['W'] / 2, g['sc'], g['sc'] + g['l1']
        chord = sqrt(max(0, R * R - half * half))
        for side in (1, -1):
            z = side * half
            faces.append({'surface_type': 'plane', 'plane_normal': [0, 0, side], 'centroid': [(a + b) / 2, 0, z],
                          'area': g['l1'] * 2 * chord})
            edges += [{'start': [x, -chord, z], 'mid': [x, 0, z], 'end': [x, chord, z]} for x in (a, b)]
        total -= 2 * g['l1'] * (R * R * acos(min(1, half / R)) - half * chord)
    threads = []
    if g['M']:
        threads = [{'designation': f"M{g['M']}", 'axis': [1, 0, 0], 'axis_point': [-3, 0, 0], 'start': 3, 'end': 3 + g['tap']}]
    if g['mirror']:
        flip = lambda point: [L - point[0], point[1], point[2]]
        edges = [{k: flip(v) for k, v in e.items()} for e in edges]
        for face in faces:
            if 'centroid' in face:
                face['centroid'] = flip(face['centroid'])
                face['plane_normal'] = [-face['plane_normal'][0]] + face['plane_normal'][1:]
        for t in threads:
            t.update(axis=[-1, 0, 0], axis_point=[L + 3, 0, 0])
    body = {'closed': True, 'volume_mm3': total, 'bbox': {'min': [0, -R, -R], 'max': [L, R, R]}}
    return {'bodies': [body]}, faces, edges, threads


def failures(code, **wrong):
    rows = checker.evaluate(GEN.parse(code), *measured(code, **wrong))
    return [r[1] for r in rows.rows if not r[0]]


class Printed(unittest.TestCase):
    def test_size_table(self):
        number = lambda v: float(v) if v else None
        for D, (low, high, ss_high, m, m_ss, d, d_ss, w, l1, c) in PRINTED.items():
            row = cat.SIZES[str(D)]
            got = tuple(number(row[k]) for k in ('l_min', 'l_max', 'l_max_ss'))
            self.assertEqual(got, (low, high, ss_high), D)
            self.assertEqual((row['m'].replace('|', ' '), row['m_ss'].replace('|', ' ')), (m, m_ss), D)
            self.assertEqual(tuple(number(row[k]) for k in ('d', 'd_ss', 'w', 'l1', 'c_max')), (d, d_ss, w, l1, c), D)
            tail = f' ({ss_high})' if ss_high else ''
            self.assertEqual(row['l_text'], f'{low}–{high}{tail}')
            self.assertEqual(row['d_text'], f'{d}' + (f' ({d_ss})' if d_ss else ''))
        self.assertEqual(list(cat.SIZES), [str(D) for D in PRINTED])

    def test_g6_limits(self):
        limits = {6: (-12, -4), 8: (-14, -5), 10: (-14, -5), 12: (-17, -6), 13: (-17, -6), 16: (-17, -6), 20: (-20, -7),
                  25: (-20, -7), 30: (-20, -7), 35: (-25, -9), 40: (-25, -9), 50: (-25, -9)}
        for D, (low, high) in limits.items():
            row = cat.SIZES[str(D)]
            self.assertEqual((float(row['g6_lower']), float(row['g6_upper'])), (low / 1000, high / 1000), D)


class Codes(unittest.TestCase):
    def test_both_readers_give_the_same_answer(self):
        for line in GEN.codes():
            with self.subTest(code=line.code):
                if line.valid:
                    self.assertEqual(solidcraft(line.code), python(line.code))
                    self.assertIsNone(python(line.code)[1])
                elif line.code.upper() != 'SPJ30':
                    self.assertIsNotNone(python(line.code)[1])
                    self.assertEqual(solidcraft(line.code), python(line.code))
                else:
                    self.assertIsNone(solidcraft(line.code)[0])

    def test_each_refusal_says_why(self):
        for code, why in {
                'SPJ7-100': 'not listed', 'SSPJ6-100': 'marked *', 'RSPJ35-100': 'D 30 or less', 'RSPJ30-501': 'L 500 or less',
                'SPJ6-601': 'outside the printed range 20 to 600', 'SSPJ8-301': 'outside the printed range 20 to 300',
                'SPJ20-350.5': 'need -LKC', 'SPJ20-350-M16': 'is SPJT', 'SPJT20-525': 'needs a thread',
                'SPJT20-525-M12': 'not printed for D 20', 'SSPJT8-100-M4': 'printed: M5', 'SPJT20-525-MT3': 'no depth',
                'SPJT20-30-M16': '32 mm deep', 'SPJ20-350-SC8': 'belong to SPTR', 'SPTR30-730-M20': '-SC<n>',
                'SPTR30-100-M20-SC86': 'longer than L', 'SPTR20-200-M16-SC31': 'at least M x 2 = 32',
                'SSPJ12-100-DKC': 'not applicable', 'RSPJ12-100-DKC': 'not applicable', 'SPJ30-250-WSC12-X8': 'WSC is printed',
                'SPJ30-250-VC-K5': 'VC is printed', 'SPJ30-250-WVC-K10': 'WVC is printed', 'SPJ30-250-RH5': 'RH is printed',
                'SPJ30-250-LH6': 'LH is printed', 'SPJ30-250-DKC-DKC': 'twice', 'SPJ30-250-XYZ': 'not an alteration'}.items():
            with self.subTest(code=code):
                self.assertIn(why, python(code)[1])
                self.assertEqual(solidcraft(code), python(code))

    def test_every_offered_size_and_thread_is_accepted(self):
        for typ, kind in cat.TYPES.items():
            for D, row in PRINTED.items():
                stainless = kind['stainless'] == '1'
                offered = not (stainless and row[6] is None) and not (kind['black_chrome'] == '1' and D > 30)
                top = 300 if D == 8 and stainless else 400 if D == 10 and stainless else 100
                if not offered:
                    continue
                threads = [t for t in (row[4] if stainless else row[3]).split() if not t.startswith('T')]
                tails = [''] if kind['shape'] == 'plain' else [f'-M{t}' for t in threads]
                if kind['shape'] == 'flats':
                    tails = [f'{t}-SC{60}' for t in tails]
                for tail in tails:
                    code = f'{typ}{D}-{top}{tail}'
                    self.assertEqual(solidcraft(code), (code, None))
                    self.assertEqual(python(code), (code, None))


def driven(code):
    """The parameters and unsuppressed features of the recipe for `code`."""
    reply = READER.parse(code)[0]
    values = dict(ROWS[reply['configuration']])
    values.update({'param:' + k: v for k, v in reply['parameters'].items()})
    on = set()
    for rule in next(c['params']['rules'] for c in RECIPE if c['command'] == 'config.rule'):
        cond = rule['condition']
        if cond['type'] == 'parameter' and float(values['param:' + cond['parameter']]) == float(cond['expression']):
            on.add(rule['effect']['feature'])
    return values, on


class Recipe(unittest.TestCase):
    def test_rows_are_the_printed_sizes(self):
        for name, values in ROWS.items():
            D = int(name.removesuffix('-ss'))
            row = PRINTED[D]
            got = tuple(float(values['param:' + k]) for k in ('diameter', 'bore', 'flat_width', 'flat_length', 'chamfer'))
            self.assertEqual(got, (D, row[6] if name.endswith('-ss') else row[5], row[7], row[8], row[9]), name)

    def test_each_code_switches_on_its_own_features(self):
        for line in GEN.codes():
            if not line.valid:
                continue
            p = GEN.parse(line.code)
            _, on = driven(line.code)
            want = {'FlatTop', 'FlatBottom'} if p.sc is not None else set()
            if p.thread and p.drill > p.d:
                want |= {f'Drill{p.thread}', f'Tap{p.thread}'}
            elif p.thread:
                want.add(f'Tap{p.thread}Bore')
            self.assertEqual(on, want, line.code)

    def test_every_thread_is_built_on_a_wall_of_its_drill(self):
        bore, drills = 2.0, {}
        for c in RECIPE:
            p = c['params']
            if c['command'] == 'parameters.change':
                bore = float(p['expression'])
            elif c['command'] == 'solid.cylinder':
                drills[p['name']] = (p['diameter'], p['height'])
            elif c['command'] == 'solid.thread':
                radius = p['faces'][0]['point'][1]
                size = int(p['designation'][1:])
                self.assertEqual((2 * radius, p['length']), (float(cat.THREADS[str(size)]['drill']), 2 * size), p['name'])
                wall = bore / 2 if p['name'].endswith('Bore') else drills[f'Drill{size}'][0] / 2
                self.assertEqual(radius, wall, p['name'])
                self.assertLess(p['from'][0], -1500)
        self.assertEqual(bore, 2.0, 'the bore is set back')
        for name, (diameter, height) in drills.items():
            self.assertEqual(height, 2 * int(name[5:]) + 1, name)

    def test_d20_m16_is_tapped_in_the_bore(self):
        self.assertIn('Tap16Bore', driven('SPJT20-100-M16')[1])
        self.assertIn('Drill16', driven('SSPJT20-100-M16')[1])


class Check(unittest.TestCase):
    CODE = 'SPTR16-200-M12-SC40'

    def test_the_printed_part_passes(self):
        for code in (self.CODE, 'SPJ20-350', 'SPJT20-100-M16', 'SSPJT8-100-M5', 'SPTR35-100-M24-SC60'):
            self.assertEqual(failures(code), [], code)
        for code in ('SPTR35-100-M24-SC0', 'SPTR35-100-M24-SC85'):
            self.assertEqual(failures(code), [], code)

    def test_wrong_letters_fail(self):
        p = GEN.parse(self.CODE)
        for name, wrong in {'swapped D and d': dict(D=p.d, d=p.D), 'swapped W and l1': dict(W=p.l1, l1=p.W),
                            'swapped SC and l1': dict(sc=p.l1, l1=p.sc), 'Mx2 taken as SC': dict(tap=p.sc),
                            'tap depth M': dict(tap=p.thread), 'wrong thread': dict(M=10), 'no chamfer': dict(c=1e-9),
                            'chamfer too big': dict(c=1), 'stainless bore': dict(d=6), 'no tap': dict(M=0, drill=0),
                            'SC from the far end': dict(sc=p.length - p.sc - p.l1), 'mirrored': dict(mirror=True)}.items():
            with self.subTest(wrong=name):
                self.assertTrue(failures(self.CODE, **wrong))

    def test_a_tap_as_long_as_the_shaft_leaves_no_plain_bore(self):
        for code in ('PSPJT25-40-M20', 'SPJT40-60-M30', 'SSPJT20-32-M16'):
            p = GEN.parse(code)
            self.assertEqual(p.tap_length, p.length)
            self.assertEqual(failures(code), [], code)
            self.assertEqual(failures(code, drill=p.drill - .4), [], code)      # the drill is not printed
            for wrong in (dict(tap=p.length - 5), dict(M=0, drill=0), dict(L=p.length + 5), dict(M=p.thread - 2)):
                self.assertTrue(failures(code, **wrong), (code, wrong))

    def test_a_mirrored_tapped_shaft_fails(self):
        for code in ('SPJT20-100-M16', 'SPJT16-200-M12'):
            self.assertIn('M thread starts at the M end face', failures(code, mirror=True))

    def test_a_smaller_chamfer_is_not_above_the_printed_one(self):
        for code in ('SPJ20-350', 'SPJT20-100-M16', self.CODE):
            self.assertEqual(failures(code, c=.3), [], code)
        self.assertIn('C chamfer, far end, radial leg', failures('SPJ16-100', c=.7))

    def test_no_pass_depends_on_the_tap_drill(self):
        for code, other in ((self.CODE, 10.5), ('SPJT6-20-M3', 2.6), ('SPJT25-100-M20', 18)):
            self.assertEqual(failures(code, drill=other), [], code)
            volumes = [r for r in checker.evaluate(GEN.parse(code), *measured(code)).rows if r[1] == 'volume']
            self.assertEqual([r[0] for r in volumes], [checker.GAP], code)

    def test_gaps_are_never_passes(self):
        rows = checker.evaluate(GEN.parse(self.CODE), *measured(self.CODE))
        for row in rows.rows:
            if 'tap drill' in row[1] or 'g6' in row[1]:
                self.assertEqual(row[0], checker.GAP, row[1])


if __name__ == '__main__':
    unittest.main()
