"""MISUMI configurable metal washers: the printed rules, the check against what the recipe's commands draw, the two code readers."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import model, recipe_static, registry
from tests import rhai_reader

ID = 'misumi.fws.metal-washer'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['metal-washer']
RECIPE = json.loads((GEN.dir / 'parametric/metal-washer/metal-washer.recipe.json').read_text())['commands']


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


def drawn(code, change=None):
    """What the recipe's commands draw with the row and parameters the reader gives for `code`: a description of the solid."""
    reply = READER.parse(code)[0]
    values = {}

    def at(e):
        if isinstance(e, list):
            return [at(v) for v in e]
        if not isinstance(e, str):
            return float(e)
        return eval(e, {'__builtins__': {}}, values)
    for c in RECIPE:
        p = c['params']
        if c['command'] == 'parameters.add' and p['unit'] == 'mm':
            values[p['name']] = float(reply['parameters'].get(p['name'], p['expression']))
    values.update(change or {})
    row = next(c['params']['values'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    off = {k.removeprefix('suppress:') for k, v in row.items() if v}
    solid = {'R': 0, 'T': 0, 'r': 0, 'chamfers': {}, 'boxes': {}}
    sketches, lines = {}, []
    for c in RECIPE:
        command, p = c['command'], c['params']
        if command == 'sketch.create':
            name, lines = p['name'], []
        elif command == 'sketch.line':
            lines.append(p['points'])
        elif command == 'sketch.finish':
            sketches[name] = [[x, -y] for x, y in (at(lines[0][0]), at(lines[0][1]), at(lines[1][1]))]     # XZ: sketch y is -Z
        elif p.get('name') in off:
            continue
        elif command == 'solid.cylinder':
            if p['operation'] == 'new':
                solid['R'], solid['T'] = at(p['diameter']) / 2, at(p['height'])
            else:
                solid['r'] = at(p['diameter']) / 2
        elif command == 'solid.revolve':
            solid['chamfers'][p['name']] = sketches[p['sketch']]
        elif command == 'solid.box':
            x, y, _ = at(p['corner'])
            solid['boxes'][p['name']] = (x, x + at(p['length']), y, y + at(p['width']))
    return solid


def profile(solid, z):
    """(outer radius, hole radius) of the section at height z, from the chamfer cuts' sloping lines."""
    outer, hole = solid['R'], solid['r']
    for name, (a, b, _) in solid['chamfers'].items():
        x = a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1])          # the cut's line at this height
        if name.startswith('Cc'):
            outer = min(outer, x)
        else:
            hole = max(hole, x)
    return outer, hole


def area(solid, z, n=4000):
    outer, hole = profile(solid, z)
    if not solid['boxes']:
        return math.pi * (outer * outer - hole * hole)

    def circle_part(radius, cut):
        total = 0
        low, high = -radius, radius
        for x0, x1, y0, y1 in solid['boxes'].values():
            if y1 - y0 > 2 * outer:                                     # a flat: the box covers the whole height of the circle
                if x0 < -outer / 2 and x1 < 0:
                    low = max(low, x1)
                elif x0 > 0:
                    high = min(high, x0)
        step = (high - low) / n
        for i in range(n):
            x = low + (i + .5) * step
            total += 2 * math.sqrt(max(radius * radius - x * x, 0)) * step
        return total
    out = circle_part(outer, None) - math.pi * hole * hole
    if 'Keyway' in solid['boxes']:
        x0, x1, _, top = solid['boxes']['Keyway']
        step = (x1 - x0) / n
        out -= sum((top - math.sqrt(hole * hole - (x0 + (i + .5) * step) ** 2)) * step for i in range(n))
    return out


def edge(a, m, b):
    return {'start': list(a), 'mid': list(m), 'end': list(b)}


