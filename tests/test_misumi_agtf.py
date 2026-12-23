"""MISUMI toothed idlers: the printed values, the recipe rows, the check on the recipe's own shape and the two code readers."""
import copy
import csv
import dataclasses
import json
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from runtime.check import GAP
from tests import rhai_reader

ID = 'misumi.agtf.toothed-idler'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/toothed-idler'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['toothed-idler']
COMMANDS = json.loads((PKG / 'toothed-idler.recipe.json').read_text())['commands']
ROWS = {c['params']['name']: c['params']['values'] for c in COMMANDS if c['command'] == 'config.row'}

# 2019 US p.1425, typed from the page. Teeth and belt -> d, P.D., O.D., F, E, A, W, S, bearings, bearing, D, B, also offered in steel.
CENTER = """40GT2060 6 25.46 24.96 30 21 7 10.3 3.65 1 676 10 3 -
40GT2090 6 25.46 24.96 30 21 10 13.3 5.15 1 676 10 3 -
30GT3060 6 28.65 27.89 32 23 7.3 11 3 1 686 13 5 -
30GT3090 6 28.65 27.89 32 23 10.3 14 4.5 1 686 13 5 -
20GT5090 8 31.83 30.69 35 24 10.3 14 5.25 1 678 12 3.5 steel
20GT5120 8 31.83 30.69 35 24 13.3 17 5 2 678 12 3.5 steel
24GT5090 10 38.2 37.06 42 30 10.3 14 4.5 1 6800 19 5 steel
24GT5120 10 38.2 37.06 42 30 13.3 17 3.5 2 6800 19 5 steel
28GT5090 10 44.56 43.42 48 36 10.3 14 4.5 1 6800 19 5 steel
28GT5120 10 44.56 43.42 48 36 13.3 17 6 1 6800 19 5 steel
30GT5090 12 47.75 46.61 51 39 10.3 14 4.5 1 6801 21 5 steel
30GT5120 12 47.75 46.61 51 39 13.3 17 6 1 6801 21 5 steel"""
# Teeth and belt -> d, P.D., O.D., F, E, A, W, Dh, bearing, D, B, also offered in steel.
BOTH = """30GT2040 5 19.1 18.59 24 15 5 8.3 7 675 8 2.5 -
30GT2060 5 19.1 18.59 24 15 7 10.3 7 675 8 2.5 -
30GT2090 5 19.1 18.59 24 15 10 13.3 7 675 8 2.5 -
20GT3090 5 19.1 18.34 23 14 10.3 14 7 675 8 2.5 -
20GT3150 5 19.1 18.34 23 14 16.3 20 7 675 8 2.5 -
24GT3090 6 22.92 22.16 26 18 10.3 14 9 676 10 3 -
24GT3150 6 22.92 22.16 26 18 16.3 20 9 676 10 3 -
30GT3090 8 28.65 27.89 32 23 10.3 14 11 678 12 3.5 -
30GT3150 8 28.65 27.89 32 23 16.3 20 11 678 12 3.5 -
20GT5120 8 31.83 30.69 35 24 13.3 17 11 678 12 3.5 steel
20GT5150 8 31.83 30.69 35 24 16.3 20 11 678 12 3.5 steel
30GT5120 8 47.75 46.61 51 39 13.3 17 11 678 12 3.5 steel
30GT5150 12 47.75 46.61 51 39 16.3 20 18.5 6801 21 5 steel
32GT5120 12 50.93 49.79 55 42 13.3 17 18.5 6801 21 5 steel
32GT5150 12 50.93 49.79 55 42 16.3 20 18.5 6801 21 5 steel
36GT5120 15 57.3 56.16 61 49 13.3 17 21.5 6802 24 5 steel
36GT5150 15 57.3 56.16 61 49 16.3 20 21.5 6802 24 5 steel"""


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


