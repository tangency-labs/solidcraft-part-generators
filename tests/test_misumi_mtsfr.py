"""MISUMI flanged lead screw nuts (flatted and square flange): the printed values, the check, the recipe and the two code readers."""
import csv
import json
import math
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.mtsfr.flanged-nut'
DESIGN = 'mtsfr-flanged-nut'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric' / DESIGN
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]

# 2019 US p.835, typed from the page: d: (P, D, L1, D1, T, P.C.D., K)
STANDARD = {8: (1.5, 15, 20, 30, 5, 22, 4.3), 10: (2, 20, 24, 36, 5, 26, 4.3), 12: (2, 22, 30, 44, 5, 31, 5.4), 14: (3, 22, 30, 44, 5, 31, 5.4),
            16: (3, 28, 35, 51, 6, 38, 6.6), 18: (4, 32, 40, 56, 6, 42, 6.6), 20: (4, 32, 40, 56, 6, 42, 6.6), 22: (5, 36, 50, 61, 7, 47, 6.6),
            25: (5, 36, 50, 61, 7, 47, 6.6), 28: (5, 44, 56, 76, 8, 58, 9), 32: (6, 44, 56, 76, 8, 58, 9), 36: (6, 52, 60, 84, 8, 66, 9),
            40: (6, 58, 70, 98, 10, 76, 11), 50: (8, 68, 80, 109, 10, 85, 11)}
W = {10: 22, 12: 24, 14: 24, 16: 30, 18: 34, 20: 34, 22: 40, 25: 40, 28: 48, 32: 48, 36: 56, 40: 62, 50: 72}
W1 = {14: 33, 16: 38, 20: 42, 22: 47, 25: 47, 28: 58, 32: 58}
PILOT = {d: v[1] for d, v in STANDARD.items()}
OFFERED = {'MTSNR': PILOT, 'MTSNL': {d: v for d, v in PILOT.items() if d > 8}, 'MTSGR': W, 'MTSGL': W, 'MTSCR': W1}
NAMES = ('pitch', 'pilot_d', 'length', 'flange_d', 'flange_t', 'pcd', 'hole_d')
COMMANDS = json.loads((PKG / f'{DESIGN}.recipe.json').read_text())['commands']
HOLES = {'two_hole': (90, 270), 'four_hole': (60, 120, 240, 300), 'square': (0, 90, 180, 270)}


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


def row(code):
    name = READER.parse(code)[0]['configuration']
    return next(c['params'] for c in COMMANDS if c['command'] == 'config.row' and c['params']['name'] == name)['values']


def value(expression, numbers):
    """A recipe expression as a number, in millimeters."""
    text = re.sub(r'\b(sin|cos)\((\d+) deg\)', lambda m: repr(getattr(math, m[1])(math.radians(int(m[2])))), str(expression))
    return float(eval(text, {'__builtins__': {}}, {**numbers, 'sqrt': math.sqrt}))     # our own recipe, names and arithmetic only


def cylinder(radius, y=0.0, z=0.0):
    return {'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': [0, y, z], 'axis': [1, 0, 0]}}


def plane(normal, centroid):
    return {'surface_type': 'plane', 'plane_normal': normal, 'centroid': centroid}


def sliced_volume(v, sides, holes):
    """The volume from thin slices across the axis, each a circle less its segments: another way than the checker's integral over radii."""
    outer, boss, bore, half = v['flange_d'] / 2, v['pilot_d'] / 2, (v['d'] - v['pitch']) / 2, (v['square_w'] if sides == 4 else v['flat_w']) / 2
    segment = lambda r: 0.0 if r <= half else r * r * math.acos(half / r) - half * math.sqrt(r * r - half * half)
    t, length, n = v['flange_t'], v['length'], 4000
    total = 0.0
    for i in range(n):
        x = .5 * (i + .5) / n                          # the two chamfered ends of the flange
        total += 2 * (math.pi * (outer - .5 + x)**2 - sides * segment(outer - .5 + x)) * .5 / n
        x = .4 * (i + .5) / n                          # the round at the boss; the cuts reach 1 mm past the flange
        r = boss + .4 - math.sqrt(.16 - (.4 - x)**2)
        total += (math.pi * r * r - sides * segment(r)) * .4 / n
    total += (math.pi * outer**2 - sides * segment(outer)) * (t - 1) + math.pi * boss**2 * (length - t - .9)
    total += math.pi * (boss**2 * .5 - boss * .25 + .125 / 3)
    return total - math.pi * bore**2 * length - holes * math.pi * v['hole_d']**2 / 4 * t