def measured(solid):
    T, R = solid['T'], solid['R']
    flats = [x1 if x1 < 0 else x0 for name, (x0, x1, _, _) in solid['boxes'].items() if name.startswith('Flat')]
    heights = {0, T}
    for name, (a, b, _) in solid['chamfers'].items():
        target = R if name.startswith('Cc') else solid['r']
        heights.add(a[1] + (b[1] - a[1]) * (target - a[0]) / (b[0] - a[0]))
    heights = sorted(heights)
    volume = sum((area(solid, a) + 4 * area(solid, (a + b) / 2) + area(solid, b)) * (b - a) / 6 for a, b in zip(heights, heights[1:]))
    edges = []
    for z in heights:
        for radius in profile(solid, z):
            if radius > 0:
                edges.append(edge((-radius, 0, z), (0, -radius, z), (radius, 0, z)))
    corners = []
    for x in flats:
        y = math.sqrt(R * R - x * x)
        corners += [(x, y), (x, -y)]
    if 'Keyway' in solid['boxes']:
        x0, x1, _, top = solid['boxes']['Keyway']
        corners += [(x, y) for x in (x0, x1) for y in (top, math.sqrt(solid['r'] ** 2 - x * x))]
    edges += [edge((x, y, 0), (x, y, T / 2), (x, y, T)) for x, y in corners]
    lo, hi = [-R, -R, 0], [R, R, T]
    for x in flats:
        if x < 0:
            lo[0] = x
        else:
            hi[0] = x
    return {'bodies': [{'closed': True, 'bbox': {'min': lo, 'max': hi}, 'volume_mm3': volume}]}, edges


def failed(code, shape=None, part=None):
    measurement, edges = shape or measured(drawn(code))
    return {r[1] for r in checker.evaluate(part or GEN.parse(code), measurement, edges).rows if not r[0]}


def mirrored(shape, axis, height):
    measurement, edges = json.loads(json.dumps(shape))

    def turn(p):
        p = list(p)
        p[axis] = (height if axis == 2 else 0) - p[axis]
        return p
    box = measurement['bodies'][0]['bbox']
    a, b = turn(box['min']), turn(box['max'])
    box['min'], box['max'] = [min(v) for v in zip(a, b)], [max(v) for v in zip(a, b)]
    return measurement, [{k: turn(v) for k, v in e.items()} for e in edges]


VALID = [line.code for line in GEN.codes() if line.valid]


