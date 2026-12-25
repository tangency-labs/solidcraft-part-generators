"""HIWIN FSH ball screws, ground high lead single nut with flange and end caps: the printed values, the check on the recipe's own shape, wrong shapes, and the two code readers."""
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
from tests import rhai_reader, thread_picks

ID = 'hiwin.fsh.ball-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGN = GEN.dir / 'parametric' / 'fsh-ball-screw'
READER = rhai_reader.readers(GEN.dir)['fsh-ball-screw']
RECIPE = json.loads((DESIGN / 'fsh-ball-screw.recipe.json').read_text())['commands']
CODES = ('R32-32S2-FSH', 'R32-32S2-FSH-800-1000-0.018', 'R20-20S4-FSH-200-300-0.008', 'R50-50S4-FSH')
ROWS = {c['params']['name']: c['params']['values'] for c in RECIPE if c['command'] == 'config.row'}

# HIWIN S99TE22-2009 p.86, as printed: D, L, F, T, E, H, X, S, M.
TABLE = {
    '15-20S1': (34, 45, 55, 10, 45, 36, 5.5, 24, 0), '20-20S4': (38, 58, 62, 10, 50, 46, 5.5, 32.5, 3),
    '25-25S2': (47, 67, 74, 12, 60, 56, 6.6, 39.5, 3), '25-25S4': (47, 67, 74, 12, 60, 56, 6.6, 39.5, 3),
    '32-32S2': (58, 85, 92, 15, 74, 68, 9, 48, 0), '32-32S4': (58, 85, 74, 15, 74, 68, 9, 48, 0),
    '40-40S2': (72, 102, 114, 17, 93, 84, 11, 60, 0), '40-40S4': (72, 102, 114, 17, 93, 84, 11, 60, 0),
    '50-50S2': (90, 125, 135, 20, 112, 104, 14, 83.5, 0), '50-50S4': (90, 125, 135, 20, 112, 104, 14, 83.5, 0),
}