class Built:
    """The replies SolidCraft gives for one recipe row, worked out from the recipe's own commands.

    Every solid turns about X and every edge of the profile is along X or across it, so a body is a set of (x, r) rectangles.
    """

    def __init__(self, key):
        values = {c['params']['name']: c['params']['expression'] for c in COMMANDS if c['command'] == 'parameters.add'}
        values.update({k.removeprefix('param:'): v for k, v in ROWS[key].items() if k.startswith('param:')})
        self.values = {k: float(v) for k, v in values.items() if k not in ('part_type', 'joined')}
        off = {k.removeprefix('suppress:') for k, v in ROWS[key].items() if k.startswith('suppress:') and v}
        self.bodies, profile = {}, None
        for c in COMMANDS:
            kind, p = c['command'], c['params']
            if kind == 'sketch.line':
                profile = [(self.at(x), self.at(r)) for x, r in p['points']]
            elif kind == 'solid.revolve':
                self.bodies[p['body_name']] = {'profile': profile, 'add': [], 'cut': []}
            elif kind == 'solid.cylinder' and p['name'] not in off:
                x = self.at(p['base'][0])
                box = (x, x + self.at(p['height']), 0, self.at(p['diameter']) / 2)
                if p['operation'] == 'new':
                    self.bodies[p['body_name']] = {'profile': None, 'add': [box], 'cut': []}
                else:
                    self.bodies[p['targets'][0]]['cut'].append(box)

    def at(self, value):
        return float(eval(str(value), {'__builtins__': {}}, self.values))

    def body(self, name):
        spec = self.bodies[name]
        profile, boxes = spec['profile'], spec['add'] + spec['cut']
        xs = sorted({round(v, 6) for b in boxes for v in b[:2]} | {round(x, 6) for x, _ in profile or []})
        rs = sorted({0.0} | {round(v, 6) for b in boxes for v in b[2:]} | {round(r, 6) for _, r in profile or []})

        def inside(x, r):
            within = any(b[0] < x < b[1] and b[2] <= r < b[3] for b in spec['add'])
            if profile:                                   # crossings of a ray toward larger r
                crossings = sum(1 for (x0, r0), (x1, r1) in zip(profile, profile[1:] + profile[:1])
                                if r0 == r1 and min(x0, x1) < x < max(x0, x1) and r0 > r)
                within = within or crossings % 2 == 1
            return within and not any(b[0] < x < b[1] and b[2] <= r < b[3] for b in spec['cut'])

        full = {(i, j) for i in range(len(xs) - 1) for j in range(len(rs) - 1)
                if inside((xs[i] + xs[i + 1]) / 2, (rs[j] + rs[j + 1]) / 2)}
        circles, radii = [], set()
        for i, x in enumerate(xs):
            for j, r in enumerate(rs):
                if r == 0:
                    continue
                a, b, c, d = ((i - 1, j - 1) in full, (i, j - 1) in full, (i - 1, j) in full, (i, j) in full)
                if not (a == b and c == d) and not (a == c and b == d):
                    circles.append((x, r))
                if (i, j - 1) in full and (i, j) not in full or (i, j) in full and (i, j - 1) not in full:
                    radii.add(r)
        low, high = min(xs[i] for i, _ in full), max(xs[i + 1] for i, _ in full)
        widest = max(rs[j + 1] for _, j in full)
        box = {'name': name, 'closed': True, 'bbox': {'min': [low, -widest, -widest], 'max': [high, widest, widest]}}
        faces = [{'cylinder': {'origin': [0, 0, 0], 'axis': [1, 0, 0], 'radius': r}} for r in sorted(radii)]
        edges = [{'start': [x, r, 0], 'mid': [x, 0, r], 'end': [x, -r, 0]} for x, r in circles]
        return box, faces, edges

    def replies(self, mirrored=False):
        bodies, faces, edges = [], {}, {}
        for name in self.bodies:
            body, faces[name], edges[name] = self.body(name)
            if mirrored:
                width = self.values['width']
                low, high = body['bbox']['min'][0], body['bbox']['max'][0]
                body['bbox']['min'][0], body['bbox']['max'][0] = width - high, width - low
                edges[name] = [{k: [width - v[0], *v[1:]] for k, v in e.items()} for e in edges[name]]
            bodies.append(body)
        if mirrored and len(self.bodies) == 3:            # the names follow the place: Bearing 1 is the left one
            faces['Bearing 1'], faces['Bearing 2'] = faces['Bearing 2'], faces['Bearing 1']
            bodies[1]['name'], bodies[2]['name'] = 'Bearing 2', 'Bearing 1'
        return {'bodies': bodies}, faces, edges