class Printed(unittest.TestCase):
    def test_types(self):
        standard = 'FWS FWSSC FWSSB FWSSM FWSSR FWSA FWSSA FWSSAB FWSBB FWSSS FWSSSR FWSUS'.split()
        precision = 'FWAS FWASC FWASB FWASM FWASR FWSAA FWASA FWASS FWASSR FWASU'.split()
        self.assertEqual(sorted(cat.TYPES), sorted(standard + precision))
        self.assertEqual({k for k, r in cat.TYPES.items() if r['d_max'] == 30}, {'FWSUS', 'FWASU'})
        self.assertEqual({k for k, r in cat.TYPES.items() if r['d_max'] == 60}, {'FWSAA', 'FWASA', 'FWASS', 'FWASSR'})
        self.assertEqual({k for k, r in cat.TYPES.items() if r['t_min'] == 2}, {'FWSA', 'FWSSA', 'FWSSAB', 'FWSBB', 'FWSUS', 'FWSAA', 'FWASA', 'FWASU'})
        self.assertEqual({k for k, r in cat.TYPES.items() if r['wall'] == 'al'}, {'FWSA', 'FWSSA', 'FWSSAB'})
        self.assertEqual({k for k, r in cat.TYPES.items() if r['wall'] == 'none'}, set(precision))

    def test_wall_conditions_at_their_limits(self):
        for typ, d, most in [('FWS', 5, 3), ('FWS', 60, 58), ('FWS', 61, 57), ('FWSA', 10, 8), ('FWSA', 10.5, 6.5), ('FWSA', 30, 26),
                             ('FWSA', 31, 25), ('FWSA', 61, 53), ('FWSA', 81, 71)]:
            t = 5
            self.assertIsNone(python(f'{typ}-D{d}-V{most}-T{t}')[1], (typ, d))
            self.assertIn('too little wall', python(f'{typ}-D{d}-V{most + .5}-T{t}')[1], (typ, d))

    def test_no_borrowed_limit(self):
        """p.2311 prints no D/V condition for the precision grade and only WVE>13 for WVE: under D is all that is asked."""
        for code in ('FWAS-D20-V19.5-T2', 'FWSAA-D60-V59.5-T2', 'FWAS-D100-V90-T5', 'FWS-D20-V5-T5-WVE19.9', 'FWS-D100-V5-T5-WVE95'):
            self.assertIsNone(python(code)[1], code)
        self.assertIn('not smaller than D', python('FWAS-D20-V20-T2')[1])
        self.assertIn('not smaller than D', python('FWS-D20-V5-T5-WVE20')[1])

    def test_pairs_of_alterations(self):
        for code in ('FWS-D30-V10-T5-KC-DKC', 'FWS-D30-V10-T5-VKC-SC9', 'FWS-D20-V10-T6-CC1-HKC', 'FWS-D30-V15-T5-DKC-WVE15.2'):
            self.assertIsNone(python(code)[1], code)
            self.assertEqual(failed(code), set(), code)
        for code, words in (('FWS-D30-V10-T5-DKC-HKC', 'both set'), ('FWS-D30-V10-T5-KC-KC', 'written twice'),
                            ('FWS-D30-V10-T5-SC9-KC', 'not modeled'), ('FWS-D30-V15-T5-VKC-WVE15.2', 'cannot be used with VKC'),
                            ('FWS-D30-V10-T5-DKC-WVE25', 'DKC needs D-V 6')):
            self.assertIn(words, python(code)[1], code)
            self.assertEqual(solidcraft(code), python(code), code)

    def test_thickness_ranges(self):
        for code, ok in [('FWS-D60-V0-T1', True), ('FWS-D61-V0-T4.9', False), ('FWS-D61-V0-T5', True), ('FWS-D20-V0-T10', True),
                         ('FWS-D20-V0-T10.1', False), ('FWS-D20-V0-T2.35', False), ('FWSBB-D20-V0-T1.9', False), ('FWSBB-D20-V0-T2', True)]:
            self.assertEqual(python(code)[1] is None, ok, code)

    def test_keyway_table(self):
        for v, b, t in [(8, 3, 2), (10.5, 3, 2), (11, 4, 2.5), (13, 5, 3), (18, 6, 3.5), (23, 8, 4), (31, 10, 4), (39, 12, 4), (43, 14, 4.5),
                        (44, 14, 4.5)]:
            part = GEN.parse(f'FWS-D60-V{v}-T5-KC')
            self.assertEqual((part.key_b, part.key_t), (b, t), v)


