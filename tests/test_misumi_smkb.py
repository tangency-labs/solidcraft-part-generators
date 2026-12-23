"""MISUMI spacers, collars and washers (SMKB, TASC, SGP, STPG, WL, KWS): the printed values, the check, the recipes and the two readers."""
import json
import math
import re
from pathlib import Path
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

ID = 'misumi.smkb.spacer-washer'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)

# Typed from 2019 US p.2321: No -> D, d, L.
SMKB = {'2': (3, 2, '3 4 5 8 10'), '2.6': (3.65, 2.65, '3 4 5 8 10'), '3': (4, 3, '3 4 5 8 10 12 15 20'),
        '4': (5.3, 4.1, '3 4 5 8 10 12 15 20 30'), '5': (6.3, 5.1, '3 4 5 8 10 12 15 20 30'), '6': (7.8, 6.2, '3 4 5 8 10 12 15 20 30'),
        '8': (10, 8.2, '4 5 8 10 12 15 20 30'), '10': (12.2, 10.2, '5 8 10 12 15 20 30')}
TASC = {'1': (2, 3), '1.5': (2.5, 3.5), '2': (3, 4), '2.5': (3.5, 4.5), '3': (4, 5), '3.5': (4.5, 5.5), '4': (5, 6), '5': (6, 7)}
# No -> D, d SGP, d STPG, d STPGH, shortest and longest L.
HOLLOW = {'6A': (10.5, 6.5, 7.1, 5.7, 6, 80), '8A': (13.8, 9.2, 9.4, 7.8, 6, 80), '10A': (17.3, 12.7, 12.7, 10.9, 10, 150),
          '15A': (21.7, 16.1, 16.1, 14.3, 10, 150), '20A': (27.2, 21.6, 21.4, 19.4, 10, 150), '25A': (34.0, 27.6, 27.2, 25.0, 20, 200),
          '32A': (42.7, 35.7, 35.5, 32.9, 20, 200), '40A': (48.6, 41.6, 41.2, 38.4, 20, 200)}
# p.2320: No -> D, T, K, W and D, D1, T, K, W.
FLAT = {'3': (18, 3, 5, 3.5), '4': (20, 3, 6, 4.5), '5': (22, 3, 7, 5.5), '6': (26, 3, 8, 6.6), '8': (30, 3, 10, 9),
        '10': (38, 4, 12, 11), '12': (46, 5, 16, 14)}
PILOT = {'4': (20, 14, 3, 6, 4.5), '5': (22, 16, 3, 7, 5.5), '6': (26, 18, 3, 8, 6.6), '8': (30, 22, 3, 10, 9),
         '10': (38, 28, 4, 12, 11), '12': (46, 36, 5, 16, 14)}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


def built(code):
    """The design, its recipe commands and the value of every recipe parameter, row and reader together."""
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    reply = READERS[design].parse(code)[0]
    commands = json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']
    values = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    values.update(reply['parameters'])
    numbers = {}
    for key, value in values.items():
        try:
            numbers[key] = float(value)
        except ValueError:
            pass
    return design, commands, numbers


def value(expression, numbers):
    return float(eval(expression, {'__builtins__': {}}, numbers)) if isinstance(expression, str) else float(expression)


def circle(radius, level, axis, center=(0, 0)):
    """A full circle about the line along `axis` as SolidCraft lists an edge."""
    points = []
    for angle in (0, math.pi / 2, math.pi):
        p = [center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)]
        p.insert(axis, level)
        points.append(p)
    return dict(zip(('start', 'mid', 'end'), points))


def cylinder(radius, axis, center=(0, 0)):
    origin, direction = list(center), [0, 0]
    origin.insert(axis, 0)
    direction.insert(axis, 1)
    return {'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': origin, 'axis': direction}}


def plane(axis, level, other=(0, 0)):
    normal, centroid = [0, 0], list(other)
    normal.insert(axis, 1)
    centroid.insert(axis, level)
    return {'surface_type': 'plane', 'plane_normal': normal, 'centroid': centroid}


def measured(lo, hi):
    return {'bodies': [{'closed': True, 'bbox': {'min': lo, 'max': hi}}]}


