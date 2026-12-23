"""MISUMI miniature slide screws: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.mssr.slide-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGN = {'MSSRA': 'one-end-stepped', 'MSSRW': 'both-ends-stepped', 'MSSR': 'straight', 'MSSRN': 'nut', 'MSSRH': 'nut-bracket'}

# 2019 US pp.850 and 851, typed from the page.
SIZES = {'401': (30, 150, 1, '2.5', 3), '402': (30, 150, 2, '2.5', 3),
         '601': (30, 250, 1, '3|4', 3), '602': (30, 250, 1, '3|4', 3), '609': (30, 250, 4, '3|4', 3), '618': (30, 250, 4, '3|4', 3),
         '801': (40, 250, 1, '4|5', 3), '802': (40, 250, 1, '4|5', 3), '812': (40, 350, 4, '4|5', 4), '824': (40, 350, 6, '4|5|6', 4),
         '1002': (50, 250, 1, '5|6|7', 5), '1015': (50, 500, 4, '5|6|7', 5), '1030': (50, 500, 6, '5|6|7', 5),
         '1202': (50, 250, 1, '6|7|8|9', 5), '1218': (50, 550, 6, '6|7|8|9', 5), '1236': (50, 550, 6, '6|7|8|9', 5)}
NUTS = {4: (10, 23, 11.5, 3.5, 15, 15, 2.9), 6: (12, 26, 14.5, 3.5, 17, 18, 3.4), 8: (14, 29, 18, 4, 18, 21, 3.4),
        10: (16, 33, 22, 5, 21, 24, 4.5), 12: (18, 35, 25, 5, 22, 26, 4.5)}
BRACKETS = {'6': (12, 19, 36, 20, 10, 26, 12, 3, 6, 4, 8, 18), '8': (14, 20, 38, 25, 15, 28, 14, 3, 6, 4, 8, 21),
            '10': (16, 23, 42, 30, 20, 32, 16, 4, 8, 5, 10, 24), '12': (18, 25, 44, 35, 25, 34, 18, 4, 8, 5, 10, 26)}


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


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def build(code):
    """The measurement, faces, edges and threads the recipe's own commands give, with the reader's row and parameters for `code`."""
    part = GEN.parse(code)
    design = DESIGN[part.part_type]
    reply = READERS[design].parse(code)[0]
    commands = recipe(design)
    row = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    given = {k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')}
    given.update(reply['parameters'])
    values = {'sqrt': math.sqrt}

    def at(v):
        return [at(x) for x in v] if isinstance(v, list) else v if not isinstance(v, str) else eval(v, {'__builtins__': {}}, values)
    off = {c['params']['feature'] for c in commands if c['command'] == 'timeline.suppress'}
    for key, value in row.items():
        if key.startswith('suppress:'):
            (off.add if value else off.discard)(key.removeprefix('suppress:'))
    bodies, faces, edges, threads, sketches, pilots, body = {}, {}, {}, [], {}, {}, None

    def ring(name, x, r):
        edges[name].append({'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]})

    def circle(name, center, r, axis):
        a, b = [i for i in range(3) if i != axis]
        points = []
        for i, sign in ((a, 1), (a, -1), (a, 1)):
            p = list(center)
            p[i] += sign * r
            points.append(p)
        edges[name].append(dict(zip(('start', 'mid', 'end'), points)))

    for command in commands:
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind == 'parameters.add':
            raw = given.get(p['name'], p['expression'])
            values[p['name']] = raw if p['unit'] == 'text' else float(at(raw))
        elif kind == 'sketch.create':
            points = sketches[p['name']] = []
        elif kind == 'sketch.line':
            points += [tuple(at(q)) for q in p['points']]
        elif kind == 'solid.revolve':
            body = p['body_name']
            profile = sketches[p['sketch']]
            faces[body], edges[body] = [], []
            for x, r in dict.fromkeys(profile):
                if r > 1e-9:
                    ring(body, x, r)
            for a, b in zip(profile, profile[1:]):
                if abs(a[1] - b[1]) < 1e-9 and a[1] > 0 and a != b:
                    faces[body].append({'cylinder': {'radius': a[1], 'origin': [a[0], 0, 0], 'axis': [1, 0, 0]}})
            xs, out = [q[0] for q in profile], max(q[1] for q in profile)
            bodies[body] = [[min(xs), -out, -out], [max(xs), out, out]]
        elif kind == 'solid.box' and p.get('operation') == 'new':
            body = p['body_name']
            corner, size = at(p['corner']), at([p['length'], p['width'], p['height']])
            bodies[body], faces[body], edges[body] = [corner, [c + s for c, s in zip(corner, size)]], [], []
        elif kind == 'solid.box':
            corner = at(p['corner'])
            if p['name'] == 'FlatPlusY':
                bodies[body][1][1] = min(bodies[body][1][1], corner[1])
            elif p['name'] == 'FlatMinusY':
                bodies[body][0][1] = max(bodies[body][0][1], corner[1] + at(p['width']))
            elif p['name'] == 'Recess':
                top = bodies[body][1][2]
                for y in (corner[1], corner[1] + at(p['width'])):
                    for z in (top, corner[2]):
                        edges[body].append({'start': [0, y, z], 'mid': [1, y, z], 'end': [at('length'), y, z]})
        elif kind == 'solid.cylinder':
            base, r, h = at(p['base']), at(p['diameter']) / 2, at(p['height'])
            axis = 'XYZ'.index(p['axis'])
            faces[body].append({'cylinder': {'radius': r, 'origin': base, 'axis': [int(i == axis) for i in range(3)]}})
            for station in (base[axis], base[axis] + h):
                lo, hi = bodies[body][0][axis], bodies[body][1][axis]
                if body == 'Bracket' and p['name'].startswith('Pilot'):
                    station = min(max(station, lo), hi)
                    center = list(base)
                    center[axis] = station
                    circle(body, center, r, axis)
            if p['name'].startswith('Pilot'):
                pilots[p['name']] = (axis, base, h)
        elif kind == 'solid.thread':
            source = at(p['from'])
            axis = next(i for i in range(3) if abs(source[i]) >= 999)
            _, base, h = pilots[('PilotTop_' if 'Top' in p['name'] else 'PilotM_') + p['name'][-1]]
            length = at(p['length'])
            if source[axis] < 0:
                start = bodies['Bracket'][0][axis] - base[axis]
            else:
                start = min(bodies['Bracket'][1][axis], base[axis] + h) - base[axis] - length
            threads.append({'designation': p['designation'], 'axis': [int(i == axis) for i in range(3)], 'axis_point': base,
                            'start': start, 'end': start + length})
    measurement = {'bodies': [{'name': n, 'closed': True, 'bbox': {'min': lo, 'max': hi}} for n, (lo, hi) in bodies.items()]}
    return measurement, faces, edges, threads


def failures(code, geometry):
    rows = checker.evaluate(GEN.parse(code), *geometry)
    return {r[1] for r in rows.rows if not r[0]}


def mirrored(geometry, length):
    """The same bodies, the screw's ends exchanged (x -> length - x); the nut with it."""
    measurement, faces, edges, threads = json.loads(json.dumps(geometry))
    for body in measurement['bodies']:
        box = body['bbox']
        box['min'][0], box['max'][0] = length - box['max'][0], length - box['min'][0]
    for items in edges.values():
        for edge in items:
            for point in edge.values():
                point[0] = length - point[0]
    return measurement, faces, edges, threads