def built(part, turn=0.0, mirror=False, numbers=None, switched=()):
    """Faces, edges and measurement of the solid that the recipe's own features make from its configuration row."""
    values = row(part.code)
    v = {k.removeprefix('param:'): float(x) for k, x in values.items() if k.startswith('param:')} | (numbers or {})
    on = {k.removeprefix('suppress:') for k, x in values.items() if k.startswith('suppress:') and not x} ^ set(switched)
    bore, boss, outer, t, length, c, f = (v['d'] - v['pitch']) / 2, v['pilot_d'] / 2, v['flange_d'] / 2, v['flange_t'], v['length'], .5, .4
    flip = lambda x: length - x if mirror else x

    def spin(y, z):
        a = math.radians(turn)
        return y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)

    faces = [cylinder(bore), cylinder(boss), cylinder(outer)] + [plane([1, 0, 0], [flip(x), 0, 0]) for x in (0, t, length)]
    half, holes, directions = outer, 0, 0
    for command in COMMANDS:
        p = command['params']
        if p.get('name') not in on:
            continue
        if command['command'] == 'solid.cylinder':
            faces.append(cylinder(value(p['diameter'], v) / 2, *spin(value(p['base'][1], v), value(p['base'][2], v))))
            holes += 1
        elif command['command'] == 'solid.box':
            low = value(p['corner'][1], v)
            y = low if low > 0 else low + value(p['width'], v)
            faces.append(plane([0, 1, 0], [flip(t / 2), y, 0]))
            half, directions = abs(y), directions + 1
        elif p['name'] == 'SquareSides':
            for y, z in ((y, z) for y in (1, -1) for z in (1, -1)):
                side = v['square_w'] / 2 / math.sqrt(2)
                faces.append(plane([0, y / math.sqrt(2), z / math.sqrt(2)], [flip(t / 2), y * side, z * side]))
                directions += 1
    circles = [(outer, c), (outer - c, 0), (outer, t - c), (outer - c, t), (boss, length - c), (boss - c, length), (boss + f, t), (boss, t + f),
               (bore, 0), (bore, length)]
    edges = [{'start': [flip(x), r, 0], 'mid': [flip(x), -r, 0], 'end': [flip(x), 0, r]} for r, x in circles]
    body = {'closed': True, 'volume_mm3': sliced_volume(v, directions, holes), 'bbox': {'min': [0, -half, -outer], 'max': [length, half, outer]}}
    return {'bodies': [body]}, faces, edges, {'part_number': part.code, 'description': READER.parse(part.code)[0]['description']}


def failed(code, shape=None, **changes):
    part = GEN.parse(code)
    return {r[1] for r in checker.evaluate(part, *(shape or built(part, **changes))).rows if not r[0]}


class Printed(unittest.TestCase):
    def test_every_offered_size_has_the_printed_values_in_its_recipe_row(self):
        for typ, across in OFFERED.items():
            self.assertEqual(cat.listed(typ), [str(d) for d in across], typ)
            for d, width in across.items():
                with self.subTest(code=f'{typ}{d}'):
                    got = row(f'{typ}{d}')
                    self.assertEqual(tuple(float(got[f'param:{n}']) for n in NAMES), STANDARD[d])
                    self.assertEqual(float(got['param:d']), d)
                    self.assertEqual(float(got['param:square_w' if typ == 'MTSCR' else 'param:flat_w']), width)

    def test_the_check_reads_the_same_values(self):
        for typ, across in OFFERED.items():
            for d, width in across.items():
                p = GEN.parse(f'{typ}{d}')
                self.assertEqual((p.pitch, p.pilot_d, p.length, p.flange_d, p.flange_t, p.pcd, p.k, p.across), (*STANDARD[d], width), p.code)

    def test_codes_txt_builds_every_code(self):
        self.assertEqual(sorted(l.code for l in GEN.codes() if l.valid), sorted(f'{t}{d}' for t, sizes in OFFERED.items() for d in sizes))

    def test_the_round_flange_has_no_pilot_diameter_in_the_data(self):
        self.assertNotIn('D', cat.ROUND['16'])
        for d, r in cat.ROUND.items():                 # the other printed letters are those of the 2-hole table
            self.assertEqual(tuple(r[n] for n in ('P', 'L1', 'D1', 'T', 'PCD', 'K')), STANDARD[int(d)][:1] + STANDARD[int(d)][2:], d)


