"""MISUMI compact-nut ball screws: the printed values, the check on the recipe's own shape, wrong shapes, and the two code readers."""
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

ID = 'misumi.bssc.ball-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGN = GEN.dir / 'parametric' / 'bssc-ball-screw'
READER = rhai_reader.readers(GEN.dir)['bssc-ball-screw']
RECIPE = json.loads((DESIGN / 'bssc-ball-screw.recipe.json').read_text())['commands']
CODES = ('BSSC0802-200', 'BSSC1004-200', 'BSSCK0802-137-F13-P4.5')

# 2019 US p.770, typed from the page: the size table, then the drawings.
TABLE = {'0802': (8, 2, 100, 400, 1.2, 8.15, 7), '1004': (10, 4, 150, 600, 2, 10.25, 8.4)}
ENDS = {'BSSC0802': (7.5, 7.5, '4.5', 38.5), 'BSSCK0802': (8, 13, '4|4.5', 38.5), 'BSSC1004': (10, 10, '6', 44), 'BSSCK1004': (150, 600, '5|6', 44)}
SCREW = {'0802': (9, 6, 6.8, .8, 5.7, .5, .2, 6, 22.5, 'M6x0.75', 7, .5, .3), '1004': (9, 6, 6.8, .8, 5.7, .5, .5, 8, 27, 'M8x1.0', 9, .5, .5)}
NUT = {'0802': (22.5, 16.5, 6, 16, 32, 19, 24, 4.5, None, None, 'M3x0.5', 6), '1004': (31, 20, 11, 22, 41, 25, 31, 4.5, 8, 4.5, 'M4x0.7', 6)}
COLLAR = {'0802': (7, 6, 9.5), '1004': (8, 8, 10)}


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