def tube(outer, bore, length, chamfer=0):
    r, b = outer / 2, bore / 2
    faces = [cylinder(r, 0), cylinder(b, 0), plane(0, 0), plane(0, length)]
    edges = []
    for x, sign in ((0, 1), (length, -1)):
        if chamfer:
            edges += [circle(r - chamfer, x, 0), circle(r, x + sign * chamfer, 0), circle(b + chamfer, x, 0), circle(b, x + sign * chamfer, 0)]
        else:
            edges += [circle(r, x, 0), circle(b, x, 0)]
    return measured([0, -r, -r], [length, r, r]), faces, edges


def slotted(outer, width, centers, t, pilot=0, mirror=False):
    r, w, k, p, h = outer / 2, width / 2, centers / 2, pilot / 2, 3 if pilot else 0
    faces = [cylinder(r, 2), cylinder(w, 2, (0, k)), cylinder(w, 2, (0, -k)), plane(0, -w), plane(0, w), plane(2, 0), plane(2, t)]
    edges = [circle(r - .5, 0, 2), circle(r, .5, 2), circle(r - .5, t, 2), circle(r, t - .5, 2)]
    if pilot:
        faces += [cylinder(p, 2), plane(2, t + h)]
        edges += [circle(p, t, 2), circle(p, t + h, 2)]
    return measured([-r, -r, 0], [r, r, t + h]), faces, edges


def failed(code, shape):
    rows = checker.evaluate(GEN.parse(code), *shape)
    return [r for r in rows.rows if r[0] not in (True, 'GAP')]


class Tables(unittest.TestCase):
    def test_every_printed_row(self):
        self.assertEqual(set(cat.SMKB), set(SMKB))
        for k, (outer, bore, lengths) in SMKB.items():
            row = cat.SMKB[k]
            self.assertEqual((row['D'], row['d'], row['lengths'].split('|')), (outer, bore, lengths.split()), k)
        self.assertEqual({k: (r['d05'], r['d1']) for k, r in cat.TASC.items()}, TASC)
        self.assertEqual({k: tuple(r[c] for c in ('D', 'd_sgp', 'd_stpg', 'd_stpgh', 'l_min', 'l_max')) for k, r in cat.HOLLOW.items()}, HOLLOW)
        self.assertEqual({k: tuple(r[c] for c in ('D', 'T', 'K', 'W')) for k, r in cat.FLAT.items()}, FLAT)
        self.assertEqual({k: tuple(r[c] for c in ('D', 'D1', 'T', 'K', 'W')) for k, r in cat.PILOT.items()}, PILOT)


