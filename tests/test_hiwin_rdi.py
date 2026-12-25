"""HIWIN RDI ball screws, ground round double nut with two keyways and internal ball return: the printed values, the check on the recipe's own shape, wrong shapes, and the two code readers."""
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

ID = 'hiwin.rdi.ball-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGN = GEN.dir / 'parametric' / 'rdi-ball-screw'
READER = rhai_reader.readers(GEN.dir)['rdi-ball-screw']
RECIPE = json.loads((DESIGN / 'rdi-ball-screw.recipe.json').read_text())['commands']
CODES = ('R32-10T4-RDI', 'R32-10T4-RDI-800-1000-0.018', 'R16-5T3-RDI-200-300-0.008')
ROWS = {c['params']['name']: c['params']['values'] for c in RECIPE if c['command'] == 'config.row'}

# HIWIN S99TE22-2009 pp.74-75, as printed: smallest D or None, D, L, K, W, H.
TABLE = {
    '16-5T3': (28, 30, 72, 20, 3, 1.8), '16-5T4': (28, 30, 85, 20, 3, 1.8), '20-5T3': (32, 34, 75, 20, 3, 1.8),
    '20-5T4': (32, 34, 85, 20, 3, 1.8), '20-6T3': (34, 36, 87, 20, 4, 2.5), '20-6T4': (34, 36, 103, 25, 4, 2.5),
    '25-5T3': (37, 40, 75, 20, 4, 2.5), '25-5T4': (37, 40, 85, 20, 4, 2.5), '25-6T3': (38, 42, 87, 20, 4, 2.5),
    '25-6T4': (38, 42, 103, 25, 4, 2.5), '32-5T3': (44, 48, 75, 20, 4, 2.5), '32-5T4': (44, 48, 85, 20, 4, 2.5),
    '32-5T6': (44, 48, 105, 25, 4, 2.5), '32-6T3': (45, 50, 87, 20, 5, 3), '32-6T4': (45, 50, 103, 25, 5, 3), '32-6T6': (45, 50, 127, 32, 5, 3),
    '32-8T3': (47, 52, 109, 25, 5, 3), '32-8T4': (47, 52, 127, 25, 5, 3), '32-10T3': (51, 56, 135, 25, 6, 3.5),
    '32-10T4': (51, 56, 155, 32, 6, 3.5), '40-5T4': (51, 54, 85, 20, 4, 2.5), '40-5T6': (51, 54, 105, 25, 4, 2.5),
    '40-6T4': (53, 56, 103, 25, 5, 3), '40-6T6': (53, 56, 127, 32, 5, 3), '40-8T4': (55, 60, 127, 25, 5, 3), '40-8T6': (55, 60, 161, 40, 5, 3),
    '40-10T3': (60, 65, 135, 25, 6, 3.5), '40-10T4': (60, 65, 155, 32, 6, 3.5), '50-5T4': (62, 65, 85, 20, 4, 2.5),
    '50-5T6': (62, 65, 105, 25, 4, 2.5), '50-6T4': (64, 68, 103, 25, 5, 3), '50-6T6': (64, 68, 127, 32, 5, 3), '50-8T4': (65, 70, 127, 32, 5, 3),
    '50-8T6': (65, 70, 161, 40, 5, 3), '50-10T3': (69, 74, 135, 32, 6, 3.5), '50-10T4': (69, 74, 155, 32, 6, 3.5),
    '50-10T6': (69, 74, 197, 40, 6, 3.5), '50-12T3': (73, 78, 161, 40, 6, 3.5), '50-12T4': (73, 78, 185, 40, 6, 3.5),
    '63-6T4': (78, 80, 106, 25, 6, 3.5), '63-6T6': (78, 80, 130, 32, 6, 3.5), '63-8T4': (79, 82, 131, 32, 6, 3.5),
    '63-8T6': (79, 82, 165, 40, 6, 3.5), '63-10T4': (82, 88, 160, 32, 8, 4), '63-10T6': (82, 88, 202, 40, 8, 4),
    '63-12T4': (86, 92, 185, 40, 8, 4), '63-12T6': (86, 92, 238, 50, 8, 4), '63-20T4': (90, 95, 260, 50, 8, 4),
    '80-10T4': (99, 105, 160, 32, 8, 4), '80-10T6': (99, 105, 202, 40, 8, 4), '80-12T4': (103, 110, 185, 40, 8, 4),
    '80-12T6': (103, 110, 238, 50, 8, 4), '80-16T3': (108, 115, 200, 40, 10, 5), '80-16T4': (108, 115, 236, 50, 10, 5),
    '80-20T3': (108, 115, 245, 50, 10, 5), '80-20T4': (108, 115, 289, 63, 10, 5), '100-12T4': (123, 130, 185, 40, 8, 4),
    '100-12T6': (123, 130, 238, 50, 8, 4), '100-16T4': (125, 135, 236, 50, 10, 5), '100-16T6': (125, 135, 310, 63, 10, 5),
    '100-20T4': (125, 135, 289, 63, 10, 5),
}