def build(code, **changed):
    """The replies the recipe's own commands give for `code`: measurement, faces, edges, threads. `changed` overrides parameters."""
    reply = READER.parse(code)[0]
    row = next(c['params']['values'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    given = {k[6:]: v for k, v in row.items() if k.startswith('param:')}
    given.update(reply['parameters'])
    given.update(changed)
    off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}
    values = {'sqrt': math.sqrt}

    def at(v):
        return [at(x) for x in v] if isinstance(v, list) else float(eval(v, {'__builtins__': {}}, values)) if isinstance(v, str) else float(v)
    boxes, faces, edges, volume, threads, sketches, bores = {}, {}, {}, {}, [], {}, []

    def ring(body, x, r, y=0.0, z=0.0):
        edges[body].append({'start': [x, y, z + r], 'mid': [x, y + r, z], 'end': [x, y, z - r]})

    for command in RECIPE:
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind == 'parameters.add':
            raw = given.get(p['name'], p['expression'])
            values[p['name']] = raw if p['unit'] == 'text' else at(raw)
        elif kind == 'sketch.create':
            sketch = p['name']
        elif kind == 'sketch.line':
            assert p['closed']
            sketches[sketch] = at(p['points'])
        elif kind == 'solid.revolve':
            body, profile = p['body_name'], sketches[p['sketch']]
            faces[body], edges[body], total = [], [], 0.0
            for x, r in dict.fromkeys(map(tuple, profile)):
                if r > 1e-9:
                    ring(body, x, r)
            for (x1, r1), (x2, r2) in zip(profile, profile[1:] + profile[:1]):
                total += math.pi * (x2 - x1) / 3 * (r1 * r1 + r1 * r2 + r2 * r2)
                if abs(r1 - r2) < 1e-9 and r1 > 0:
                    faces[body].append({'cylinder': {'radius': r1, 'origin': [x1, 0, 0], 'axis': [1, 0, 0]}})
                elif abs(x1 - x2) < 1e-9:
                    faces[body].append({'plane_normal': [1, 0, 0], 'centroid': [x1, 0, 0]})
            xs, out = [q[0] for q in profile], max(q[1] for q in profile)
            boxes[body], volume[body] = [[min(xs), -out, -out], [max(xs), out, out]], abs(total)
        elif kind == 'solid.box':
            body, = p['targets']
            low = at(p['corner'])
            high = [a + at(p[k]) for a, k in zip(low, ('length', 'width', 'height'))]
            assert low[0] < at('flange_x') and high[0] > boxes[body][1][0] and low[2] < boxes[body][0][2] and high[2] > boxes[body][1][2]
            side, new = (1, low[1]) if low[1] > 0 else (0, high[1])
            boxes[body][side][1] = new
            faces[body].append({'plane_normal': [0, 1 if side else -1, 0], 'centroid': [at('flange_x') + 1, new, 0]})
        elif kind == 'solid.cylinder':
            body, = p['targets']
            base, r, axis = at(p['base']), at(p['diameter']) / 2, 'XYZ'.index(p['axis'])
            faces[body].append({'cylinder': {'radius': r, 'origin': base, 'axis': [int(i == axis) for i in range(3)]}})
            if axis == 0:                                             # a hole of the flange
                bores.append((base, r))
                ends = [max(base[0], at('flange_x')), min(base[0] + at(p['height']), boxes[body][1][0])]
                for x in ends:
                    ring(body, x, r, *base[1:])
        elif kind == 'solid.thread':
            pick, = p['faces']
            source, length = at(p['from']), at(p['length'])
            axis = next(i for i in range(3) if abs(source[i]) >= 1000)
            assert source[axis] > 0
            if pick['body'] == 'Screw':
                end, spot = at('length-step_f-c_thread'), [0, 0, 0]
                assert end - at('thread_end') >= length
            else:
                end, spot = boxes['Nut'][1][2], [at('flange_x+oil_x'), 0, 0]
            threads.append({'designation': p['designation'], 'axis': [int(i == axis) for i in range(3)], 'axis_point': spot,
                            'start': end - length, 'end': end})
    # A counterbore takes away the hole's circle in the right face; the hole then starts at its floor.
    for base, r in bores:
        for base2, r2 in bores:
            if r2 > r and math.dist(base[1:], base2[1:]) < 1e-9:
                right = boxes['Nut'][1][0]
                for edge in edges['Nut']:
                    if abs(edge['start'][0] - right) < 1e-9 and abs(edge['mid'][1] - base[1] - r) < 1e-9 and abs(edge['start'][2] - base[2] - r) < 1e-9:
                        for point in edge.values():
                            point[0] = base2[0]
    measurement = {'bodies': [{'name': n, 'closed': True, 'bbox': {'min': b[0], 'max': b[1]}, 'volume_mm3': volume[n]} for n, b in boxes.items()]}
    return measurement, faces, edges, threads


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
            if 'cylinder' in face:
                c = face['cylinder']
                origin, tip = change(c['origin']), change([a + b for a, b in zip(c['origin'], c['axis'])])
                face['cylinder'] = {'radius': c['radius'], 'origin': origin, 'axis': [b - a for a, b in zip(origin, tip)]}
            else:
                zero = change([0, 0, 0])
                face['plane_normal'] = [a - b for a, b in zip(change(face['plane_normal']), zero)]
    for name in filter(use, edges):
        edges[name] = [{k: change(p) for k, p in e.items()} for e in edges[name]]
    for thread in threads:
        if use('Nut' if thread['axis'][2] else 'Screw'):
            origin, tip = change(thread['axis_point']), change([a + b for a, b in zip(thread['axis_point'], thread['axis'])])
            thread.update(axis_point=origin, axis=[b - a for a, b in zip(origin, tip)])
    return measurement, faces, edges, threads


class Printed(unittest.TestCase):
    def test_tables_and_drawings(self):
        pick = lambda rows, names: {k: tuple(r[n] for n in names.split()) for k, r in rows.items()}
        self.assertEqual(pick(cat.SIZES, 'd lead l_min l_max ball_d center_d root_d'), TABLE)
        self.assertEqual({k: (*v[:2], str(v[2]), v[3]) for k, v in pick(cat.ENDS, 'f_min f_max p_list y_less').items()}, ENDS)
        self.assertEqual(pick(cat.SCREWS, 'support_l support_d groove_far groove_w groove_d c_support c_shoulder seat_d seat_l fine_thread thread_l '
                                          'c_thread c_tip'), SCREW)
        self.assertEqual(pick(cat.NUTS, 'nut_l barrel_l flange_l barrel_d flange_h flange_w pcd hole_d cb_d cb_depth oil_thread oil_depth'), NUT)
        self.assertEqual(pick(cat.COLLARS, 'length bore outer'), COLLAR)
        self.assertEqual(cat.RULES, {'f_per_p': 3, 'hole_angle': 30})
        self.assertEqual({k: r['oil_x'] for k, r in cat.SCALED.items()}, {'0802': 3, '1004': 5.5})

    def test_the_printed_chains_of_lengths_close(self):
        for size in TABLE:
            screw, collar, nut = cat.SCREWS[size], cat.COLLARS[size], cat.NUTS[size]
            self.assertEqual(screw['support_l'] + collar['length'] + screw['seat_l'], cat.ENDS['BSSC' + size]['y_less'])
            self.assertEqual(nut['barrel_l'] + nut['flange_l'], nut['nut_l'])
            self.assertEqual(screw['seat_d'], collar['bore'])
        self.assertEqual([GEN.parse(c).travel for c in ('BSSC0802-200', 'BSSC1004-200')], [200 - 46, 200 - 54])

    def test_the_oil_inlet_is_scaled_from_the_nut(self):
        # Page points x 2.6 of the vector drawing: barrel face, flange faces, center line of the oil inlet.
        for size, (barrel, face, right, axis) in {'0802': (444.396, 533.307, 565.638, 549.475), '1004': (447.389, 538.153, 588.076, 563.109)}.items():
            nut = cat.NUTS[size]
            results = [(axis - face) / (length / printed) for length, printed in (
                (face - barrel, nut['barrel_l']), (right - face, nut['flange_l']), (right - barrel, nut['nut_l']))]
            self.assertEqual(math.floor(round(min(results), 2) * 10) / 10, cat.SCALED[size]['oil_x'])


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

    def test_the_mirror_image_fails(self):
        for code in CODES:
            length = GEN.parse(code).length
            mirrored = moved(build(code), lambda p: [length - p[0], p[1], p[2]])
            self.fails(code, mirrored, '9: support side journal', '6.8:', 'F: last journal', 'fine thread length', 'C left shoulder',
                       'barrel diameter at the left face', 'flange at the right face', 'collar against the right shoulder')

    def test_a_reversed_nut_fails(self):
        for code in CODES:
            box = build(code)[0]['bodies'][1]['bbox']
            ends = box['min'][0] + box['max'][0]
            turned = moved(build(code), lambda p: [ends - p[0], p[1], p[2]], only=('Nut',))
            self.fails(code, turned, 'barrel diameter at the left face', 'flange at the right face')

    def test_an_oil_inlet_on_the_wrong_side_fails(self):
        for code in CODES:
            self.fails(code, moved(build(code), lambda p: [p[0], p[1], -p[2]], only=('Nut',)), 'oil inlet opens at the top')
            quarter = moved(build(code), lambda p: [p[0], -p[2], p[1]], only=('Nut',))
            self.fails(code, quarter, 'oil inlet thread, along Z', 'flange height (Z)', 'flange width over the flats', 'nut hole at')

    def test_swapped_letters_fail(self):
        """Two numbers of the page exchanged in the recipe: the check names the feature."""
        for code in ('BSSC0802-200', 'BSSC1004-200'):
            size = GEN.parse(code).size
            s, n, c = cat.SCREWS[size], cat.NUTS[size], cat.COLLARS[size]
            f = GEN.parse(code).f
            for changed, name in (
                    (dict(support_l=f, step_f=s['support_l']), '9: support side journal'),
                    (dict(support_l=f, step_f=s['support_l']), 'F: last journal'),
                    (dict(groove_far=s['groove_far'] + s['groove_w']), '6.8:'),           # 6.8 read to the near wall
                    (dict(barrel_l=n['flange_l'], flange_l=n['barrel_l']), 'flange thickness'),
                    (dict(barrel_l=n['nut_l']), 'nut length'),                              # 22.5 or 31 read as the barrel alone
                    (dict(flange_h=n['flange_w'], flange_w=n['flange_h']), 'flange height (Z)'),
                    (dict(pcd=n['flange_w']), 'nut hole at'),
                    (dict(collar_l=s['seat_l'], seat_l=c['length']), 'collar length'),
                    (dict(seat_l=s['seat_l'] - c['length']), 'collar and bearing seat'),    # 22.5 or 27 read from the shoulder
                    (dict(thread_l=s['thread_l'] - s['c_thread']), 'fine thread length'),
                    (dict(collar_d=TABLE[size][0] - .5), 'collar outer diameter'),
                    (dict(oil_depth=n['oil_depth'] + 1), 'oil inlet thread depth'),
                    (dict(step_p=s['support_d'] - .7), 'P: last journal diameter'),
                    (dict(length=200 + f), 'L, end face'),                                 # L read without the last journal
                    (dict(length=200 + f), 'Y: nut motion range')):
                with self.subTest(code=code, changed=changed):
                    self.fails(code, build(code, **{k: str(v) for k, v in changed.items()}), name)
        self.fails('BSSC0802-200', build('BSSC0802-200', c_shoulder='0.3', c_tip='0.2'), 'C left shoulder', 'C right end face')
        self.fails('BSSC1004-200', build('BSSC1004-200', cb_depth=str(11 - 4.5)), 'nut hole at y +7.75, z +13.42: counterbore depth')
        self.fails('BSSC1004-200', build('BSSC1004-200', hole_d='8', cb_d='8.5'), 'nut hole at y +7.75, z +13.42: diameter')

    def test_a_counterbore_in_the_wrong_face_fails(self):
        code = 'BSSC1004-200'
        measurement, faces, edges, threads = build(code)
        box = measurement['bodies'][1]['bbox']
        left, right = box['max'][0] - 11, box['max'][0]
        for edge in edges['Nut']:
            radial = [math.hypot(abs(p[1]) - 7.75, abs(p[2]) - 31 * math.sqrt(3) / 4) for p in edge.values()]
            if max(radial) < 4.01 and max(radial) - min(radial) < 1e-6:
                for p in edge.values():
                    p[0] = left + right - p[0]
        self.fails(code, (measurement, faces, edges, threads), 'nut hole at y +7.75, z +13.42: counterbore opens in the right flange face')

    def test_a_chamfer_at_the_wrong_shoulder_and_a_flat_fail(self):
        code = 'BSSC0802-200'
        measurement, faces, edges, threads = build(code)
        for p in [p for e in edges['Screw'] for p in e.values() if abs(p[0] - 163) < 1e-6 and abs(math.hypot(*p[1:]) - 4) < 1e-6]:
            p[1], p[2] = p[1] * .95, p[2] * .95
        self.fails(code, (measurement, faces, edges, threads), 'right shoulder of the ball thread is not chamfered')
        measurement, faces, edges, threads = build(code)
        faces['Screw'].append({'plane_normal': [0, 1, 0], 'centroid': [195, 2, 0]})
        self.fails(code, (measurement, faces, edges, threads), 'flat faces along the axis')

    def test_the_chosen_place_of_the_nut_is_never_counted_as_checked(self):
        for changed in ({}, {'nut_x': '12'}):
            rows = checker.evaluate(GEN.parse('BSSC0802-200'), *build('BSSC0802-200', **changed)).rows
            self.assertEqual([r[0] for r in rows if r[1] == 'nut in the middle of its motion range'], ['GAP'])
        self.fails('BSSC0802-200', build('BSSC0802-200', nut_x='160'), 'nut inside its motion range Y')

    def test_a_curved_face_is_not_a_flat(self):
        code = 'BSSC1004-200'
        measurement, faces, edges, threads = build(code)
        for name in ('Screw', 'Nut'):
            faces[name].append({'surface_type': 'cone', 'plane_normal': [0, 1, 0], 'centroid': [1, 2, 0]})
        self.assertEqual(failures(code, (measurement, faces, edges, threads)), set())

    def test_a_missing_body_or_thread_fails(self):
        code = 'BSSC1004-200'
        measurement, faces, edges, threads = build(code)
        measurement['bodies'] = [b for b in measurement['bodies'] if b['name'] != 'Collar']
        self.fails(code, (measurement, faces, edges, threads), 'closed bodies', 'collar length')
        measurement, faces, edges, threads = build(code)
        self.fails(code, (measurement, faces, edges, threads[:1]), 'threads in the part', 'oil inlet thread')
        self.assertTrue(failures(code, build('BSSC0802-200')))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_page_examples_and_spellings(self):
        for code in ('BSSC1004-200', 'BSSCK0802-200-F10-P4.5', 'BSSCK0802-100-F12-P4'):
            self.assertEqual(self.same(code), (code, None))
        self.assertEqual(self.same('bssc 1004-200'), ('BSSC1004-200', None))
        self.assertEqual(self.same('BSSCK-0802-200-f10-p4.5'), ('BSSCK0802-200-F10-P4.5', None))
        self.assertIsNone(python('BSSZK1004-200-F15-P6')[0])            # an example of p.771 for a type in no table
        self.assertEqual(solidcraft('BSSZK1004-200-F15-P6'), (None, 'no template'))

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 30)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_the_ends_of_every_range(self):
        for size, (_, _, low, high, *_) in TABLE.items():
            for length, ok in ((low - 1, False), (low, True), (high, True), (high + 1, False)):
                self.assertEqual(self.same(f'BSSC{size}-{length}')[1] is None, ok, (size, length))
        for p, longest in (('4', 12), ('4.5', 13)):
            for f, ok in ((7, False), (8, True), (longest, True), (longest + 1, False)):
                self.assertEqual(self.same(f'BSSCK0802-200-F{f}-P{p}')[1] is None, ok, (f, p))
        for p in ('3', '5', '6', '4.0', '4.4'):
            self.assertIn('offered: 4, 4.5', self.same(f'BSSCK0802-200-F10-P{p}')[1])

    def test_no_bssck1004_code_is_accepted(self):
        for f in (8, 10, 15, 18, 150, 600):
            for p in ('5', '6'):
                message = self.same(f'BSSCK1004-200-F{f}-P{p}')[1]
                self.assertIn('no F meets both', message)
                self.assertTrue(message.endswith('BSSC1004-200 has F 10 and P 6'), message)
        self.assertIn('L 100 mm is outside 150 to 600', self.same('BSSCK1004-100-F15-P6')[1])

    def test_every_alteration_names_the_code_without_it(self):
        self.assertEqual(set(cat.ALTERATIONS), {'NC', 'RLC', 'RNC', 'FC', 'SZC', 'KC', 'KLC', 'SC', 'SWC', 'SGC', 'TAS'})
        for mark in cat.ALTERATIONS:
            for base in ('BSSC1004-200', 'BSSCK0802-200-F10-P4'):
                for tail in ('', '5', '-K5-S2'):
                    message = self.same(f'{base}-{mark}{tail}')[1]
                    self.assertIn(f'alteration {mark}, ', message)
                    self.assertTrue(message.endswith(f'but not modeled; without it: {base}'), message)
        self.assertIn('L 99 mm', self.same('BSSC0802-99-NC')[1])         # the length is wrong first

    def test_a_missing_hyphen_is_answered_with_the_code(self):
        for code in ('BSSC1004-200', 'BSSCK0802-200-F10-P4.5'):
            for i in [i for i, c in enumerate(code) if c == '-']:
                self.assertEqual(self.same(code[:i] + code[i + 1:])[1], f'{code[:i] + code[i + 1:]}: did you mean {code}?')

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(770)
        for _ in range(1200):
            code = rng.choice(['BSSC', 'BSSCK', 'bssck', 'BSSC', 'BSS']) + rng.choice(['', '', '', '-', ' ', '.', '--'])
            code += rng.choice(['0802', '1004', '802', '0804', '10', '08021', 'K0802'])
            fields = [rng.choice(['200', '100', '601', '0200', '200.5', '99', 'X'])]
            fields += rng.choice([[], [rng.choice(['F10', 'F8', 'F7.5', 'F150', 'F0', 'F']), rng.choice(['P4', 'P4.5', 'P6', 'P04', 'P'])]])
            fields += rng.choice([[], [], ['NC'], ['KC5'], ['KLC', 'K5', 'S2'], ['5SC'], [''], ['F10']])
            code += ''.join('-' + f for f in fields)
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-FP0.4') + code[at:]])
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
        for code in CODES:
            reply = READER.parse(code)[0]
            again = READER.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['part_type'] + again['joined'], code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('bssc-ball-screw').items():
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
            for words in ('appearance, approximate', 'not a printed dimension', 'a chosen place', 'both machined ends included', 'Not made, endorsed or checked'):
                self.assertIn(words, text)

    def test_each_thread_is_picked_on_its_own_wall(self):
        self.assertEqual(thread_picks.check_picks(self, RECIPE, 'bssc-ball-screw'), 4)
        want = {'FineM6': ('Screw', 6), 'FineM8': ('Screw', 8), 'OilM3': ('Nut', 2.5), 'OilM4': ('Nut', 3.3)}
        for thread, _, live in thread_picks.picks(RECIPE):
            body, across = want[thread['name']]
            self.assertEqual(thread['faces'][0]['body'], body)
            on = [c for c in thread_picks.walls(thread_picks.pick_of(thread), live) if c['body'] == body]
            self.assertIn(across, [round(2 * c['radius'], 6) for c in on], thread['name'])
            self.assertGreaterEqual(max(thread['from']), 1000)          # beyond the longest screw, 600 mm

    def test_each_thread_is_made_with_every_size_of_its_own_row(self):
        rows = {c['params']['name']: {k[6:]: v for k, v in c['params']['values'].items() if k.startswith('param:')}
                for c in RECIPE if c['command'] == 'config.row'}
        live = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
        default, seen = dict(live), []
        for command in RECIPE:
            p = command['params']
            if command['command'] == 'parameters.change':
                live[p['name']] = p['expression']
            elif command['command'] == 'solid.thread':
                row = rows['0802' if p['name'] in ('FineM6', 'OilM3') else '1004']
                differs = {k for k in row if rows['0802'][k] != rows['1004'][k]}
                self.assertEqual({k: live[k] for k in differs}, {k: row[k] for k in differs}, p['name'])
                seen.append(p['name'])
        self.assertEqual(sorted(seen), ['FineM6', 'FineM8', 'OilM3', 'OilM4'])
        self.assertEqual(live, default)

    def test_each_row_has_its_own_threads_and_counterbores(self):
        for command in RECIPE:
            if command['command'] == 'config.row':
                off = {k[9:] for k, v in command['params']['values'].items() if k.startswith('suppress:') and v}
                small = command['params']['name'] == '0802'
                self.assertEqual(off, {'FineM8', 'OilM4', *(f'Counterbore{i}' for i in range(1, 5))} if small else {'FineM6', 'OilM3'})


if __name__ == '__main__':
    unittest.main()
