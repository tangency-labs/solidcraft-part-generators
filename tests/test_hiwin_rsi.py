"""HIWIN RSI ball screws, ground round single nut with keyway and internal ball return: the printed values, the check on the recipe's own shape, wrong shapes, and the two code readers."""
import copy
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
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'hiwin.rsi.ball-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGN = GEN.dir / 'parametric' / 'rsi-ball-screw'
READER = rhai_reader.readers(GEN.dir)['rsi-ball-screw']
RECIPE = json.loads((DESIGN / 'rsi-ball-screw.recipe.json').read_text())['commands']
CODES = ('R32-10T4-RSI', 'R32-10T4-RSI-800-1000-0.018', 'R16-5T3-RSI-200-300-0.008')
ROWS = {c['params']['name']: c['params']['values'] for c in RECIPE if c['command'] == 'config.row'}

# HIWIN S99TE22-2009 pp.70-71, as printed: D, L, K, W, H, K1.
TABLE = {
    '16-2T4': (25, 25, 20, 3, 1.8, 2.5), '16-5T3': (30, 40, 20, 3, 1.8, 10), '16-5T4': (30, 46, 20, 3, 1.8, 13),
    '20-5T3': (34, 41, 20, 3, 1.8, 10.5), '20-5T4': (34, 48, 20, 3, 1.8, 14), '20-6T3': (36, 46, 20, 4, 2.5, 13),
    '20-6T4': (36, 56, 25, 4, 2.5, 15.5), '25-5T3': (40, 41, 20, 4, 2.5, 10.5), '25-5T4': (40, 48, 20, 4, 2.5, 14),
    '25-6T3': (42, 46, 20, 4, 2.5, 13), '25-6T4': (42, 56, 25, 4, 2.5, 15.5), '32-5T3': (48, 41, 20, 4, 2.5, 10.5),
    '32-5T4': (48, 48, 20, 4, 2.5, 14), '32-5T6': (48, 61, 25, 4, 2.5, 18), '32-6T3': (50, 46, 20, 5, 3, 13),
    '32-6T4': (50, 56, 25, 5, 3, 15.5), '32-6T6': (50, 70, 32, 5, 3, 19), '32-8T3': (52, 59, 25, 5, 3, 17),
    '32-8T4': (52, 70, 25, 5, 3, 22.5), '32-10T3': (56, 68, 25, 6, 3.5, 21.5), '32-10T4': (56, 79, 32, 6, 3.5, 23.5),
    '40-5T4': (54, 48, 20, 4, 2.5, 14), '40-5T6': (54, 61, 25, 4, 2.5, 18), '40-6T4': (56, 56, 25, 5, 3, 15.5),
    '40-6T6': (56, 70, 32, 5, 3, 19), '40-8T4': (60, 70, 25, 5, 3, 22.5), '40-8T6': (60, 91, 40, 5, 3, 25.5),
    '40-10T3': (65, 68, 25, 6, 3.5, 21.5), '40-10T4': (65, 79, 32, 6, 3.5, 23.5), '50-5T4': (65, 48, 20, 4, 2.5, 14),
    '50-5T6': (65, 61, 25, 4, 2.5, 18), '50-6T4': (68, 56, 25, 5, 3, 15.5), '50-6T6': (68, 70, 32, 5, 3, 19),
    '50-8T4': (70, 70, 32, 5, 3, 19), '50-8T6': (70, 91, 40, 5, 3, 25.5), '50-10T3': (74, 68, 32, 6, 3.5, 18),
    '50-10T4': (74, 79, 32, 6, 3.5, 23.5), '50-10T6': (74, 102, 40, 6, 3.5, 31), '50-12T3': (78, 82, 40, 6, 3.5, 21),
    '50-12T4': (78, 95, 40, 6, 3.5, 27.5), '63-6T4': (80, 56, 25, 6, 3.5, 15.5), '63-6T6': (80, 70, 32, 6, 3.5, 19),
    '63-8T4': (82, 70, 32, 6, 3.5, 19), '63-8T6': (82, 91, 40, 6, 3.5, 25.5), '63-10T4': (88, 79, 32, 8, 4, 23.5),
    '63-10T6': (88, 102, 40, 8, 4, 31), '63-12T4': (92, 95, 40, 8, 4, 27.5), '63-12T6': (92, 123, 50, 8, 4, 36.5),
    '80-10T4': (105, 79, 32, 8, 4, 23.5), '80-10T6': (105, 102, 40, 8, 4, 31), '80-12T4': (110, 95, 40, 8, 4, 27.5),
    '80-12T6': (110, 123, 50, 8, 4, 36.5), '80-16T3': (115, 106, 40, 10, 5, 33), '80-16T4': (115, 124, 50, 10, 5, 37),
    '80-20T3': (115, 126, 50, 10, 5, 38), '80-20T4': (115, 149, 63, 10, 5, 43), '100-12T4': (130, 95, 40, 8, 4, 27.5),
    '100-12T6': (130, 123, 50, 8, 4, 36.5), '100-16T4': (135, 124, 50, 10, 5, 37), '100-16T6': (135, 161, 63, 10, 5, 49),
    '100-20T4': (135, 149, 63, 10, 5, 43),
}