REFUSED_ALONE = set()           # printed, and refused as a nut alone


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
    ends = {name: (base, r) for name, base, r, _ in holes}
    assert set(ends) == {'Keyway1End1', 'Keyway1End2', 'Keyway2End1', 'Keyway2End2'} and [b[0] for b in boxes] == ['Keyway1Middle', 'Keyway2Middle']
    for i, (_, corner, (length, width, _)) in enumerate(boxes, 1):
        ((x1, _, floor), r), ((x2, _, _), _) = ends[f'Keyway{i}End1'], ends[f'Keyway{i}End2']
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
        names = 'nut_d_min nut_d nut_l key_l key_w key_h'.split()
        self.assertEqual({k: tuple(r[n] for n in names) for k, r in cat.SIZES.items()}, TABLE)
        for size, row in cat.SIZES.items():
            d, model = size.split('-')
            self.assertEqual((str(row['d']), f"{row['lead']:g}"), (d, re.split('[ABCT]', model)[0]), size)

    def test_the_place_of_the_keyways_is_the_smaller_scaled_result_rounded_down(self):
        # PDF points of the vector drawing on p.74: L 205.97, K 49.40, end face to the keyway 24.70 at both ends.
        self.assertEqual(set(cat.SCALED), set(TABLE))
        for size, row in cat.SIZES.items():
            least = min(24.70 / 205.97 * row['nut_l'], 24.70 / 49.40 * row['key_l'])
            self.assertEqual(cat.SCALED[size]['key_x'], math.floor(round(least, 6) * 10 + 1e-9) / 10, size)
            self.assertGreater(row['nut_l'] / 2, cat.SCALED[size]['key_x'] + row['key_l'], size)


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

    def test_keyways_on_the_wrong_side_fail(self):
        """The nut is its own mirror image from end to end; the keyways' side is chosen as +Z."""
        for code in CODES:
            self.fails(code, moved(build(code), lambda p: [p[0], p[1], -p[2]], only=('Nut',)), 'left keyway opens on the +Z side', 'H: right keyway')
            self.fails(code, moved(build(code), lambda p: [p[0], -p[2], p[1]], only=('Nut',)), 'round ends of the keyways')

    def test_swapped_letters_fail(self):
        """Two numbers of a row exchanged in the recipe: the check names the feature."""
        code = 'R32-10T4-RDI-800-1000-0.018'
        n = cat.SIZES['32-10T4']
        for changed, name in (
                (dict(key_w=n['key_h'], key_h=n['key_w']), 'W: left keyway'),
                (dict(key_w=n['key_h'], key_h=n['key_w']), 'H: right keyway'),
                (dict(key_l=n['key_l'] - n['key_w']), 'K: left keyway'),                    # K read between the centers
                (dict(key_l=n['key_l'] + n['key_w']), 'K: right keyway'),
                (dict(key_x=n['nut_l'] / 2 - n['key_l'] + 1), 'left keyway lies in the left half'),
                (dict(nut_d=n['nut_d_min']), 'D: nut diameter g6'),
                (dict(nut_l=n['nut_l'] / 2), 'L: length of the double nut'),                # L read as one of the two nuts
                (dict(length=800), 'total length of the shaft'),                            # the thread length drawn
                (dict(d=n['nut_d'] - 12), 'nominal diameter at the left end')):
            with self.subTest(changed=changed):
                self.fails(code, build(code, **{k: str(v) for k, v in changed.items()}), name)

    def test_a_missing_keyway_fails(self):
        code = 'R32-10T4-RDI-800-1000-0.018'
        measurement, faces, edges, threads = build(code)
        middle = sum(measurement['bodies'][0]['bbox'][k][0] for k in ('min', 'max')) / 2
        faces['Nut'] = [f for f in faces['Nut'] if f['cylinder']['axis'][2] == 0 or f['cylinder']['origin'][0] < middle]
        self.fails(code, (measurement, faces, edges, threads), 'round ends of the keyways', 'K: right keyway')

    def test_chosen_and_scaled_values_are_never_counted_as_checked(self):
        rows = checker.evaluate(GEN.parse('R32-10T4-RDI-800-1000-0.018'), *build('R32-10T4-RDI-800-1000-0.018')).rows
        self.assertLessEqual({'nut bore', 'nut in the middle of the shaft', 'left end face to the left keyway', 'right end face to the right keyway'},
                             {r[1] for r in rows if r[0] == 'GAP'})

    def test_a_missing_or_extra_body_or_thread_fails(self):
        code = 'R32-10T4-RDI-800-1000-0.018'
        measurement, faces, edges, threads = build(code)
        measurement['bodies'] = measurement['bodies'][:1]
        self.fails(code, (measurement, faces, edges, threads), 'closed bodies', 'total length of the shaft')
        self.fails('R32-10T4-RDI', build(code), 'closed bodies')
        thread = {'designation': 'M6', 'axis': [0, 0, 1], 'axis_point': [5, 0, 0], 'start': 0, 'end': 5}
        self.fails('R32-10T4-RDI', (*build('R32-10T4-RDI')[:3], [thread]), 'threads in the part')