def failed(part, key=None, mirrored=False):
    rows = checker.evaluate(part, *Built(key or part.key).replies(mirrored))
    return {r[1] for r in rows.rows if not r[0] and r[0] != GAP}


class Printed(unittest.TestCase):
    def rows(self, text, names, letter):
        lines = [line.split() for line in text.splitlines()]
        self.assertEqual({letter + line[0] for line in lines}, {k for k in cat.SIZES if k.startswith(letter)})
        for line in lines:
            row = cat.SIZES[letter + line[0]]
            self.assertEqual([float(row[n]) for n in names], [float(v) for v in line[1:-1]], line[0])
            self.assertEqual(row['steel'], 'yes' if line[-1] == 'steel' else 'no', line[0])

    def test_center_bearing_table(self):
        self.rows(CENTER, ('d', 'pd', 'od', 'F', 'E', 'A', 'W', 'S', 'n', 'bearing', 'D', 'B'), 'C')

    def test_both_sides_table(self):
        self.rows(BOTH, ('d', 'pd', 'od', 'F', 'E', 'A', 'W', 'Dh', 'bearing', 'D', 'B'), 'W')

    def test_the_letters_add_up(self):
        for key, r in cat.SIZES.items():
            if key.startswith('C'):
                self.assertAlmostEqual(r['n'] * r['B'] + 2 * r['S'], r['W'], msg=key)
            else:
                self.assertTrue(r['d'] < r['Dh'] < r['D'], key)
            self.assertTrue(r['D'] < r['E'] < r['od'] < r['F'], key)
            self.assertAlmostEqual(r['pd'], r['teeth'] * int(r['belt'][2]) / 3.14159265, delta=.006, msg=key)
            self.assertGreater((r['W'] - r['A']) / 2, cat.APPEARANCE['flange_t'], key)

    def test_codes_file_is_every_offered_code(self):
        listed = {c.code for c in GEN.codes() if c.valid}
        self.assertEqual(listed, {cat.printed(t, k) for t in cat.TYPES for k in cat.SIZES if cat.offered(t, k)})
        self.assertEqual(len(listed), 45)


class Shape(unittest.TestCase):
    def test_every_offered_code_passes_its_check(self):
        for code in (c.code for c in GEN.codes() if c.valid):
            self.assertEqual(failed(GEN.parse(code)), set(), code)

    def test_a_mirrored_center_bearing_fails(self):
        for key in (k for k in cat.SIZES if k.startswith('C')):
            part = GEN.parse(cat.printed('AGTF', key))
            self.assertIn('right opening: as wide as the bearing', failed(part, mirrored=True), key)

    def test_a_mirrored_two_sided_idler_is_the_same_part(self):
        self.assertEqual(failed(GEN.parse('AGTFW30-GT2060-5'), mirrored=True), set())

    def test_a_wrong_printed_value_fails(self):
        for code, names in (('AGTF40GT2060', 'd od F E A W S D B'), ('AGTF20GT5120', 'd od F E A W S D B'),
                            ('AGTFW30-GT2060-5', 'd od F E A W Dh D B')):
            part = GEN.parse(code)
            for name in names.split():
                wrong = dataclasses.replace(part, **{name: getattr(part, name) + .2})
                self.assertTrue(failed(wrong), f'{code} {name}')

    def test_swapped_letters_fail(self):
        part = GEN.parse('AGTFW30-GT5150-12')
        for a, b in (('D', 'Dh'), ('E', 'od'), ('A', 'W'), ('d', 'B')):
            wrong = dataclasses.replace(part, **{a: getattr(part, b), b: getattr(part, a)})
            self.assertTrue(failed(wrong), f'{a} {b}')
        part = GEN.parse('AGTF40GT2090')
        self.assertTrue(failed(dataclasses.replace(part, S=part.B, B=part.S)))

    def test_the_wrong_row_fails(self):
        self.assertIn('W from end face to end face', failed(GEN.parse('AGTF40GT2060'), key='C40GT2090'))


