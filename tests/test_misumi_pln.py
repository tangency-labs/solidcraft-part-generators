"""MISUMI precision lock nuts: the printed values, the check on the recipe's own shape, the recipe rows and the two code readers."""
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

ID = 'misumi.pln.precision-lock-nut'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/precision-lock-nut'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['precision-lock-nut']

# 2019 US p.1062, typed from the page: M -> pitch, D, d, B, S, T, number of set screws, m, torque.
PRINTED = {8: (.75, 16, 11, 8, 3, 2, 2, 4, 3.5), 10: (1, 18, 13, 8, 3, 2, 2, 4, 3.5), 12: (1, 20, 16, 8, 3, 2, 2, 4, 3.5),
           15: (1, 25, 21, 8, 3, 2, 2, 4, 3.5), 17: (1, 28, 23, 10, 4, 2, 2, 5, 4.5), 20: (1, 32, 27, 10, 4, 2, 3, 5, 4.5),
           25: (1.5, 38, 33, 12, 5, 2, 3, 6, 8), 30: (1.5, 45, 40, 12, 5, 2, 3, 6, 8), 35: (1.5, 52, 47, 12, 5, 2, 3, 6, 8),
           40: (1.5, 58, 52, 14, 6, 2.5, 3, 6, 8), 45: (1.5, 65, 59, 14, 6, 2.5, 3, 6, 8), 50: (1.5, 70, 64, 14, 6, 2.5, 3, 8, 18),
           55: (2, 75, 68, 16, 7, 3, 3, 8, 18), 60: (2, 80, 73, 16, 7, 3, 3, 8, 18)}
COLUMNS = ('pitch', 'D', 'd', 'B', 'S', 'T', 'screws', 'm', 'torque')
SLOTS = {'SlotUpperPlusY': 45, 'SlotUpperMinusY': 135, 'SlotLowerMinusY': 225, 'SlotLowerPlusY': 315}
LISTED = ', '.join(map(str, PRINTED))
RUNS = 'slot at 45 degrees runs to the far end, from the shoulder or through the raised face'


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


def recipe():
    return json.loads((PKG / 'precision-lock-nut.recipe.json').read_text())['commands']


def turned(y, z, degrees):
    """(along, across) of a point in the YZ plane, seen from the direction `degrees`."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return y * c + z * s, z * c - y * s


def built(code):
    """The recipe followed by calculation for `code`: the profile [(x, r)], the slots {name: [floor, low side, high side, start, stop]} and the
    set-screw holes {name: [x, direction, radius, how far out it starts, how far out it ends]}."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in recipe() if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in recipe() if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items() if k.startswith('param:')})
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    numbers = {k: float(v) for k, v in values.items() if k not in ('part_type', 'size_code')}
    at = lambda v: float(v) if not isinstance(v, str) else float(eval(v, {'__builtins__': {}, 'sqrt': math.sqrt}, numbers))
    profile, slots, holes, sketch, offset = [], {}, {}, None, 0
    for command in recipe():
        p = command['params']
        if command['command'] == 'sketch.create':
            offset = at(p.get('offset', 0))
        elif command['command'] == 'sketch.line':
            sketch = [[at(v) for v in point] for point in p['points']]
        elif command['command'] == 'solid.revolve':
            profile = sketch
        elif command['command'] == 'solid.extrude':
            corners = [turned(y, z, SLOTS[p['name']]) for y, z in sketch]
            along, across = sorted({round(a, 9) for a, _ in corners}), sorted({round(c, 9) for _, c in corners})
            assert len(along) == len(across) == 2 and along[1] > profile[3][1], p['name']         # a square cutter, open to the outside
            slots[p['name']] = [along[0], *across, offset, offset + at(p['distance'])]
        elif command['command'] == 'solid.cylinder' and p['name'] not in off:
            base, axis = [at(v) for v in p['base']], [0, 0, 1] if p['axis'] == 'Z' else p['axis']
            assert abs(math.hypot(*axis) - 1) < 1e-12 and abs(base[1] * axis[2] - base[2] * axis[1]) < 1e-12
            ends = [base[1] * axis[1] + base[2] * axis[2]]
            ends.append(ends[0] + at(p['height']))
            side = 1 if sum(ends) > 0 else -1
            angle = math.degrees(math.atan2(side * axis[2], side * axis[1])) % 360
            holes[p['name']] = [base[0], angle, at(p['diameter']) / 2, *sorted(side * e for e in ends)]
    return profile, slots, holes