class Shape(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_the_recipe_puts_the_holes_where_the_page_draws_them(self):
        for code in ('MTSNR16', 'MTSGR16', 'MTSCR16'):
            part = GEN.parse(code)
            got = sorted(round(a) for r, a, _ in checker.along_x(built(part)[1]) if a is not None)
            self.assertEqual(got, sorted(HOLES[part.shape]), code)

    def test_square_cuts_take_all_outside_the_sides_and_nothing_inside(self):
        """Each region of the sketch is cut along one side of the square; together they must cover the round flange outside W1."""
        loops = [c['params'] for c in COMMANDS if c['command'] == 'sketch.line' and c['params'].get('closed')]
        self.assertEqual(len(loops), 4)
        for d, w in W1.items():
            v = {'square_w': float(w), 'flange_d': float(STANDARD[d][3])}
            regions = [[(value(y, v), value(z, v)) for y, z in p['points']] for p in loops]
            for i in range(720):
                a = math.radians(i / 2 + .1)
                for r in (v['flange_d'] / 2, v['flange_d'] / 2 - .2, w / 2 + .05, w / 2 - .05):
                    y, z = r * math.cos(a), r * math.sin(a)
                    cut = sum(self.inside(y, z, region) for region in regions)
                    self.assertEqual(cut, int((abs(y) + abs(z)) / math.sqrt(2) > w / 2), (d, i / 2, r))

    @staticmethod
    def inside(y, z, region):
        return sum((z1 > z) != (z2 > z) and y < y1 + (z - z1) * (y2 - y1) / (z2 - z1)
                   for (y1, z1), (y2, z2) in zip(region, region[1:] + region[:1])) % 2

    def test_no_cut_reaches_the_boss(self):
        for d, v in STANDARD.items():
            boss = v[1] / 2 + .4
            self.assertGreater(v[5] / 2 - v[6] / 2, boss, d)
            for width in (W.get(d), W1.get(d)):
                self.assertTrue(width is None or width / 2 > boss, d)

    def test_the_mirror_image_fails(self):
        for code in ('MTSNR20', 'MTSGR20', 'MTSCR20'):
            got = failed(code, mirror=True)
            for name in ('T: faces across the axis at x = 0, T and L1 only', 'C0.5 at the free boss end', 'C0.5 at the boss side of the flange',
                         'R0.4 where the boss meets the flange'):
                self.assertIn(name, got, code)

    def test_turned_holes_fail(self):
        for code, turn in (('MTSNR20', 90), ('MTSGR20', 90), ('MTSGR20', 30), ('MTSCR20', 45)):
            got = failed(code, turn=turn)
            self.assertEqual(len(got), 1, (code, turn))
            self.assertTrue(next(iter(got)).startswith('K and P.C.D.'), got)

    def test_holes_60_degrees_from_the_axis_fail(self):
        part = GEN.parse('MTSGR28')
        shape = built(part)
        for f in shape[1]:
            if 'cylinder' in f:
                x, y, z = f['cylinder']['origin']
                f['cylinder']['origin'] = [x, z, y]
        self.assertEqual(failed('MTSGR28', shape), {'K and P.C.D.: 4 holes at 60, 120, 240, 300 degrees'})

    def test_swapped_letters_fail(self):
        """Each pair of printed letters exchanged in the recipe row, and D used for W on the 4-hole flange."""
        v = dict(zip(NAMES, map(float, STANDARD[16])))
        for code, across in (('MTSNR16', 'flat_w'), ('MTSGR16', 'flat_w'), ('MTSCR16', 'square_w')):
            now = v | {across: float(OFFERED[code[:5]][16])}
            for a, b in (('pilot_d', across), ('pcd', across), ('pilot_d', 'pcd'), ('flange_t', 'hole_d'), ('flange_d', 'pcd')):
                if now[a] != now[b]:
                    with self.subTest(code=code, swapped=(a, b)):
                        self.assertTrue(failed(code, numbers={a: now[b], b: now[a]}))
        self.assertIn('W: two flats, left and right', failed('MTSGR16', numbers={'flat_w': 28.0}))
        self.assertIn('D: two flats, left and right', failed('MTSNR16', numbers={'flat_w': 30.0}))
        self.assertIn('W1: four sides, corners up, down, left and right', failed('MTSCR16', numbers={'square_w': 51 / math.sqrt(2)}))

    def test_every_dimension_moved_by_a_tenth_fails(self):
        for code, across in (('MTSNR20', 'flat_w'), ('MTSGR20', 'flat_w'), ('MTSCR20', 'square_w')):
            for name in ('pilot_d', 'length', 'flange_d', 'flange_t', 'pcd', 'hole_d', across):
                with self.subTest(code=code, name=name):
                    self.assertTrue(failed(code, numbers={name: float(row(code)[f'param:{name}']) + .1}))

    def test_a_missing_or_extra_feature_fails(self):
        for code, name in (('MTSNR20', 'HoleTop'), ('MTSNR20', 'HolePlusY'), ('MTSGR20', 'FlatPlusY'), ('MTSGR20', 'HoleTop'),
                           ('MTSCR20', 'SquareSides'), ('MTSCR20', 'HoleMinusY'), ('MTSCR20', 'FlatPlusY')):
            with self.subTest(code=code, name=name):
                self.assertTrue(failed(code, switched=[name]))

    def test_the_compact_size_is_not_the_standard_one(self):
        # p.835, 2-hole, d 16: Compact has D 22, L1 28, D1 40, T 5, P.C.D. 31, K 4.3 and is ordered as MTSPNR16.
        compact = dict(pilot_d=22.0, length=28.0, flange_d=40.0, flange_t=5.0, pcd=31.0, hole_d=4.3, flat_w=22.0)
        self.assertGreater(len(failed('MTSNR16', numbers=compact)), 6)

    def test_the_hand_is_only_in_the_description(self):
        shape = built(GEN.parse('MTSGL20'))
        shape[3]['part_number'] = 'MTSGR20'
        self.assertEqual(failed('MTSGR20', shape), {'screw size, pitch and hand of the thread'})

    def test_unprinted_values_are_gaps_and_never_pass(self):
        rows = checker.evaluate(GEN.parse('MTSCR16'), *built(GEN.parse('MTSCR16'))).rows
        gaps = [r[1] for r in rows if r[0] == checker.GAP]
        self.assertEqual(gaps, ['threaded hole diameter and thread form', 'form of the four corners', 'printed mass'])


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertTrue(lines)
        for line in lines:
            code, message = line[1:].split('  # ', 1)
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_type_and_size_reads_alike_in_both_readers(self):
        for typ in (*cat.TYPES, *cat.NOT_MODELED):
            for d in (*range(7, 52), 100):
                code = f'{typ}{d}'
                with self.subTest(code=code):
                    self.assertEqual(self.same(code)[1] is None, d in OFFERED.get(typ, ()))

    def test_the_round_flange_is_refused_for_its_missing_pilot(self):
        for d in STANDARD:
            message = self.same(f'MTSFR{d}')[1]
            self.assertIn('prints no pilot diameter D', message)
            self.assertEqual(f'did you mean MTRFR{d},' in message, d in (10, 12, 14, 16, 20, 25, 28, 32), message)
        self.assertNotIn('did you mean', self.same('MTSFL16')[1])
        self.assertIn('right-hand thread only', self.same('MTSFL8')[1])

    def test_near_codes_are_offered(self):
        for typ in (*cat.TYPES, *cat.NOT_MODELED):
            for d in range(7, 52):
                if found := re.search(r'did you mean (\w+)', python(f'{typ}{d}')[1] or ''):
                    registry.find(found[1]).parse(found[1])

    def test_letters_in_the_size_are_no_code(self):
        for code in ('MTSGR1A', 'MTSNRX'):
            self.assertIn('is not a MISUMI flanged lead screw nuts ordering code', self.same(code)[1])

    def test_one_spelling_per_part(self):
        for code in ('mtsgr16', 'MTSGR-16', 'MTSGR 16'):
            self.assertEqual(self.same(code), ('MTSGR16', None))

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('MTSNR8', 'MTSGL50', 'MTSCR32'):
            self.assertEqual(registry.find(code).id, ID)

    def test_the_reader_gives_the_description_that_solidcraft_stores(self):
        for code in ('MTSNR8', 'MTSGL20', 'MTSCR32'):
            reply = READER.parse(code)[0]
            self.assertEqual(checker.stated_thread(reply['description']), GEN.parse(code).thread_size, code)
        self.assertIsNone(checker.stated_thread(None))


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables(DESIGN).items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in COMMANDS if c['command'] == 'parameters.add'])

    def test_the_recipe_ends_on_the_row_of_its_defaults(self):
        self.assertEqual(COMMANDS[-1], {'command': 'config.activate', 'params': {'row': 'G16'}})
        defaults = {c['params']['name']: c['params']['expression'] for c in COMMANDS if c['command'] == 'parameters.add'}
        for name, number in row('MTSGR16').items():
            if name.startswith('param:'):
                self.assertEqual(defaults[name[6:]], number, name)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('MTSNL32', 'MTSCR14'):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['size_code'], code)

    def test_proof_dimensions_match_the_printed_outline(self):
        proof = GEN.module('proof')
        for code in ('MTSNR20', 'MTSGR20', 'MTSCR20'):
            build = {'properties': {'bodies': built(GEN.parse(code))[0]['bodies']}}
            for item in proof.dimensions(code, None, None, build):
                self.assertLessEqual(abs(item['ours'] - item['printed']), item['tol'], (code, item['item']))


if __name__ == '__main__':
    unittest.main()