class Readers(unittest.TestCase):
    def agree(self, code):
        a, b = python(code), solidcraft(code)
        self.assertEqual(a, b, code)
        return a

    def test_every_smkb_length(self):
        for no, (_, _, lengths) in SMKB.items():
            for length in '3 4 5 8 10 12 15 20 30'.split():
                number, _ = self.agree(f'SMKB{no}-{length}')
                self.assertEqual(number is not None, length in lengths.split(), f'{no}-{length}')

    def test_every_tasc_and_hollow_row_at_both_ends_of_L(self):
        for v in TASC:
            for t in ('0.5', '1'):
                for length, ok in (('2.5', False), ('3', True), ('20', True), ('20.5', False)):
                    self.assertEqual(self.agree(f'TASC{v}-{t}-{length}')[0] is not None, ok, (v, t, length))
        for no, row in HOLLOW.items():
            low, high = row[4:]
            for typ in ('SGP', 'SGPBB', 'STPG', 'STPGB', 'STPGH', 'STPGHB'):
                for length, ok in ((low - .5, False), (low, True), (high, True), (high + .5, False)):
                    self.assertEqual(self.agree(f'{typ}{no}-{length:.1f}')[0] is not None, ok, (typ, no, length))

    def test_shape_rules_at_their_limits(self):
        # p.2320: the last value inside each limit and the first outside it.
        cases = [('A-D12-V6-T3', 'A-D12-V7-T3'), ('B-D20-V6-X5.0-T3', 'B-D20-V6-X4.9-T3'), ('B-D20-V6-X9.0-T3', 'B-D20-V6-X9.1-T3'),
                 ('C-D20-V6-X10.0-T3', 'C-D20-V6-X9.9-T3'), ('C-D20-V6-X18.0-T3', 'C-D20-V6-X18.1-T3'),
                 ('D-D20-V6-X8-T3', 'D-D20-V7-X9-T3'), ('D-D30-V5-X7.0-T3', 'D-D30-V5-X6.9-T3'), ('D-D30-V5-X22.0-T3', 'D-D30-V5-X22.1-T3'),
                 ('E-D20-V6-X5-T3', 'E-D20-V7-X5-T3'), ('E-D30-V5-X11.0-T3', 'E-D30-V5-X11.1-T3'),
                 ('B-D10.5-V3-X4.0-T3', 'B-D10.5-V3-X3.9-T3'), ('C-D50-V5-X48.0-T10.0', 'C-D50-V5-X48.1-T10.0')]
        for inside, outside in cases:
            self.assertIsNotNone(self.agree('KWSB-' + inside)[0], inside)
            self.assertIsNone(self.agree('KWSB-' + outside)[0], outside)

    def test_refusals_say_why_and_name_the_near_code(self):
        for code, words in {
                'SMKB310': 'did you mean SMKB3-10?', 'SMKB2-12': 'offered: 3, 4, 5, 8, 10', 'TASC4.5-0.5-10': 'V 4.5 is not listed',
                'SGP6A-80.5': '6.0 to 80.0 mm', 'SGP6A-45-UKC': 'printed: LKC', 'WLHM3': 'the washer without a pilot is WLM3',
                'WLM7': 'listed: 3, 4, 5, 6, 8, 10, 12', 'KWSB-F-D12-V5-T3': 'listed: A, B, C, D, E',
                'KWSB-A-D29-V10-X5-T3': 'order KWSB-A-D29-V10-T3', 'KWSB-B-D20.7-V5-X5-T3': 'order 20.5 or 21',
                'KWSB-B-D21.5-V5-X5-T3': 'order 21 or 22', 'KWSB-B-D9.5-V3-X4-T3': 'order 10 ', 'KWSB-B-D51-V5-X5-T3': 'order 50 ',
                'KWSB-B-D20-V5.5-X5-T3': 'order 5 or 6', 'KWSM-A-D29-V10-T3-HH': 'KWSB and KWSC only',
                'KWSB-B-D12-V5-X5-T3-HH': 'shape A only', 'KWSB-B-D12-V5-X5-T2.9': '3.0 to 10.0', 'KWSB-B-D12-V5-T3': 'is written',
                'KWSB-B-D20-V6-X9.1-T3': 'X at most D/2-1 = 9 mm'}.items():
            number, message = self.agree(code)
            self.assertIsNone(number, code)
            self.assertIn(words, message, code)

    def test_every_listed_code_and_the_written_forms(self):
        for entry in GEN.codes():
            number, _ = self.agree(entry.code)
            self.assertEqual(number is not None, entry.valid, entry.code)
        self.assertEqual(self.agree('kwsb-a-d29-v10-t3-hh')[0], 'KWSB-A-D29-V10-T3.0-HH')
        self.assertEqual(self.agree('KWSB-B-D12-V5-X5-T3')[0], 'KWSB-B-D12.0-V5-X5.0-T3.0')
        self.assertEqual(self.agree('TASC1-0.5-3')[0], 'TASC1-0.5-3.0')


class Search(unittest.TestCase):
    def test_every_valid_code_is_found_by_a_declared_pattern(self):
        matches = tomllib.loads((GEN.dir / 'generator.toml').read_text())['declares']['matches']
        codes = [e.code for e in GEN.codes() if e.valid]
        codes += [f'SMKB{no}-{length}' for no, row in SMKB.items() for length in row[2].split()]
        for code in codes:
            self.assertTrue(any(re.match(m['pattern'], code, re.I) for m in matches), code)