REFUSED_ALONE = {'16-2T4'}  # in the table, and refused: the second nut diameter could not be confirmed


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    got = READER.parse(code)
    if got is None:
        return None, 'no template'
    return (got[0]['properties']['part_number'], None) if got[1] is None else got


def switched_off(values):
    """The features the rules of the recipe switch off for these parameter values."""
    out = set()
    for command in RECIPE:
        for rule in command['params']['rules'] if command['command'] == 'config.rule' else ():
            test, meet = rule['condition'], True
            if test['type'] == 'not':
                test, meet = test['condition'], False
            assert test['operator'] == 'eq'
            if (values[test['parameter']] == float(test['expression'])) == meet:
                (out.add if rule['effect']['value'] else out.discard)(rule['effect']['feature'])
    return out


def build(code, **changed):
    """The replies the recipe's own commands give for `code`: measurement, faces, edges, threads. `changed` overrides parameters."""
    reply = READER.parse(code)[0]
    row = ROWS[reply['configuration']]
    given = {k[6:]: v for k, v in row.items() if k.startswith('param:')}
    given.update(reply['parameters'])
    given.update(changed)
    values = {'sqrt': math.sqrt}

    def at(v):
        return [at(x) for x in v] if isinstance(v, list) else float(eval(v, {'__builtins__': {}}, values)) if isinstance(v, str) else float(v)
    for command in RECIPE:
        p = command['params']
        if command['command'] == 'parameters.add':
            raw = given.get(p['name'], p['expression'])
            values[p['name']] = raw if p['unit'] == 'text' else at(raw)
    off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v} | switched_off(values)
    disks, bores, faces, edges, threads, holes, boxes = {}, {}, {}, {}, [], [], []

    def ring(body, x, r, y=0.0, z=0.0):
        edges[body].append({'start': [x, y, z + r], 'mid': [x, y + r, z], 'end': [x, y, z - r]})

    for command in RECIPE:
        kind, p = command['command'], command['params']
        if p.get('name') in off or kind not in ('solid.cylinder', 'solid.box', 'solid.thread'):
            continue
        if kind == 'solid.thread':
            pick, = p['faces']
            assert pick['body'] == 'Nut' and p['from'][2] >= 1000
            top = values['flange_d'] / 2
            threads.append({'designation': p['designation'], 'axis': [0, 0, 1], 'axis_point': [at('nut_x+oil_x'), 0, 0],
                            'start': top - at(p['length']), 'end': top})
            continue
        body = p['body_name'] if p['operation'] == 'new' else p['targets'][0]
        faces.setdefault(body, [])
        edges.setdefault(body, [])
        if kind == 'solid.box':
            boxes.append((p['name'], at(p['corner']), [at(p[k]) for k in ('length', 'width', 'height')]))
            continue
        base, r, height = at(p['base']), at(p['diameter']) / 2, at(p['height'])
        axis = 'XYZ'.index(p['axis'])
        faces[body].append({'cylinder': {'radius': r, 'origin': base, 'axis': [int(i == axis) for i in range(3)]}})
        if axis == 2:
            holes.append((p['name'], base, r, height))
        elif p['operation'] == 'cut' and max(map(abs, base[1:])) < 1e-9:
            bores[body] = r
        elif p['operation'] == 'cut':
            holes.append((p['name'], base, r, height))
        else:
            disks.setdefault(body, []).append((base[0], base[0] + height, r))

    measured = []
    for body, parts in disks.items():
        stations = sorted({round(x, 9) for a, b, _ in parts for x in (a, b)})
        outer = [max(r for a, b, r in parts if a < (x + y) / 2 < b) for x, y in zip(stations, stations[1:])]
        for i, x in enumerate(stations):
            sides = {outer[j] for j in (i - 1, i) if 0 <= j < len(outer)}
            if len(sides) == 2 or i in (0, len(outer)):            # a step or an end face
                for r in sides:
                    ring(body, x, r)
            if i in (0, len(outer)) and body in bores:
                ring(body, x, bores[body])
        big = max(outer)
        low, high = [stations[0], -big, -big], [stations[-1], big, big]
        inner = bores.get(body, 0)
        volume = sum(math.pi * (r * r - inner * inner) * (b - a) for r, a, b in zip(outer, stations, stations[1:]))
        measured.append({'name': body, 'closed': True, 'bbox': {'min': low, 'max': high}, 'volume_mm3': volume})
    nut = next(b for b in measured if b['name'] == 'Nut')
    (_, (x1, _, floor), r, _), (_, (x2, _, _), _, _) = holes
    (_, corner, (length, width, _)), = boxes
    assert corner == [x1, -width / 2, floor] and abs(x1 + length - x2) < 1e-9 and abs(width - 2 * r) < 1e-9
    top = math.sqrt((values['nut_d'] / 2) ** 2 - r * r)
    for z in (floor, top):
        for y in (-r, r):
            edges['Nut'].append({'start': [x1, y, z], 'mid': [(x1 + x2) / 2, y, z], 'end': [x2, y, z]})
    for x, out in ((x1, -1), (x2, 1)):
        edges['Nut'].append({'start': [x, -r, floor], 'mid': [x + out * r, 0, floor], 'end': [x, r, floor]})
    return {'bodies': measured}, faces, edges, threads