REFUSED_ALONE = {'15-20S1', '32-32S4'}           # printed, and refused as a nut alone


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
            threads.append({'designation': p['designation'], 'axis': [0, 0, 1], 'axis_point': [at('nut_x+flange_x+oil_x'), 0, 0],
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
    front, back = values['nut_x'] + values['flange_x'], values['nut_x'] + values['flange_x'] + values['flange_t']
    big, half = values['flange_d'] / 2, values['flange_w'] / 2
    assert half > values['nut_d'] / 2 and sorted(name for name, _, _ in boxes) == ['FlangeFlatMinusY', 'FlangeFlatPlusY']
    for name, corner, (length, width, height) in boxes:            # each cut goes past the flange on every side but its flat
        near = corner[1] if name == 'FlangeFlatPlusY' else -corner[1] - width
        assert abs(near - half) < 1e-9 and width > big - half and corner[2] < -big and corner[2] + height > big
        assert corner[0] < front and corner[0] + length > back
    top = math.sqrt(big * big - half * half)
    edges['Nut'] = [e for e in edges['Nut'] if abs(math.hypot(*e['start'][1:]) - big) > 1e-9]
    faces['Nut'].append({'surface_type': 'plane', 'plane_normal': [0, 0, 1]})          # the floor of the oil hole
    for y in (half, -half):
        faces['Nut'].append({'surface_type': 'plane', 'plane_normal': [0, math.copysign(1, y), 0]})
        for z in (top, -top):
            edges['Nut'].append({'start': [front, y, z], 'mid': [(front + back) / 2, y, z], 'end': [back, y, z]})
    for x in (front, back):
        for r in (big, -big):                                      # two arcs between the flats
            z = math.copysign(top, r)
            edges['Nut'].append({'start': [x, half, z], 'mid': [x, 0, r], 'end': [x, -half, z]})
        for y in (half, -half):
            edges['Nut'].append({'start': [x, y, -top], 'mid': [x, y, 0], 'end': [x, y, top]})
    nut['bbox']['min'][1], nut['bbox']['max'][1] = -half, half
    for name, (x, y, z), r, height in holes:
        if name == 'OilHole':
            for h in (z, big):
                edges['Nut'].append({'start': [x + r, y, h], 'mid': [x, y + r, h], 'end': [x - r, y, h]})
        else:
            for q in (max(x, front), min(x + height, back)):
                ring('Nut', q, r, y, z)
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
            if 'plane_normal' in face:
                face['plane_normal'] = [a - b for a, b in zip(change(face['plane_normal']), change([0, 0, 0]))]
                continue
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
        names = 'nut_d nut_l flange_d flange_t pcd flange_w hole_d fit_l head_l'.split()
        self.assertEqual({k: tuple(r[n] for n in names) for k, r in cat.SIZES.items()}, TABLE)
        for size, row in cat.SIZES.items():
            d, model = size.split('-')
            self.assertEqual((str(row['d']), f"{row['lead']:g}"), (d, re.split('[AS]', model)[0]), size)

    def test_oil_hole_thread_is_printed_once_for_every_size(self):
        for size, row in cat.SIZES.items():
            self.assertEqual(row['oil'], 'M6x1', size)

    def test_scaled_values_are_the_smallest_result_rounded_down(self):
        # PDF points of the vector drawing on p.86: side view along X, then the end view.
        side, along = {'flange_t': 20.33, 'fit_l': 59.63, 'nut_l': 104.35, 'head_l': 5.42}, {'oil_x': 10.17}
        end, depth = {'nut_d': 78.6, 'flange_d': 124.68, 'pcd': 100.29, 'flange_w': 92.16, 'hole_d': 12.2}, 10.84
        for size, row in cat.SIZES.items():
            def scaled(points, printed):
                return math.floor(round(min(points / p * row[k] for k, p in printed.items() if row[k]), 6) * 10 + 1e-9) / 10
            for name, points in along.items():
                self.assertEqual(cat.SCALED[size][name], scaled(points, side), (size, name))
            self.assertEqual(cat.SCALED[size]['oil_depth'], scaled(depth, end), size)
            drill = cat.OIL[row['oil']]['drill']
            self.assertTrue(drill / 2 < cat.SCALED[size]['oil_x'] < row['flange_t'] - drill / 2, size)

    def test_the_bolt_holes_stand_where_the_end_view_shows_them(self):
        self.assertEqual(cat.RULES, {'holes': 4, 'hole_1': 30, 'hole_2': 150, 'hole_3': 210, 'hole_4': 330})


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

    def test_a_nut_with_its_longer_side_on_the_left_fails(self):
        for code in CODES:
            box = build(code)[0]['bodies'][0]['bbox']
            ends = box['min'][0] + box['max'][0]
            turned = moved(build(code), lambda p: [ends - p[0], p[1], p[2]], only=('Nut',))
            self.fails(code, turned, 'S: right side of the flange', 'left end of the nut to the flange')

    def test_an_oil_hole_on_the_wrong_side_fails(self):
        for code in CODES:
            self.fails(code, moved(build(code), lambda p: [p[0], p[1], -p[2]], only=('Nut',)), 'oil hole enters the round rim')
            quarter = moved(build(code), lambda p: [p[0], -p[2], p[1]], only=('Nut',))
            self.fails(code, quarter, 'bores along Z', 'bolt hole', 'flats of the flange, facing', 'H: width over the flats')

    def test_swapped_letters_fail(self):
        """Two numbers of a row exchanged in the recipe: the check names the feature."""
        code = 'R32-32S2-FSH-800-1000-0.018'
        n = cat.SIZES['32-32S2']
        first = 'bolt hole 30 degrees from the oil hole'
        for changed, name in (
                (dict(flange_x=n['fit_l']), 'S: right side of the flange'),                 # S put on the left side
                (dict(flange_x=n['fit_l']), 'left end of the nut to the flange'),
                (dict(flange_t=n['flange_t'] + 1), 'T: flange thickness'),
                (dict(nut_l=n['nut_l'] + n['flange_t']), 'L: nut length'),                  # L read without the flange
                (dict(flange_d=n['pcd'], pcd=n['flange_d']), 'F: flange diameter'),
                (dict(flange_w=n['pcd']), 'H: width over the flats'),
                (dict(pcd=n['flange_w']), first + ': X, on the hole circle E'),
                (dict(hole_d=n['hole_d'] + 1), first + ': X, on the hole circle E'),
                (dict(nut_d=n['nut_d'] - 2), 'D: nut diameter g6 at the right end'),
                (dict(nut_d=n['nut_d'] - 2), 'D: nut diameter at the left end'),
                (dict(length=800), 'total length of the shaft'),                                 # the thread length drawn
                (dict(d=n['nut_d'] - 4), 'nominal diameter at the left end')):
            with self.subTest(changed=changed):
                self.fails(code, build(code, **{k: str(v) for k, v in changed.items()}), name)

    def test_a_missing_flat_or_an_extra_counterbore_fails(self):
        code = 'R32-32S2-FSH-800-1000-0.018'
        measurement, faces, edges, threads = build(code)
        flats = [f for f in faces['Nut'] if 'plane_normal' in f and abs(f['plane_normal'][1]) > .9]
        self.assertEqual(len(flats), 2)
        self.fails(code, (measurement, {**faces, 'Nut': [f for f in faces['Nut'] if f is not flats[0]]}, edges, threads), 'flats of the flange, facing')
        hole = next(f for f in faces['Nut'] if 'cylinder' in f and abs(f['cylinder']['origin'][1]) > 1)
        wide = {'cylinder': {**hole['cylinder'], 'radius': hole['cylinder']['radius'] + 3}}
        self.fails(code, (measurement, {**faces, 'Nut': [*faces['Nut'], wide]}, edges, threads), 'cylinders along X off the axis', 'bolt hole')

    def test_chosen_and_scaled_values_are_never_counted_as_checked(self):
        rows = checker.evaluate(GEN.parse('R32-32S2-FSH-800-1000-0.018'), *build('R32-32S2-FSH-800-1000-0.018')).rows
        gaps = {r[1] for r in rows if r[0] == 'GAP'}
        self.assertLessEqual({'oil hole from the left face of the flange', 'oil hole depth from the top of the rim', 'oil hole bore', 'nut bore',
                              'nut in the middle of the shaft', 'M: heads of the end cap screws beyond both ends'}, gaps)

    def test_a_missing_or_extra_body_or_thread_fails(self):
        code = 'R32-32S2-FSH-800-1000-0.018'
        measurement, faces, edges, threads = build(code)
        measurement['bodies'] = measurement['bodies'][:1]
        self.fails(code, (measurement, faces, edges, threads), 'closed bodies', 'total length of the shaft')
        self.fails('R32-32S2-FSH', build(code), 'closed bodies')
        measurement, faces, edges, threads = build('R20-20S4-FSH')
        self.assertEqual(len(threads), 1)
        self.fails('R20-20S4-FSH', (measurement, faces, edges, []), 'threads in the part', 'oil hole thread')


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_spellings(self):
        self.assertEqual(self.same('R32-32S2-FSH-800-1000-0.018'), ('R32-32S2-FSH-800-1000-0.018', None))
        self.assertEqual(self.same('1R32-32S2-FSH-800-1000-0.018'), ('1R32-32S2-FSH-800-1000-0.018', None))
        self.assertEqual(self.same('R32-32S2-FSH-800-1000-0.018'.lower().replace('r', 'r ', 1)), ('R32-32S2-FSH-800-1000-0.018', None))
        for other in ('2R32-32S2-FSH-800-1000-0.018', 'R32-32S2-FSH-800-1000-0.018'.replace('-FSH', '-FSI'), 'R33-10T4-FSH', 'LR32-32S2-FSH-800-1000-0.018'):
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
            got = self.same(f'R{size}-FSH')
            self.assertEqual(got[1] is None, size not in REFUSED_ALONE, size)
        for size in ('32-7T4', '32-10X9', '40-10', '16-5T'):
            self.assertIn('offered for diameter', self.same(f'R{size}-FSH')[1])

    def test_models_with_two_nuts_have_no_row(self):
        for size in ('16-16S2', '16-16S4', '20-20S2'):
            self.assertNotIn(size, cat.SIZES)
            self.assertIn('two nuts are printed', self.same(f'R{size}-FSH')[1])

    def test_the_longest_shaft_of_every_diameter_and_grade(self):
        limits = {20: (700, 950, 1300, 1400, 1400, 1700, 1800),
                  25: (1000, 1300, 1700, 1800, 1800, 2400, 2500),
                  32: (1200, 1800, 2200, 2500, 2500, 3000, 3000),
                  40: (1500, 2300, 2900, 3500, 3500, 3800, 4000),
                  50: (1800, 3100, 4000, 4500, 4500, 5000, 5600)}
        grades = {'0.0035': 0, '0.005': 1, '0.006': 2, '0.008': 3, '0.012': 4, '0.018': 5, '0.023': 6}
        self.assertEqual(list(cat.ACCURACY), list(grades))
        for d, most in limits.items():
            size, nut = min(((k, r['nut_l']) for k, r in cat.SIZES.items() if k.split('-')[0] == str(d) and k not in REFUSED_ALONE), key=lambda v: v[1])
            for accuracy, i in grades.items():
                code = f'R{size}-FSH-{nut}-{most[i]}-{accuracy}'
                self.assertEqual(self.same(code), (code, None))
                self.assertIn(f'is above {most[i]} mm', self.same(f'R{size}-FSH-{nut}-{most[i] + 1}-{accuracy}')[1])

    def test_lengths_against_each_other_and_the_nut(self):
        nut = cat.SIZES['32-32S2']['nut_l']
        code = lambda thread, total: f'R32-32S2-FSH-{thread}-{total}-0.018'
        self.assertIsNone(self.same(code(nut, nut))[1])
        self.assertIn('is shorter than the nut', self.same(code(nut - 1, 1000))[1])
        self.assertIn('is longer than total length', self.same(code(801, 800))[1])
        for bad in ('0', '0800', '800.5', '800000', 'X'):
            self.assertIn('is not a whole number of millimeters', self.same(code(bad, 1000))[1])
            self.assertIn('is not a whole number of millimeters', self.same(code(800, bad))[1])
        for accuracy in ('0.05', '0.050', '0.0180', 'C5', '1'):
            self.assertIn('is not offered', self.same(f'R32-32S2-FSH-800-1000-{accuracy}')[1])

    def test_options_and_note_letters_name_the_code_without_them(self):
        self.assertEqual(set(cat.MARKS), {'D', 'M', 'H', 'L', 'DIN', 'E2', 'R1', 'C1', 'C2', 'Q1'})
        for mark in cat.MARKS:
            for code in (f'R32-32S2-FSH-800-1000-0.018-{mark}', f'R32-32S2-FSH{mark}-800-1000-0.018'):
                message = self.same(code)[1]
                self.assertIn(f': {mark}, ', message)
                self.assertTrue(message.endswith('but not modeled; without it: R32-32S2-FSH-800-1000-0.018'), message)
        self.assertTrue(self.same('R32-32S2-FSH-M-E2')[1].endswith('but not modeled'))      # two of them: no code without one is offered

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(8686)
        for _ in range(1200):
            code = rng.choice(['R', '1R', 'r', 'R ', 'R-', '2R', '']) + rng.choice([*TABLE, '32-7T4', '8-2T3', '33-5T4'])
            code += rng.choice(['-', '-', '-', '', '--']) + rng.choice(['FSH', 'FSH', 'FSH', 'FSI'])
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
        for name, rows in GEN.module('tables').tables('fsh-ball-screw').items():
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

    def test_each_thread_is_picked_on_its_own_wall(self):
        want = {'OilM6': ('32-32S2', 5)}
        self.assertEqual(thread_picks.check_picks(self, RECIPE, 'fsh-ball-screw'), len(want))
        for thread, _, live in thread_picks.picks(RECIPE):
            self.assertEqual(thread['faces'][0]['body'], 'Nut')
            on = [c for c in thread_picks.walls(thread_picks.pick_of(thread), live) if c['body'] == 'Nut']
            self.assertEqual([round(2 * c['radius'], 6) for c in on], [want[thread['name']][1]], thread['name'])
            self.assertGreaterEqual(max(thread['from']), 1000)

    def test_each_thread_is_made_with_every_size_of_one_of_its_rows(self):
        want = {'OilM6': ('32-32S2', 5)}
        live = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
        default, seen = dict(live), []
        for command in RECIPE:
            p = command['params']
            if command['command'] == 'parameters.change':
                live[p['name']] = p['expression']
            elif command['command'] == 'solid.thread':
                row = {k[6:]: v for k, v in ROWS[want[p['name']][0]].items() if k.startswith('param:')}
                self.assertEqual({k: live[k] for k in row}, row, p['name'])
                seen.append(p['name'])
        self.assertEqual(seen, list(want))
        self.assertEqual(live, default)

    def test_no_row_switches_a_feature(self):
        for size, values in ROWS.items():
            self.assertEqual([k for k in values if not k.startswith('param:')], [], size)
            self.assertEqual(cat.SIZES[size]['oil'], 'M6x1', size)

    def test_the_heads_that_stand_out_are_named(self):
        for size, row in cat.SIZES.items():
            if size not in REFUSED_ALONE:
                text = READER.parse(f'R{size}-FSH')[0]['description']
                self.assertEqual(f"stand out {row['head_l']} mm" in text, row['head_l'] > 0, size)


if __name__ == '__main__':
    unittest.main()