class Seam(unittest.TestCase):
    def test_the_printed_rise_is_named_for_sgp_only(self):
        # p.2321: a welding seam on the bore of every hollow collar; 0.5 to 1 mm rise for SGP and SGPBB only.
        for typ, bore in (('SGP', 6.5), ('SGPBB', 6.5), ('STPG', 7.1), ('STPGHB', 5.7)):
            rows = checker.evaluate(GEN.parse(typ + '6A-45'), *tube(10.5, bore, 45, .5)).rows
            seam = [' '.join(map(str, r)) for r in rows if r[0] == 'GAP' and 'weld seam' in r[1]]
            self.assertEqual(len(seam), 1, typ)
            self.assertEqual('0.5 to 1 mm' in seam[0], typ.startswith('SGP'), typ)
        text = ' '.join(tomllib.loads((GEN.dir / 'generator.toml').read_text())['guarantee']['not_guaranteed'])
        self.assertIn('0.5 to 1 mm', text)


class Recipes(unittest.TestCase):
    def test_tubes(self):
        for code, want in {'SMKB2.6-10': (3.65, 2.65, 10), 'TASC1.5-1-10.5': (3.4, 1.7, 10.5), 'STPGH40A-200': (48.6, 38.4, 200),
                           'SGPBB6A-45': (10.5, 6.5, 45)}.items():
            _, _, p = built(code)
            for got, expected in zip((p['outer_d'], p['inner_d'], p['length']), want):
                self.assertAlmostEqual(got, expected, msg=code)

    def test_slotted_washers(self):
        for no, (outer, t, k, w) in FLAT.items():
            _, _, p = built('WLM' + no)
            self.assertEqual([round(p[n], 4) for n in ('outer_d', 'thickness', 'slot_k', 'slot_w')], [round(outer - .1, 4), t, k, round(w + .2, 4)])
        for no, (outer, d1, t, k, w) in PILOT.items():
            _, _, p = built('WLHS' + no)
            self.assertEqual([round(p[n], 4) for n in ('outer_d', 'pilot_d', 'thickness', 'slot_k', 'slot_w', 'pilot_h')],
                             [round(outer - .1, 4), round(d1 - .05, 4), t, k, round(w + .2, 4), 3])

    def test_shaped_washers_place_holes_and_flats_on_the_printed_side(self):
        for code, holes, boxes in (('KWSB-B-D20-V5-X6-T4', [(0, 5.2)], [(-10.95, -6)]),
                                   ('KWSB-C-D20-V5-X12-T4', [(0, 5.2)], [(-11, -6), (6, 11)]),
                                   ('KWSB-D-D30-V5-X12-T4', [(-6, 5), (6, 5)], []),
                                   ('KWSB-E-D30-V5-X8-T4', [(-8, 5)], [])):
            _, commands, p = built(code)
            cuts = [c['params'] for c in commands if c['command'] == 'solid.cylinder' and c['params']['operation'] == 'cut']
            self.assertEqual([(round(value(c['base'][0], p), 4), round(value(c['diameter'], p), 4)) for c in cuts], holes, code)
            spans = [(value(c['params']['corner'][0], p), value(c['params']['corner'][0], p) + value(c['params']['length'], p))
                     for c in commands if c['command'] == 'solid.box']
            self.assertEqual([(round(a, 4), round(b, 4)) for a, b in spans], boxes, code)
        _, commands, p = built('KWSB-A-D29-V10-T3')
        points = next(c['params']['points'] for c in commands if c['command'] == 'sketch.line')
        self.assertEqual([[value(a, p) for a in point] for point in points], [[-5, 0], [-5, -15.5], [5, -15.5], [5, 0]])