def failures(code, geometry):
    return {r[1] for r in checker.evaluate(GEN.parse(code), *geometry).rows if not r[0]}


def moved(geometry, change, only=None):
    """The replies with every point p of the bodies in `only` (all without it) at change(p)."""
    measurement, faces, edges, threads = copy.deepcopy(geometry)
    use = lambda name: only is None or name in only
    for body in filter(lambda b: use(b['name']), measurement['bodies']):
        ends = [change(body['bbox'][k]) for k in ('min', 'max')]
        body['bbox'] = {'min': [min(v) for v in zip(*ends)], 'max': [max(v) for v in zip(*ends)]}
    for name in filter(use, faces):
        for face in faces[name]:
            c = face['cylinder']
            origin, tip = change(c['origin']), change([a + b for a, b in zip(c['origin'], c['axis'])])
            face['cylinder'] = {'radius': c['radius'], 'origin': origin, 'axis': [b - a for a, b in zip(origin, tip)]}
    for name in filter(use, edges):
        edges[name] = [{k: change(p) for k, p in e.items()} for e in edges[name]]
    for thread in threads if use('Nut') else ():
        origin, tip = change(thread['axis_point']), change([a + b for a, b in zip(thread['axis_point'], thread['axis'])])
        thread.update(axis_point=origin, axis=[b - a for a, b in zip(origin, tip)])
    return measurement, faces, edges, threads


class Printed(unittest.TestCase):
    def test_table(self):
        names = 'nut_d nut_l key_l key_w key_h key_x'.split()
        self.assertEqual({k: tuple(r[n] for n in names) for k, r in cat.SIZES.items()}, TABLE)
        for size, row in cat.SIZES.items():
            d, model = size.split('-')
            self.assertEqual((str(row['d']), f"{row['lead']:g}"), (d, re.split('[BCT]', model)[0]), size)

    def test_the_printed_chain_of_the_keyway_closes(self):
        for size, row in cat.SIZES.items():
            self.assertAlmostEqual(2 * row['key_x'] + row['key_l'], row['nut_l'], msg=size)