class Printed(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual({k: (int(r['l_min']), int(r['l_max']), int(r['starts']), r['vq'], int(r['factor'])) for k, r in cat.SIZES.items()},
                         SIZES)
        for key, row in cat.SIZES.items():
            self.assertEqual(key, f"{row['d']}{int(row['lead']):02d}")
            self.assertEqual(row['strict'], '4' if key in ('812', '824') else '')

    def test_nuts_and_brackets(self):
        self.assertEqual({int(d): tuple(r[c] for c in ('D1', 'H', 'A', 'T', 'B', 'P', 'hole')) for d, r in cat.NUTS.items()}, NUTS)
        columns = ('D', 'T', 'B', 'L', 'L1', 'W', 'W1', 'M', 'M_depth', 'M1', 'M1_depth', 'PCD')
        self.assertEqual({str(k): tuple(r[c] for c in columns) for k, r in cat.BRACKETS.items()}, BRACKETS)
        for key, row in BRACKETS.items():                 # the bracket takes the nut of screw diameter No.
            self.assertEqual((row[0], row[11]), (NUTS[int(key)][0], NUTS[int(key)][5]))
        self.assertEqual({str(k): r['axis'] for k, r in cat.AXIS.items()}, {k: math.floor(r[1] * 5) / 10 for k, r in BRACKETS.items()})


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failures(line.code, build(line.code)), set())

    def test_a_thread_shorter_than_the_nut(self):
        for code in ('MSSRA1236-69-S45-Q9', 'MSSRW1236-51-F30-V6-S20-Q6'):
            self.assertEqual(failures(code, build(code)), set(), code)

    def test_swapped_step_lengths_and_diameters_fail(self):
        code = 'MSSRW812-300-F6-V4-S10-Q5'
        other = build('MSSRW812-300-F10-V4-S6-Q5')
        self.assertLessEqual({'F left step length', 'S right step length'}, failures(code, other))
        other = build('MSSRW812-300-F6-V5-S10-Q4')
        self.assertLessEqual({'V left journal diameter', 'Q right journal diameter'}, failures(code, other))

    def test_the_mirror_image_fails(self):
        for code in ('MSSRA812-300-S10-Q5', 'MSSRW1202-250-F20-V6-S8-Q7'):
            found = failures(code, mirrored(build(code), GEN.parse(code).length))
            self.assertIn('S right step length', found, code)
            self.assertIn('H flange at the right (+X) end', found, code)
        self.assertIn('H flange at the right (+X) end', failures('MSSRN812', mirrored(build('MSSRN812'), 18)))

    def test_swapped_flange_width_and_height_fail(self):
        measurement, *rest = build('MSSRN812')
        box = measurement['bodies'][0]['bbox']
        box['min'][1], box['min'][2], box['max'][1], box['max'][2] = box['min'][2], box['min'][1], box['max'][2], box['max'][1]
        self.assertLessEqual({'B flange width (Y)', 'H flange height (Z)'}, failures('MSSRN812', (measurement, *rest)))

    def test_the_nut_holes_turned_a_quarter_fail(self):
        measurement, faces, edges, threads = build('MSSRN812')
        for face in faces['Nut']:
            origin = face['cylinder']['origin']
            origin[1], origin[2] = origin[2], origin[1]
        self.assertIn('4-d holes on P, 30 degrees from the H direction', failures('MSSRN812', (measurement, faces, edges, threads)))

    def test_a_wrong_bracket_fails(self):
        good = build('MSSRH8')
        self.assertEqual(failures('MSSRH8', good), set())
        self.assertTrue(failures('MSSRH8', build('MSSRH6')))
        measurement, faces, edges, threads = good
        short = [dict(t, end=t['end'] - 1) if t['axis'][2] else t for t in threads]
        self.assertTrue(any(name.startswith('M1 (top face)') for name in failures('MSSRH8', (measurement, faces, edges, short))))
        far = [dict(t, start=t['start'] + 19, end=t['end'] + 19) if t['axis'][0] else t for t in threads]     # tapped in the far face
        self.assertTrue(any(name.startswith('M (face A)') for name in failures('MSSRH8', (measurement, faces, edges, far))))


    def test_a_bracket_bore_shallower_than_its_thread_fails(self):
        measurement, faces, edges, threads = build('MSSRH8')
        for label, axis, floor, way in (('M (face A)', 0, 6.0, -1), ('M1 (top face)', 2, None, 1)):
            level = floor
            if level is None:                               # the top face holes: their floor is M1 depth below the top
                level = measurement['bodies'][0]['bbox']['max'][2] - float(cat.BRACKETS['8']['M1_depth'])
            moved = [{k: [x + way if i == axis else x for i, x in enumerate(v)] for k, v in e.items()}
                     if all(abs(v[axis] - level) < 1e-9 for v in e.values()) else e for e in edges['Bracket']]
            self.assertNotEqual(moved, edges['Bracket'], label)
            found = failures('MSSRH8', (measurement, faces, {'Bracket': moved}, threads))
            self.assertIn(f'{label} hole 1 bore reaches the printed thread depth', found)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_page_examples_and_spellings(self):
        for code in ('MSSRA812-300-S10-Q5', 'MSSRW1202-250-F20-V6-S8-Q6', 'MSSR812-300', 'MSSRN812', 'MSSRH8'):
            self.assertEqual(self.same(code), (code, None))
        self.assertEqual(self.same('mssra 812-300-s10-q5'), ('MSSRA812-300-S10-Q5', None))
        self.assertEqual(self.same('MSSRN-812'), ('MSSRN812', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 15)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_size_at_the_ends_of_its_ranges(self):
        for size, (low, high, _, vq, factor) in SIZES.items():
            for length, ok in ((low - 1, False), (low, True), (high, True), (high + 1, False)):
                self.assertEqual(self.same(f'MSSR{size}-{length}')[1] is None, ok, (size, length))
            for v in vq.split('|'):
                largest = int(float(v) * factor)
                if size in ('812', '824') and v == '4':
                    largest = 11
                for s, ok in ((1, False), (2, True), (largest, True), (largest + 1, False)):
                    code = f'MSSRA{size}-{high}-S{s}-Q{v}'
                    self.assertEqual(self.same(code)[1] is None, ok, code)
                    code = f'MSSRW{size}-{high}-F{s}-V{v}-S2-Q{v}'
                    self.assertEqual(self.same(code)[1] is None, ok, code)

    def test_only_a_screw_without_thread_is_refused_for_its_steps(self):
        self.assertIsNone(self.same('MSSRA1236-69-S45-Q9')[1])                     # thread shorter than the nut: offered
        self.assertIsNone(self.same('MSSRW1236-51-F30-V6-S20-Q6')[1])              # 1 mm left
        self.assertIn('no thread', self.same('MSSRW1236-50-F30-V6-S20-Q6')[1])

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(850)
        for _ in range(1500):
            kind = rng.choice([*DESIGN, 'mssra', 'MSSRX', 'MSSRAA'])
            code = kind + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice([*SIZES, '4', '6', '8', '10', '12', '403', '81200'])
            fields = [rng.choice(['300', '30', '49', '600', '05', '30.5', '0', 'X'])]
            if kind.upper() in ('MSSRW',):
                fields += [rng.choice(['F2', 'F11', 'F99', 'F0', 'F2.5']), rng.choice(['V2.5', 'V4', 'V6', 'V9', 'V04'])]
            fields += [rng.choice(['S2', 'S12', 'S45', 'S01', 'Q5']), rng.choice(['Q2.5', 'Q4', 'Q5', 'Q9', 'Q4.0', 'S5'])]
            fields = fields[:rng.choice([0, 1, len(fields), len(fields), len(fields)])]
            fields += rng.choice([[], [], [], ['AQ13.3'], ['SC5', 'SW5'], ['LKC'], ['C10'], ['KC8.55'], ['']])
            code += ''.join('-' + f for f in fields)
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-SQ0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template') or theirs[1] and theirs[1].startswith('`'):      # SolidCraft's readers have only the code's fields
                self.assertIsNone(ours[0], code)
                self.assertRegex(ours[1] or f'accepted {code}', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('MSSRA812-300-S10-Q5', 'MSSRW1202-250-F20-V6-S8-Q6', 'MSSR812-300', 'MSSRN812', 'MSSRH8'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGN.values():
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / f'parametric/{design}/tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, (design, name))

    def test_recipe_and_reader_are_sound(self):
        for design in DESIGN.values():
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)
            self.assertNotIn('g', [c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        for code in ('MSSRA812-300-S10-Q5', 'MSSRW401-60-F4-V2.5-S6-Q2.5', 'MSSR812-300', 'MSSRN812', 'MSSRH8'):
            design = DESIGN[GEN.parse(code).part_type]
            reply = READERS[design].parse(code)[0]
            again = READERS[design].call('fields', reply['configuration'], reply['parameters'])
            written = code.split('-')[0] + ('-' + again['rest'] if 'rest' in again else '')
            self.assertEqual(written, code)
            self.assertEqual(again['size_code'], GEN.parse(code).size)


class ThreadPicks(unittest.TestCase):
    def test_each_thread_is_picked_on_a_bore_of_its_tap_drill(self):
        commands = recipe('nut-bracket')
        self.assertEqual(thread_picks.check_picks(self, commands, 'nut-bracket'), 16)
        for thread, _, live in thread_picks.picks(commands):
            size = re.match(r'M(\d)', thread['designation'])[1]
            drill = float(cat.THREADS[size]['pilot'])
            on = thread_picks.walls(thread_picks.pick_of(thread), live)
            self.assertIn(drill, [2 * c['radius'] for c in on], thread['name'])

if __name__ == '__main__':
    unittest.main()