class Check(unittest.TestCase):
    def test_tubes_pass_and_swapped_letters_fail(self):
        for code, good, wrong in (('SMKB3-10', (4, 3, 10), [(5.3, 4.1, 10), (4, 3, 12), (10, 3, 4)]),
                                  ('TASC2-1-5', (3.9, 2.2, 5), [(2.9, 2.2, 5), (2.2, 3.9, 5)]),
                                  ('SGP6A-45', (10.5, 6.5, 45, .5), [(10.5, 7.1, 45, .5), (10.5, 6.5, 45, 0)])):
            self.assertEqual(failed(code, tube(*good)), [], code)
            for shape in wrong:
                self.assertTrue(failed(code, tube(*shape)), (code, shape))

    def test_slotted_washers_pass_and_swapped_letters_fail(self):
        self.assertEqual(failed('WLM5', slotted(21.9, 5.7, 7, 3)), [])
        self.assertEqual(failed('WLHS10', slotted(37.9, 11.2, 12, 4, 27.95)), [])
        for shape in (slotted(21.9, 7.2, 5.5, 3), slotted(21.9, 5.7, 7, 3, 15.95)):
            self.assertTrue(failed('WLM5', shape))
        self.assertTrue(failed('WLHS10', slotted(37.9, 11.2, 12, 4)))
        self.assertTrue(failed('WLHS10', slotted(27.95, 11.2, 12, 4, 37.9)))
        body, faces, edges = slotted(21.9, 5.7, 7, 3)
        turned = [dict(f, cylinder=dict(f['cylinder'], origin=f['cylinder']['origin'][1::-1] + [0])) if 'cylinder' in f else f for f in faces]
        self.assertTrue(failed('WLM5', (body, turned, edges)), 'K across X')
        body, faces, edges = slotted(37.9, 11.2, 12, 4, 27.95)
        body['bodies'][0]['bbox'] = {'min': [-18.95, -18.95, -3], 'max': [18.95, 18.95, 4]}
        self.assertTrue(failed('WLHS10', (body, faces, edges)), 'pilot on the other face')

    def shaped(self, outer, hole, t, lo_x, hi_x, centers, walls, lo_y=None):
        r, v = outer / 2, hole / 2
        faces = [cylinder(r, 2), plane(2, 0), plane(2, t)] + [cylinder(v, 2, (x, 0)) for x in centers] + [plane(0, x) for x in walls]
        edges = [circle(r, z, 2) for z in (0, t)] + [circle(v, z, 2, (x, 0)) for z in (0, t) for x in centers]
        return measured([lo_x, -r if lo_y is None else lo_y, 0], [hi_x, r, t]), faces, edges

    def test_shaped_washers_and_their_mirror_images(self):
        b = 'KWSB-B-D20-V5-X6-T4'
        self.assertEqual(failed(b, self.shaped(19.9, 5.2, 4, -6, 9.95, [0], [-6])), [])
        self.assertTrue(failed(b, self.shaped(19.9, 5.2, 4, -9.95, 6, [0], [6])), 'flat on the other side')
        e = 'KWSB-E-D30-V5-X8-T4'
        self.assertEqual(failed(e, self.shaped(29.9, 5, 4, -14.95, 14.95, [-8], [])), [])
        self.assertTrue(failed(e, self.shaped(29.9, 5, 4, -14.95, 14.95, [8], [])), 'hole on the other side')
        self.assertEqual(failed('KWSB-C-D20-V5-X12-T4', self.shaped(20, 5.2, 4, -6, 6, [0], [-6, 6])), [])
        self.assertEqual(failed('KWSB-D-D30-V5-X12-T4', self.shaped(29.9, 5, 4, -14.95, 14.95, [-6, 6], [])), [])
        self.assertTrue(failed('KWSB-D-D30-V5-X12-T4', self.shaped(29.9, 12, 4, -14.95, 14.95, [-2.5, 2.5], [])), 'V and X swapped')
        low = -math.sqrt(14.5 ** 2 - 25)
        a = 'KWSB-A-D29-V10-T3'
        self.assertEqual(failed(a, self.shaped(29, 10, 3, -14.5, 14.5, [0], [-5, 5], low)), [])
        self.assertTrue(failed(a, self.shaped(29, 10, 3, -14.5, 14.5, [0], [-5, 5])), 'a closed slot keeps the full outline')
        up = self.shaped(29, 10, 3, -14.5, 14.5, [0], [-5, 5], -14.5)
        up[0]['bodies'][0]['bbox']['max'][1] = -low
        self.assertTrue(failed(a, up), 'slot opening toward +Y')


if __name__ == '__main__':
    unittest.main()