class Shape(unittest.TestCase):
    def test_every_code_of_codes_txt_passes(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_every_row_has_a_code(self):
        rows = {c['params']['name'] for c in RECIPE if c['command'] == 'config.row'}
        self.assertEqual({READER.parse(code)[0]['configuration'] for code in VALID}, rows)

    def test_the_mirror_image_fails(self):
        for code, axis in [('FWS-D30-V10-T5-SC9', 0), ('FWS-D30-V10-T5-KC', 1), ('FWS-D14-V5-T6-CC1', 2), ('FWS-D16-V6-T6-CV1', 2)]:
            shape = measured(drawn(code))
            self.assertTrue(failed(code, mirrored(shape, axis, GEN.parse(code).t)), code)

    def test_swapped_letters_fail(self):
        for code, first, second in [('FWSSC-D71-V50-T10', 'd', 'bore'), ('FWSSC-D71-V50-T10', 'bore', 't'), ('FWASB-D15.5-V5.5-T2.6', 'd', 't'),
                                    ('FWS-D30-V10-T5-KC', 'key_b', 'key_t')]:
            part = GEN.parse(code)
            a, b = getattr(part, first), getattr(part, second)
            setattr(part, first, b)
            setattr(part, second, a)
            try:
                bad = failed(code, part=part)
            except ValueError:                      # the swapped sizes are not even a shape
                continue
            self.assertTrue(bad, f'{code} {first} <-> {second}')

    def test_wrong_recipe_values_fail(self):
        for code, name, value in [('FWSSC-D71-V50-T10', 'outer', 70.8), ('FWSSC-D71-V50-T10', 'bore', 50.2), ('FWSSC-D71-V50-T10', 'thick', 9.9),
                                  ('FWS-D20-V0-T6-SC5', 'flat', 6), ('FWS-D30-V10-T5-WSC20', 'flat', 11), ('FWS-D30-V10-T5-KC', 'key_t', 2.5),
                                  ('FWS-D30-V10-T5-KC', 'key_b', 4), ('FWS-D14-V5-T7-WCC1', 'chamfer', .5), ('FWS-D18-V7-T7-WCV1', 'chamfer', 1.5)]:
            self.assertTrue(failed(code, measured(drawn(code, {name: value}))), f'{code} {name}={value}')

    def test_one_chamfer_is_not_two(self):
        self.assertTrue(failed('FWS-D14-V5-T7-WCC1', measured(drawn('FWS-D14-V5-T6-CC1'))))
        self.assertTrue(failed('FWS-D14-V5-T6-CC1', measured(drawn('FWS-D14-V5-T7-WCC1'))))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_the_printed_examples(self):
        self.assertEqual(self.same('FWSSC-D71-V50.0-T10.0'), ('FWSSC-D71-V50-T10', None))
        self.assertEqual(self.same('FWASB-D15.5-V5.5-T2.6'), ('FWASB-D15.5-V5.5-T2.6', None))
        self.assertEqual(self.same('FWASS-D20-V10-T5-VKC'), ('FWASS-D20-V10-T5-VKC', None))

    def test_codes_txt(self):
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
                self.assertEqual(self.same(code), (None, message))
            elif line and not line.startswith('#'):
                self.assertIsNone(self.same(line)[1], line)

    def test_both_readers_agree_on_random_codes(self):
        rng = random.Random(2310)
        sizes = ['0', '1', '2', '2.0', '2.6', '3', '4', '5.5', '8', '10', '10.5', '13.1', '15.2', '16', '16.5', '20', '20.5', '21', '30', '31',
                 '43', '44', '45', '60', '61', '71', '81', '90', '100', '101', '5.25', '05', '1.', '1000']
        alterations = ['KC', 'SC5', 'SC10', 'SC', 'WSC12', 'WSC40', 'VKC', 'DKC', 'HKC', 'CC1', 'WCC1.5', 'CV0.5', 'WCV1', 'CC', 'CC1.2',
                       'WVE15.2', 'WVE13', 'WVE', 'XX', 'KC1', 'sc9', 'SC9.0']
        for _ in range(4000):
            typ = rng.choice([*cat.TYPES, 'fws', 'FWASSA', 'FW'])
            d, v, t = (rng.choice(sizes) for _ in range(3))
            code = f'{typ}-D{d}-V{v}-T{t}' + ''.join('-' + rng.choice(alterations) for _ in range(rng.choice([0, 0, 1, 1, 2, 3])))
            if rng.random() < .05:
                code = code.replace('-', rng.choice(['', ' ', '_']), 1)
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertEqual(ours[1], cat.NOT_A_CODE, code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_no_code_of_another_generator(self):
        for code in ('FWSSC-D30-V10-T5', 'FWASU-D30-V10-T2'):
            self.assertEqual(registry.find(code).id, ID)

class Spelling(unittest.TestCase):
    def test_the_check_reaches_the_body_under_another_spelling_of_the_code(self):
        # the inserted body keeps the recipe's name; the check once asked for one named after the canonical code
        asked, real = [], checker.run_measure

        def measure(sc_path, commands, out, name):
            asked.extend(c['params']['body'] for c in commands if 'body' in c['params'])
            raise SystemExit('stop before measuring')

        checker.run_measure = measure
        try:
            for code in ('FWSSC-D71-V50.0-T10.0', 'FWSSC-D71-V50-T10'):
                with self.assertRaises(SystemExit):
                    model.spec_check(GEN, GEN.parse(code), Path('x.sc'), Path('.'), 'Washer', code)
        finally:
            checker.run_measure = real
        self.assertEqual(asked, ['Washer'] * 2)
        self.assertEqual(GEN.parse('FWSSC-D71-V50.0-T10.0').code, 'FWSSC-D71-V50-T10')


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('metal-washer').items():
            with (GEN.dir / 'parametric/metal-washer/tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(GEN.dir / 'parametric/metal-washer'), [])


if __name__ == '__main__':
    unittest.main()