def measured(profile, slots, holes):
    """inspect.measure, model.faces and model.edges of the profile revolved about X, less the slots and the holes."""
    (x0, bore), (_, boss), (step, _), (_, outer), (x1, _), _ = profile
    unit = lambda a, b, degrees: [a * math.cos(math.radians(degrees)) - b * math.sin(math.radians(degrees)),
                                  a * math.sin(math.radians(degrees)) + b * math.cos(math.radians(degrees))]
    faces = [{'cylinder': {'radius': r, 'origin': [x0, 0, 0], 'axis': [1, 0, 0]}, 'centroid': [(x0 + x1) / 2, 0, 0]} for r in (bore, boss, outer)]
    faces += [{'plane_normal': [1, 0, 0], 'centroid': [x, 0, 0]} for x in sorted({x0, step, x1})]
    arc = lambda x, r: {'start': [x, *unit(r, 0, 80)], 'mid': [x, *unit(r, 0, 90)], 'end': [x, *unit(r, 0, 100)]}
    edges = [arc(x0, bore), arc(x1, bore), arc(x0, boss), arc(step, boss), arc(step, outer), arc(x1, outer)]
    volume = math.pi * ((boss**2 - bore**2) * (step - x0) + (outer**2 - bore**2) * (x1 - step))
    for name, (floor, low, high, start, stop) in slots.items():
        degrees, start, stop = SLOTS[name], max(start, x0), min(stop, x1)
        ring = max(start, step)                                             # where the cutter meets the outer ring
        middle = (ring + stop) / 2
        if floor < boss and start < step:                                   # the floor's flat on the raised face
            for side in (-1, 1):
                across = (low + high) / 2 + side * math.sqrt(boss**2 - floor**2)
                edges.append({k: [x, *unit(floor, across, degrees)] for k, x in (('start', start), ('mid', (start + step) / 2), ('end', step))})
        faces.append({'plane_normal': [0, *unit(1, 0, degrees)], 'centroid': [middle, *unit(floor, (low + high) / 2, degrees)]})
        for side in (low, high):
            faces.append({'plane_normal': [0, *unit(0, 1, degrees)], 'centroid': [middle, *unit((floor + outer) / 2, side, degrees)]})
            edges.append({k: [x, *unit(floor, side, degrees)] for k, x in (('start', ring), ('mid', middle), ('end', stop))})
        n = 400                                           # midpoint rule: independent of the checker's closed form
        for i in range(n):
            c = low + (i + .5) * (high - low) / n
            volume -= (math.sqrt(outer**2 - c * c) - floor) * (high - low) / n * (max(stop, step) - max(start, step))
            volume -= max(0, math.sqrt(max(0, boss**2 - c * c)) - floor) * (high - low) / n * max(0, step - start)
    for x, degrees, radius, start, stop in holes.values():
        wall = [x, *unit((max(start, bore) + min(stop, outer)) / 2, 0, degrees)]
        for half in (1, -1):                              # SolidCraft gives a round wall in one or more pieces, their axes in either direction
            faces.append({'cylinder': {'radius': radius, 'origin': [x, *unit(half * 3, 0, degrees)], 'axis': [0, *unit(half, 0, degrees)]}, 'centroid': wall})
        n = 400
        for i in range(n):
            c = -radius + (i + .5) * 2 * radius / n
            inside, outside = max(start, math.sqrt(bore**2 - c * c)), min(stop, math.sqrt(outer**2 - c * c))
            volume -= 2 * math.sqrt(radius**2 - c * c) * (outside - inside) * 2 * radius / n
    return {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': {'min': [x0, -outer, -outer], 'max': [x1, outer, outer]}}]}, faces, edges


def failed(code, change=None):
    shape = built(code)
    if change:
        change(*shape)
    return {r[1] for r in checker.evaluate(GEN.parse(code), *measured(*shape)).rows if not r[0]}


class Printed(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual({int(k): tuple(float(r[c]) for c in COLUMNS) for k, r in cat.SIZES.items()}, PRINTED)
        for key, row in cat.SIZES.items():
            self.assertEqual(row['M'], key)

    def test_types(self):
        same = ('4140 alloy steel or equivalent', '28-32 HRC', 'black oxide')
        self.assertEqual({k: (t['grade'], t['perpendicularity'], t['material'], t['hardness'], t['surface']) for k, t in cat.TYPES.items()},
                         {'PLNY': ('standard', '0.005', *same), 'PLN': ('high-grade', '0.002', *same)})

    def test_drawing(self):
        self.assertEqual(cat.DRAWING, {'boss_height': .5, 'slots': 4, 'screw_angle': 110, 'screw_angle_two': 180})
        status = {r['key']: r['status'] for r in cat._load('drawing.csv').values()}
        self.assertEqual(status, {'boss_height': 'labelled', 'slots': 'measured', 'screw_angle': 'measured', 'screw_angle_two': 'approximate'})

    def test_only_m12_and_m15_slots_reach_into_the_raised_face(self):
        cut = {m: round(d / 2 - (math.sqrt(D * D - S * S) / 2 - T), 2) for m, (_, D, d, _, S, T, *_) in PRINTED.items()
               if math.sqrt(D * D - S * S) / 2 - T < d / 2}
        self.assertEqual(cut, {12: .11, 15: .09})

    def test_properties_follow_the_page(self):
        for m, (pitch, *_, screws, size, torque) in PRINTED.items():
            for typ, flat in (('PLN', '0.002'), ('PLNY', '0.005')):
                props = READER.parse(f'{typ}{m}')[0]['properties']
                self.assertEqual(props['end_face_perpendicularity'], flat + ' mm max')
                self.assertEqual(props['set_screws'], f'{screws} x M{size}')
                self.assertEqual(float(props['set_screw_torque_max'].removesuffix(' N-m')), torque)
                shown = re.fullmatch(r'M(\d+) x ([0-9.]+), ISO class 4H', props['thread_size']).groups()
                self.assertEqual((int(shown[0]), float(shown[1])), (m, pitch))
                self.assertIn('approximate), because the page does not draw' if screws == 2 else 'them is measured from the drawing', props['description'])


class Shape(unittest.TestCase):
    def test_recipe_rows_are_the_printed_values(self):
        rows = {c['params']['name']: c['params']['values'] for c in recipe() if c['command'] == 'config.row'}
        self.assertEqual(list(rows), [str(m) for m in PRINTED])
        for m, (_, D, d, B, S, T, screws, size, _) in PRINTED.items():
            values = rows[str(m)]
            self.assertEqual({k: float(v) for k, v in values.items() if k.startswith('param:')},
                             {'param:thread_d': m, 'param:outer_d': D, 'param:boss_d': d, 'param:width': B, 'param:slot_w': S, 'param:slot_t': T, 'param:screw_d': size})
            self.assertEqual({k: v for k, v in values.items() if k.startswith('suppress:')},
                             {'suppress:SetScrewHole2of2': screws == 3, 'suppress:SetScrewHole2of3': screws == 2, 'suppress:SetScrewHole3of3': screws == 2})

    def test_every_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_a_small_and_a_large_nut_followed_by_hand(self):
        for code, points, floor, half, middle, stop in (('PLN8', [(0, 4), (0, 5.5), (.5, 5.5), (.5, 8), (8, 8), (8, 4)], math.sqrt(247) / 2 - 2, 1.5, 4.25, 9),
                                                        ('PLNY60', [(0, 30), (0, 36.5), (.5, 36.5), (.5, 40), (16, 40), (16, 30)], math.sqrt(6351) / 2 - 3, 3.5, 8.25, 41)):
            profile, slots, holes = built(code)
            for got, point in zip(profile, points, strict=True):
                self.assertAlmostEqual(math.dist(got, point), 0)
            self.assertEqual(set(slots), set(SLOTS))
            for got in slots.values():
                self.assertAlmostEqual(math.dist(got[:4], (floor, -half, half, 0)), 0)
                self.assertGreater(got[4], points[4][0])                       # the cutters end past the far end face
            self.assertEqual(sorted(round(h[1], 9) for h in holes.values()), [90, 270] if code == 'PLN8' else [90, 200, 340])
            for x, _, radius, start, end in holes.values():
                self.assertAlmostEqual(math.dist((x, radius, end), (middle, 2 if code == 'PLN8' else 4, stop)), 0)
                self.assertLess(math.hypot(start, radius), points[0][1])       # the cutter starts inside the bore

    def test_the_set_screw_holes_miss_the_slots_and_both_ends(self):
        for m in PRINTED:
            profile, slots, holes = built(f'PLN{m}')
            outer = profile[3][1]
            for x, degrees, radius, *_ in holes.values():
                self.assertTrue(profile[2][0] < x - radius and x + radius < profile[4][0], m)
                for name, (floor, low, high, *_) in slots.items():
                    apart = abs((degrees - SLOTS[name] + 180) % 360 - 180)
                    self.assertGreater(apart, math.degrees(math.asin(radius / outer) + math.asin(high / outer)) + 1, (m, name))

    def test_a_wrong_dimension_fails(self):
        def move(indexes, axis, by):
            def change(profile, slots, holes):
                for i in indexes:
                    profile[i][axis] += by
            return change
        self.assertEqual(failed('PLNY20'), set())
        self.assertIn('B width', failed('PLNY20', move((4, 5), 0, .5)))                 # B counted from the shoulder
        self.assertIn('0.5 raised face to shoulder', failed('PLNY20', move((2, 3), 0, .12)))
        self.assertIn('d wall of the raised end face', failed('PLNY20', move((1, 2), 1, .5)))
        self.assertIn('d rim of the face at x = 0', failed('PLNY20', move((1, 2), 1, .5)))
        self.assertIn('D outside wall', failed('PLNY20', move((3, 4), 1, .05)))
        self.assertIn('M nominal thread diameter (plain bore)', failed('PLNY20', move((0, 5), 1, -.54)))

    def test_a_nut_turned_around_fails(self):
        shape = measured(*built('PLNY20'))
        for face in shape[1]:
            face['centroid'][0] = 10 - face['centroid'][0]
        for edge in shape[2]:
            for point in edge.values():
                point[0] = 10 - point[0]
        bad = {r[1] for r in checker.evaluate(GEN.parse('PLNY20'), *shape).rows if not r[0]}
        self.assertLessEqual({'d rim of the face at x = 0', '0.5 raised face to shoulder'}, bad)

    def test_a_wrong_slot_fails(self):
        def edit(index, by):
            def change(profile, slots, holes):
                slots['SlotUpperPlusY'][index] += by
            return change
        floor = 'T floor of the slot at 45 degrees, from the axis'
        self.assertIn(floor, failed('PLNY20', edit(0, 14 - built('PLNY20')[1]['SlotUpperPlusY'][0])))             # D/2 - T
        self.assertIn('S width of the slot at 45 degrees', failed('PLNY20', edit(2, .1)))
        self.assertIn('slot at 45 degrees, centered', failed('PLNY20', edit(1, .1)))
        self.assertIn(RUNS, failed('PLNY20', edit(4, -4)))
        self.assertIn(RUNS, failed('PLNY20', edit(3, 1)))
        missing = failed('PLNY20', lambda profile, slots, holes: slots.pop('SlotLowerMinusY'))
        self.assertLessEqual({'S width of the slot at 225 degrees', 'volume of the nominal shape'}, missing)

    def test_floors_at_d_half_less_t_fail(self):
        for m, (_, D, _, _, _, T, *_) in PRINTED.items():
            def change(profile, slots, holes):
                for slot in slots.values():
                    slot[0] = D / 2 - T
            bad = failed(f'PLN{m}', change)
            self.assertLessEqual({f'T floor of the slot at {a} degrees, from the axis' for a in SLOTS.values()}, bad, m)

    def test_a_slot_that_leaves_a_ledge_on_the_raised_face_fails(self):
        def change(profile, slots, holes):
            slots['SlotUpperPlusY'][3] = .5
        for code in ('PLN12', 'PLNY15'):
            self.assertIn(RUNS, failed(code, change))

    def test_a_wrong_set_screw_hole_fails(self):
        def edit(name, index, by):
            def change(profile, slots, holes):
                holes[name][index] += by
            return change
        for code, last in (('PLNY20', 'SetScrewHole3of3'), ('PLN12', 'SetScrewHole2of2')):
            count = PRINTED[int(code.lstrip('PLNY'))][6]
            self.assertIn('m number of set-screw holes', failed(code, lambda profile, slots, holes: holes.pop(last)))
            self.assertIn('m set-screw hole 1, size', failed(code, edit('SetScrewHole1', 2, -.4)))
            self.assertIn('m set-screw hole 1, middle of the outside wall', failed(code, edit('SetScrewHole1', 0, -.25)))      # the middle of B
            self.assertEqual(failed(code, edit(last, 3, PRINTED[int(code.lstrip('PLNY'))][1] / 2 - 1)), {'volume of the nominal shape'})   # stops short
            self.assertEqual(count, len(built(code)[2]))
        self.assertEqual(failed('PLNY20', edit('SetScrewHole3of3', 1, 10)), {'m set-screw hole 2, direction'})      # 120 instead of 110 degrees; counted by direction

    def test_the_undrawn_angle_is_never_counted_as_a_pass(self):
        rows = {r[1]: r[0] for r in checker.evaluate(GEN.parse('PLN12'), *measured(*built('PLN12'))).rows}
        self.assertEqual({rows[f'm set-screw hole {i}, direction'] for i in (1, 2)}, {checker.GAP})

    def test_the_expected_volume_against_the_midpoint_rule(self):
        for m in PRINTED:
            body = measured(*built(f'PLN{m}'))[0]['bodies'][0]
            self.assertAlmostEqual(checker.volume(GEN.parse(f'PLN{m}')) / body['volume_mm3'], 1, places=5)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_number_from_1_to_120_in_both_types(self):
        for typ in ('PLN', 'PLNY'):
            for m in range(1, 121):
                code = f'{typ}{m}'
                want = (code, None) if m in PRINTED else (None, f'{code}: M{m} is not listed (2019 US catalog p.1062); listed: {LISTED}')
                self.assertEqual(self.same(code), want)

    def test_codes_txt_builds_every_offered_code(self):
        self.assertEqual({l.code for l in GEN.codes() if l.valid}, {f'{t}{m}' for t in ('PLN', 'PLNY') for m in PRINTED})

    def test_one_spelling_per_part(self):
        for code in ('PLNY20', 'plny20', 'PLNY-20', 'PLNY 20'):
            self.assertEqual(self.same(code), ('PLNY20', None))
        self.assertEqual(self.same('pln-20'), ('PLN20', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 10)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_a_near_code_is_named_and_a_far_one_is_not(self):
        for code, meant in (('PLNM8', 'PLN8'), ('PLNYM60', 'PLNY60'), ('PLN010', 'PLN10'), ('PLN12X1', 'PLN12'), ('PLN12X1.0', 'PLN12'),
                            ('PLNYM25X1.5', 'PLNY25'), ('PLN-Y-50', 'PLNY50'), ('PLN Y8', 'PLNY8'), ('PLNY55X2', 'PLNY55')):
            self.assertTrue((self.same(code)[1] or '').endswith(f': did you mean {meant}?'), code)
        for code in ('PLN12X1.5', 'PLNM11', 'PLN0', 'PLNX', 'PLN10X', 'PLN8X0.75X', 'PLNY', 'PLN-YY8', 'PLN10.'):
            self.assertNotIn('did you mean', self.same(code)[1], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1062)
        for _ in range(900):
            code = (rng.choice(['PLN', 'PLNY', 'plny', 'PLNS']) + rng.choice(['', '', '-', ' ', 'M', '0', '--', '-Y-', '-Y'])
                    + rng.choice([*cat.SIZES, '9', '100']) + rng.choice(['', '', '', 'X0.75', 'X1', 'X1.0', 'X1.5', 'X2', '-1', '.0']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-YNMX0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('PLNY8', 'PLN20', 'PLN60'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('precision-lock-nut').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in recipe() if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        """fields() gives the values resolve() stored, so an edited part keeps its code."""
        for code in ('PLNY8', 'PLN60'):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['size_code'], code)

    def test_proof_section_misses_the_holes_and_claims_no_match(self):
        proof = GEN.module('proof')
        for m in PRINTED:
            spec, part = proof.drawing(f'PLN{m}'), GEN.parse(f'PLN{m}')
            self.assertEqual(spec['size_mm'], (part.outer_d, part.outer_d))
            self.assertTrue(spec['schematic'])
            self.assertTrue(part.boss_h < spec['at'] < (part.boss_h + part.width - part.screw_d) / 2, m)

    def test_proof_outline_is_scaled_by_the_arcs_not_by_their_control_points(self):
        """Four quarter arcs of radius 27.288 pt, each one cubic, as between the slots of p.1062: D 32 gives 1.7055 pt per mm."""
        from unittest import mock
        from runtime.proof import drawing
        proof, radius, half = GEN.module('proof'), 27.288, math.radians(38)
        reach, items = 4 / 3 * math.tan(half / 2), []
        for middle in (0, 90, 180, 270):
            a, b = math.radians(middle) - half, math.radians(middle) + half
            at = lambda t, k: (255 + radius * (math.cos(t) - k * reach * math.sin(t)), 133 + radius * (math.sin(t) + k * reach * math.cos(t)))
            items.append(('c', at(a, 0), at(a, 1), at(b, -1), at(b, 0)))
        page = [{'op': 'stroke', 'width': proof.STROKE_PT, 'items': items}]
        with mock.patch.object(drawing, 'page_paths', return_value=page):
            read = proof.outline('PLN20', Path('unused.pdf'), proof.drawing('PLN20'))
        self.assertAlmostEqual(read['pt_per_mm'], 2 * radius / 32, places=3)


if __name__ == '__main__':
    unittest.main()