class Shape(unittest.TestCase):
    def fails(self, code, geometry, *names):
        found = failures(code, geometry)
        for name in names:
            self.assertTrue(any(f.startswith(name) for f in found), (code, name, sorted(found)))

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failures(line.code, build(line.code)), set())

    def test_a_keyway_on_the_wrong_side_fails(self):
        """The nut is its own mirror image from end to end; the keyway's side is chosen as +Z."""
        for code in CODES:
            self.fails(code, moved(build(code), lambda p: [p[0], p[1], -p[2]], only=('Nut',)), 'keyway opens on the +Z side', 'H: keyway depth')
            self.fails(code, moved(build(code), lambda p: [p[0], -p[2], p[1]], only=('Nut',)), 'round ends of the keyway')

    def test_swapped_letters_fail(self):
        """Two numbers of a row exchanged in the recipe: the check names the feature."""
        code = 'R32-10T4-RSI-800-1000-0.018'
        n = cat.SIZES['32-10T4']
        for changed, name in (
                (dict(key_l=n['key_x'], key_x=n['key_l']), 'K: keyway length'),
                (dict(key_l=n['key_x'], key_x=n['key_l']), 'K1: left end face'),
                (dict(key_w=n['key_h'], key_h=n['key_w']), 'W: keyway width'),
                (dict(key_w=n['key_h'], key_h=n['key_w']), 'H: keyway depth'),
                (dict(key_l=n['key_l'] - n['key_w']), 'K: keyway length'),                  # K read between the centers
                (dict(key_x=n['key_x'] + n['key_w'] / 2), 'K1: left end face'),             # K1 read to the center of the round end
                (dict(key_x=n['key_x'] + 1), 'keyway to the right end face'),
                (dict(nut_d=n['nut_d'] - 2), 'D: nut diameter g6'),
                (dict(nut_l=n['nut_l'] + 2), 'L: nut length'),
                (dict(length=800), 'total length of the shaft'),                            # the thread length drawn
                (dict(d=n['nut_d'] - 12), 'nominal diameter at the left end')):
            with self.subTest(changed=changed):
                self.fails(code, build(code, **{k: str(v) for k, v in changed.items()}), name)

    def test_a_keyway_open_at_an_end_fails(self):
        code = 'R32-10T4-RSI-800-1000-0.018'
        measurement, faces, edges, threads = build(code)
        faces['Nut'] = [f for f in faces['Nut'] if f['cylinder']['axis'][2] == 0]
        self.fails(code, (measurement, faces, edges, threads), 'round ends of the keyway', 'K: keyway length')

    def test_chosen_values_are_never_counted_as_checked(self):
        rows = checker.evaluate(GEN.parse('R32-10T4-RSI-800-1000-0.018'), *build('R32-10T4-RSI-800-1000-0.018')).rows
        self.assertLessEqual({'nut bore', 'nut in the middle of the shaft'}, {r[1] for r in rows if r[0] == 'GAP'})

    def test_a_missing_or_extra_body_or_thread_fails(self):
        code = 'R32-10T4-RSI-800-1000-0.018'
        measurement, faces, edges, threads = build(code)
        measurement['bodies'] = measurement['bodies'][:1]
        self.fails(code, (measurement, faces, edges, threads), 'closed bodies', 'total length of the shaft')
        self.fails('R32-10T4-RSI', build(code), 'closed bodies')
        thread = {'designation': 'M6', 'axis': [0, 0, 1], 'axis_point': [5, 0, 0], 'start': 0, 'end': 5}
        self.fails('R32-10T4-RSI', (*build('R32-10T4-RSI')[:3], [thread]), 'threads in the part')


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_spellings(self):
        self.assertEqual(self.same('R32-10T4-RSI-800-1000-0.018'), ('R32-10T4-RSI-800-1000-0.018', None))
        self.assertEqual(self.same('1R32-10T4-RSI-800-1000-0.018'), ('1R32-10T4-RSI-800-1000-0.018', None))
        self.assertEqual(self.same('R32-10T4-RSI-800-1000-0.018'.lower().replace('r', 'r ', 1)), ('R32-10T4-RSI-800-1000-0.018', None))
        for other in ('2R32-10T4-RSI-800-1000-0.018', 'R32-10T4-RSI-800-1000-0.018'.replace('-RSI', '-FSI'), 'R33-10T4-RSI', 'LR32-10T4-RSI-800-1000-0.018'):
            self.assertEqual(solidcraft(other), (None, 'no template'))
            self.assertRegex(python(other)[1], r'^`.*` is not a .* ordering code$')

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 15)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_size_and_only_the_printed_sizes(self):
        self.assertEqual(set(cat.SIZES), set(TABLE))
        for size in TABLE:
            got = self.same(f'R{size}-RSI')
            self.assertEqual(got[1] is None, size not in REFUSED_ALONE, size)
        for size in ('32-7T4', '32-10X9', '40-10', '16-5T'):
            self.assertIn('offered for diameter', self.same(f'R{size}-RSI')[1])

    def test_sizes_with_an_unconfirmed_value_are_refused_with_the_reason(self):
        for size in REFUSED_ALONE:
            for code in (f'R{size}-RSI', f'R{size}-RSI-800-1000-0.018'):
                self.assertIn('its second nut diameter could not be confirmed', self.same(code)[1])

    def test_the_longest_shaft_of_every_diameter_and_grade(self):
        limits = {16: (600, 720, 900, 1000, 1000, 1410, 1500),
                  20: (700, 950, 1300, 1400, 1400, 1700, 1800),
                  25: (1000, 1300, 1700, 1800, 1800, 2400, 2500),
                  32: (1200, 1800, 2200, 2500, 2500, 3000, 3000),
                  40: (1500, 2300, 2900, 3500, 3500, 3800, 4000),
                  50: (1800, 3100, 4000, 4500, 4500, 5000, 5600),
                  63: (2000, 4000, 5200, 6000, 6000, 6900, 6900),
                  80: (2000, 4000, 6300, 10000, 10000, 10000, 10000),
                  100: (2000, 4000, 6300, 10000, 10000, 10000, 10000)}
        grades = {'0.0035': 0, '0.005': 1, '0.006': 2, '0.008': 3, '0.012': 4, '0.018': 5, '0.023': 6}
        self.assertEqual(list(cat.ACCURACY), list(grades))
        for d, most in limits.items():
            size, nut = min(((k, r['nut_l']) for k, r in cat.SIZES.items() if k.split('-')[0] == str(d) and k not in REFUSED_ALONE), key=lambda v: v[1])
            for accuracy, i in grades.items():
                code = f'R{size}-RSI-{nut}-{most[i]}-{accuracy}'
                self.assertEqual(self.same(code), (code, None))
                self.assertIn(f'is above {most[i]} mm', self.same(f'R{size}-RSI-{nut}-{most[i] + 1}-{accuracy}')[1])

    def test_lengths_against_each_other_and_the_nut(self):
        nut = cat.SIZES['32-10T4']['nut_l']
        code = lambda thread, total: f'R32-10T4-RSI-{thread}-{total}-0.018'
        self.assertIsNone(self.same(code(nut, nut))[1])
        self.assertIn('is shorter than the nut', self.same(code(nut - 1, 1000))[1])
        self.assertIn('is longer than total length', self.same(code(801, 800))[1])
        for bad in ('0', '0800', '800.5', '800000', 'X'):
            self.assertIn('is not a whole number of millimeters', self.same(code(bad, 1000))[1])
            self.assertIn('is not a whole number of millimeters', self.same(code(800, bad))[1])
        for accuracy in ('0.05', '0.050', '0.0180', 'C5', '1'):
            self.assertIn('is not offered', self.same(f'R32-10T4-RSI-800-1000-{accuracy}')[1])

    def test_options_and_note_letters_name_the_code_without_them(self):
        self.assertEqual(set(cat.MARKS), {'D', 'M', 'H', 'L', 'DIN', 'E2', 'R1', 'C1', 'C2', 'Q1'})
        for mark in cat.MARKS:
            for code in (f'R32-10T4-RSI-800-1000-0.018-{mark}', f'R32-10T4-RSI{mark}-800-1000-0.018'):
                message = self.same(code)[1]
                self.assertIn(f': {mark}, ', message)
                self.assertTrue(message.endswith('but not modeled; without it: R32-10T4-RSI-800-1000-0.018'), message)
        self.assertTrue(self.same('R32-10T4-RSI-M-E2')[1].endswith('but not modeled'))      # two of them: no code without one is offered

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(7071)
        for _ in range(1200):
            code = rng.choice(['R', '1R', 'r', 'R ', 'R-', '2R', '']) + rng.choice([*TABLE, '32-7T4', '8-2T3', '33-5T4'])
            code += rng.choice(['-', '-', '-', '', '--']) + rng.choice(['RSI', 'RSI', 'RSI', 'FSI'])
            fields = rng.choice([[], ['800', '1000', '0.018'], ['200', '300', '0.023'], ['400', '5000', '0.0035'], ['800', '1000'], ['0800', '1000', '0.018'],
                                 ['10', '200', '0.05']])
            fields += rng.choice([[], [], ['M'], ['E2'], ['DIN'], ['']])
            code += ''.join('-' + f for f in fields)
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-RMT0.4') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertIsNone(ours[0], code)
                self.assertRegex(ours[1], r'^`.*` is not a .* ordering code$')
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in CODES:
            self.assertEqual(registry.find(code).id, ID)

    def test_a_design_reads_back_as_its_code(self):
        for code in (line.code for line in GEN.codes() if line.valid):
            reply = READER.parse(code)[0]
            again = READER.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(READER.templates.print(again), code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('rsi-ball-screw').items():
            with (DESIGN / 'tables' / name).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(DESIGN), [])
        names = [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add']
        self.assertNotIn('g', names)
        self.assertLessEqual(len(names), 64)

    def test_the_description_names_what_is_not_printed(self):
        for code in CODES:
            text = READER.parse(code)[0]['description']
            for words in ('drawn at the nominal diameter', 'Not made, endorsed or checked'):
                self.assertIn(words, text)
            self.assertEqual('a chosen place' in text, code.count('-') > 2)


if __name__ == '__main__':
    unittest.main()