class Codes(unittest.TestCase):
    def same(self, code):
        theirs, ours = solidcraft(code), python(code)
        self.assertEqual(theirs, ours, code)
        return ours

    def test_refusals_state_the_reason(self):
        for code, words in {
                'AGTF20GT2060': 'listed for AGTF with 2GT belts: AGTF40GT2060, AGTF40GT2090',
                'BGTF20GT2060': 'no 2GT size is offered as BGTF',
                'BGTF40GT2060': 'did you mean AGTF40GT2060?',
                'AGTF30GT2060': 'did you mean AGTFW30-GT2060-5?',
                'AGTFW40-GT2060-6': 'did you mean AGTF40GT2060?',
                'AGTF40GT2060-6': 'no shaft diameter',
                'AGTFW30-GT2060': 'did you mean AGTFW30-GT2060-5?',
                'AGTFW20-GT3090-4': 'the shaft diameter of this size is 5 mm',
                'AGTFW30GT2060-5': 'did you mean AGTFW30-GT2060-5?',
                'AGTFW30-GT20605': 'did you mean AGTFW30-GT2060-5?',
                'AGTF40-GT2060': 'did you mean AGTF40GT2060?',
                'AGTF40GT2060-NFC': 'are not modeled',
                'BGTFW20-GT5120-8-FC33.5': 'without one the code is BGTFW20-GT5120-8',
                'AGTF20YU8150': '8YU belts are not modeled',
                'AGTF40GT2060X': 'is not a MISUMI toothed idler ordering code'}.items():
            number, message = self.same(code)
            self.assertIsNone(number, code)
            self.assertIn(words, message, code)

    def test_one_spelling_per_part(self):
        for code in ('AGTF40GT2060', 'agtf-40gt2060', 'AGTF 40GT2060'):
            self.assertEqual(self.same(code), ('AGTF40GT2060', None))
        for code in (c.code for c in GEN.codes() if c.valid):
            self.assertEqual(self.same(code), (code, None))
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['joined'], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1425)
        for _ in range(900):
            code = (rng.choice(list(cat.TYPES)) + rng.choice(['', '', '-']) + rng.choice(['20', '24', '30', '40', '7', '300'])
                    + rng.choice(['', '', '-']) + rng.choice(['GT', 'GT', 'YU', 'XL']) + rng.choice(['2060', '2040', '3090', '5120', '8150', '206'])
                    + rng.choice(['', '', '-5', '-8', '-12', '-5-NFC', '-FC35', '-LFC', '-X', '5', '-005']))
            at = rng.randrange(4, len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-GW0.5') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'ordering code', code)
                continue
            self.assertEqual(theirs, ours, code)
            if ours[1] and (meant := re.search(r'did you mean (\S+)\?$', ours[1])):
                self.assertEqual(self.same(meant[1]), (meant[1], None), code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('AGTF40GT2060', 'BGTFW36-GT5150-15'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('toothed-idler').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in COMMANDS if c['command'] == 'parameters.add'])
        self.assertEqual(set(ROWS), set(cat.SIZES))


if __name__ == '__main__':
    unittest.main()