class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_spellings(self):
        self.assertEqual(self.same('R32-10T4-RDI-800-1000-0.018'), ('R32-10T4-RDI-800-1000-0.018', None))
        self.assertEqual(self.same('1R32-10T4-RDI-800-1000-0.018'), ('1R32-10T4-RDI-800-1000-0.018', None))
        self.assertEqual(self.same('R32-10T4-RDI-800-1000-0.018'.lower().replace('r', 'r ', 1)), ('R32-10T4-RDI-800-1000-0.018', None))
        for other in ('2R32-10T4-RDI-800-1000-0.018', 'R32-10T4-RDI-800-1000-0.018'.replace('-RDI', '-RSI'), 'R33-10T4-RDI', 'LR32-10T4-RDI-800-1000-0.018'):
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
            got = self.same(f'R{size}-RDI')
            self.assertEqual(got[1] is None, size not in REFUSED_ALONE, size)
        for size in ('32-7T4', '32-10X9', '40-10', '16-5T'):
            self.assertIn('offered for diameter', self.same(f'R{size}-RDI')[1])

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
                code = f'R{size}-RDI-{nut}-{most[i]}-{accuracy}'
                self.assertEqual(self.same(code), (code, None))
                self.assertIn(f'is above {most[i]} mm', self.same(f'R{size}-RDI-{nut}-{most[i] + 1}-{accuracy}')[1])

    def test_lengths_against_each_other_and_the_nut(self):
        nut = cat.SIZES['32-10T4']['nut_l']
        code = lambda thread, total: f'R32-10T4-RDI-{thread}-{total}-0.018'
        self.assertIsNone(self.same(code(nut, nut))[1])
        self.assertIn('is shorter than the nut', self.same(code(nut - 1, 1000))[1])
        self.assertIn('is longer than total length', self.same(code(801, 800))[1])
        for bad in ('0', '0800', '800.5', '800000', 'X'):
            self.assertIn('is not a whole number of millimeters', self.same(code(bad, 1000))[1])
            self.assertIn('is not a whole number of millimeters', self.same(code(800, bad))[1])
        for accuracy in ('0.05', '0.050', '0.0180', 'C5', '1'):
            self.assertIn('is not offered', self.same(f'R32-10T4-RDI-800-1000-{accuracy}')[1])

    def test_options_and_note_letters_name_the_code_without_them(self):
        self.assertEqual(set(cat.MARKS), {'D', 'M', 'H', 'L', 'DIN', 'E2', 'R1', 'C1', 'C2', 'Q1'})
        for mark in cat.MARKS:
            for code in (f'R32-10T4-RDI-800-1000-0.018-{mark}', f'R32-10T4-RDI{mark}-800-1000-0.018'):
                message = self.same(code)[1]
                self.assertIn(f': {mark}, ', message)
                self.assertTrue(message.endswith('but not modeled; without it: R32-10T4-RDI-800-1000-0.018'), message)
        self.assertTrue(self.same('R32-10T4-RDI-M-E2')[1].endswith('but not modeled'))      # two of them: no code without one is offered

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(7475)
        for _ in range(1200):
            code = rng.choice(['R', '1R', 'r', 'R ', 'R-', '2R', '']) + rng.choice([*TABLE, '32-7T4', '8-2T3', '33-5T4'])
            code += rng.choice(['-', '-', '-', '', '--']) + rng.choice(['RDI', 'RDI', 'RDI', 'RSI'])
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
        for name, rows in GEN.module('tables').tables('rdi-ball-screw').items():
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
