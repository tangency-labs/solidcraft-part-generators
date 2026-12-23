"""MISUMI L-shaped cast shaft supports: the printed values, the two code readers, the recipes and the check's sides."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.shk.shaft-support')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)

SIZES = (8, 10, 12, 16, 20, 25, 30)


def row(text):
    return tuple(float(v) for v in text.split())


# 2019 US pp.314 and 315, typed from the page a second time, one line per letter for D 8 to 30.
PRINTED = {
    'standard': dict(H='15 20 20 25 25 30 30', L='25 25 25 25 40 40 50', H1='24 30 31 38 43 50 53', T='10 10 10 10 10 10 12', S='6 6 6 6 8 8 10',
                     W='20 20 20 20 26 26 30', W1='15 15 15 15 18 18 20', A='12.5 12.5 12.5 12.5 20 20 25', M='4 4 4 4 6 6 6',
                     L1='13 13 13 13 24 24 30', d='5.5 5.5 5.5 5.5 6.5 6.5 9', mass='60 72 71 79 209 222 369'),
    'slit': dict(H='15 20 20 25 25 30 30', L='25 25 25 30 40 40 50', H1='31 36 38 45 51 58 63', T='12 12 12 12 16 16 20', S='6 6 6 6 8 8 10',
                 W='22 22 22 22 32 32 40', W1='17 17 17 17 24 24 30', A='12.5 12.5 12.5 15 20 20 25', L1='15 15 15 15 24 24 30',
                 d='5.5 5.5 5.5 5.5 6.5 6.5 9', E='11 11 13 15 18 21 24', M='4 4 4 4 6 6 8', d2='4.5 4.5 4.5 4.5 6.5 6.5 9',
                 d1='8 8 8 8 11 11 14', l='4.5 4.5 4.5 4.5 6.5 6.5 9', C='2 2 2 2 2 2 3', mass='72 82 83 114 236 249 417'),
    'side-slit': dict(H='15 20 20 25 25 30 30', L='30 32 32 38 50 50 70', H1='23 29 30 37 40 48 51', T='12 12 12 12 16 16 20', S='6 6 6 6 8 8 10',
                      W='22 22 22 22 32 32 40', W1='17 17 17 17 24 24 30', A='15 16 16 19 25 25 35', L1='20 20 20 26 36 36 48',
                      d='5.5 5.5 5.5 5.5 6.5 6.5 9', E='10 10 10 13 18 18 24', M='4 4 4 4 6 6 8', d2='4.5 4.5 4.5 4.5 6.5 6.5 9',
                      d1='8 8 8 8 11 11 14', l='4.5 4.5 4.5 4.5 6.5 6.5 9', C='2 2 2 2 2 2 3', mass='70 90 90 127 243 271 503'),
}
PRINTED['split'] = dict(PRINTED['side-slit'], E='20 20 20 26 36 36 48', mass='65 85 85 121 230 257 483')
for letters in PRINTED.values():
    letters.update(B1='14 14 14 14 14 14 14', B2='7 8 8 8 8 8 8', B3='2 2 2 2 2 2 2')


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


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


def reply(part, mirrored=False, **moved):
    """A CALCULATED reply of the model for this part, written from the page's letters: SolidCraft did not make it.
    `moved` replaces letters of the model (not of the check); `mirrored` swaps left and right."""
    s = dict(part.spec, D=float(part.size))
    s.update(moved)
    design, L, A, H, H1, T, S, W = part.design, s['L'], s['A'], s['H'], s['H1'], s['T'], s['S'], s['W']
    C, split, M = s.get('C', 0), design == 'split', s['M']
    pilot = s.get('drill', cat.THREADS[f'{M:g}']['pilot'])      # `drill`: another tap drill than the catalogue's
    corner = 1 - math.pi / 4
    faces, threads, bodies = {}, [], []
    x_of = lambda x: L - x if mirrored else x
    for name in checker.body_names(part):
        cap, base = name == 'Cap', name == 'Base'
        low, high = (H + C / 2 if cap else 0), (H - C / 2 if base else H1)
        out = faces[name] = []

        def plane(axis, sign, centroid, area=100.0):
            normal = [0.0, 0.0, 0.0]
            normal[axis] = float(-sign if mirrored and axis == 0 else sign)
            out.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': [x_of(centroid[0]), *centroid[1:]], 'area': area})

        def wall(axis, origin, radius):
            direction = [0.0, 0.0, 0.0]
            direction[axis] = 1.0
            place = [x_of(origin[0]), *origin[1:]]
            place[axis] = 0.0
            out.append({'surface_type': 'cylinder', 'cylinder': {'axis': direction, 'origin': place, 'radius': radius}})

        def thread(axis, point, lo, hi):
            direction = [0.0, 0.0, 0.0]
            direction[axis] = 1.0
            place = [x_of(point[0]), *point[1:]]
            place[axis] = 0.0
            if axis == 0 and mirrored:
                lo, hi = L - hi, L - lo
            threads.append({'designation': f'M{M:g}', 'axis': direction, 'axis_point': place, 'start': lo, 'end': hi})

        bodies.append({'name': name, 'closed': True, 'bbox': {'min': [0, -(T if cap else W), low], 'max': [L, 0, high]}})
        area = T * (high - low) - 2 * corner if cap else W * S + T * (high - S) - (0 if base else 2 * corner)
        if design == 'slit':
            area -= math.pi / 4 * pilot ** 2
        plane(0, -1, (0, -5, high / 2), area)
        plane(0, 1, (L, -5, high / 2), area - 3)
        plane(1, -1, (L / 2, -T, max(low, S) + 2))
        if not cap:
            plane(2, 1, (L / 2, -(W + T) / 2, S))
        if not cap:
            for y, z in ((-W + 1, S - 1), (-T - 1, S + 1)):
                wall(0, (0, y, z), 1)
            wall(1, (L - 1, 0, S - 1), 1)
            for y in (-1, -W + 1):
                wall(2, (L - 1, y, 0), 1)
        if not base:
            for y in (-1, -T + 1):
                wall(0, (0, y, H1 - 1), 1)
            wall(1, (L - 1, 0, H1 - 1), 1)
            if cap:
                wall(2, (L - 1, -1, 0), 1)
        wall(1, (A, 0, H), s['D'] / 2)
        out.extend([{'surface_type': 'cone'}, {'surface_type': 'cone'}])
        if not cap:
            for x in (A - s['L1'] / 2, A + s['L1'] / 2):
                wall(2, (x, -s['W1'], 0), s['d'] / 2)
        if design == 'standard':
            wall(2, (A, -T / 2, 0), pilot / 2)
            thread(2, (A, -T / 2, 0), H + s['D'] / 2, H1)
        elif design == 'slit':
            z = H + s['E']
            plane(0, 1, (A - C / 2, -T / 2, H1 - 2))
            plane(0, -1, (A + C / 2, -T / 2, H1 - 2))
            plane(0, 1, (L - s['l'], -T / 2, z))
            for radius in (pilot / 2, s['d2'] / 2, s['d1'] / 2):
                wall(0, (0, -T / 2, z), radius)
            thread(0, (0, -T / 2, z), 0, A - C / 2)
        else:
            screws = [A - s['E'] / 2, A + s['E'] / 2] if split else [A + s['E']]
            if design == 'side-slit':
                plane(2, -1, (A + s['D'], -T / 2, H + C / 2))
                plane(2, 1, (A + s['D'], -T / 2, H - C / 2))
            for x in screws:
                if not split or cap:
                    plane(2, 1, (x, -T / 2, H1 - s['l']), 30)
                    wall(2, (x, -T / 2, 0), s['d2'] / 2)
                    wall(2, (x, -T / 2, 0), s['d1'] / 2)
                if not cap:
                    wall(2, (x, -T / 2, 0), pilot / 2)
                    plane(2, 1, (x, -T / 2, H - C / 2 - s['pilot_depth']), 8)
                    thread(2, (x, -T / 2, 0), H - C / 2 - s['thread_depth'], H - C / 2)
    return {'bodies': bodies}, faces, threads


def failures(part, **kw):
    return [r[1] for r in checker.evaluate(part, *reply(part, **kw)).rows if not r[0]]


class Printed(unittest.TestCase):
    def test_every_cell_as_typed_a_second_time(self):
        for kind, letters in PRINTED.items():
            self.assertEqual(list(cat.SIZES[kind]), [str(d) for d in SIZES])
            for letter, text in letters.items():
                self.assertEqual(tuple(cat.SIZES[kind][str(d)][letter] for d in SIZES), row(text), (kind, letter))

    def test_scaled_depths_follow_the_drawn_lengths(self):
        drawn = {}
        for r in cat.read_csv(cat.DATA / 'drawing.csv'):
            drawn.setdefault(r['design'], {})[r['letter']] = float(r['points'])
        for kind in ('side-slit', 'split'):
            for d in SIZES:
                spec = cat.SIZES[kind][str(d)]
                scale = min((d if n == 'D' else spec[n]) / drawn[kind][n] for n in ('H1', 'H', 'S', 'C', 'B2', 'B3', 'D'))
                for name, column in (('thread', 'thread_depth'), ('pilot', 'pilot_depth')):
                    self.assertEqual(spec[column], math.floor(drawn[kind][name] * scale * 10 + 1e-9) / 10, (kind, d, name))
                self.assertLess(spec['thread_depth'], spec['pilot_depth'])
                self.assertLess(spec['pilot_depth'], spec['H'] - spec['C'] / 2 - spec['S'] + 2)


class Readers(unittest.TestCase):
    def test_codes_read_the_same(self):
        codes = [f'{t}{d}' for t in cat.TYPES for d in SIZES]
        self.assertEqual(len(codes), 84)
        for code in codes + ['shksbt-8', 'SHKPMT 12']:
            expected = code.upper().replace('-', '').replace(' ', '')
            self.assertEqual(python(code), (expected, None), code)
            self.assertEqual(solidcraft(code), (expected, None), code)

    def test_refusals_say_why_in_the_same_words(self):
        for code, words in {
            'SHKLB8': 'the type is printed with a T, SHKLBT; order SHKLBT8',
            'SHKWS30': 'order SHKWST30',
            'SHKSM13': 'the type is printed with a T, SHKSMT (2019',
            'SHKLAT8': 'SHKLAT is not a printed type; printed: SHKLBT, SHKLMT, SHKLST (2019 US catalog p.314)',
            'SHKPKT12': 'SHKPKT is not a printed type',
            'SHKLBT15': 'D 15 is not listed for SHKLBT (2019 US catalog p.314); listed: 8, 10, 12, 16, 20, 25, 30',
            'SHKPBT6': 'D 6 is not listed for SHKPBT (2019 US catalog p.315)',
            'SHKLBT08': 'order SHKLBT8',
            'SHKWMT8.0': 'order SHKWMT8',
        }.items():
            number, message = python(code)
            self.assertIsNone(number, code)
            self.assertIn(words, message, code)
            self.assertEqual(solidcraft(code), (None, message), code)

    def test_codes_txt(self):
        lines = (GEN.dir / 'codes.txt').read_text().split()
        for code in lines:
            number, _ = python(code.lstrip('!'))
            self.assertEqual(number is None, code.startswith('!'), code)
            self.assertEqual(solidcraft(code.lstrip('!'))[0], number, code)
        self.assertEqual(sum(not c.startswith('!') for c in lines), 84)


class Recipes(unittest.TestCase):
    def test_static_and_tapped_holes_by_size(self):
        for design, kind in cat.DESIGNS.items():
            commands = recipe(design)
            names = [c['params']['name'] for c in commands if c['command'] == 'parameters.add']
            self.assertLessEqual(len(names), 64)
            self.assertNotIn('g', names)
            rows = [c['params'] for c in commands if c['command'] == 'config.row']
            self.assertEqual([r['name'] for r in rows], [str(d) for d in SIZES])
            for r in rows:
                m = f"M{cat.SIZES[kind][r['name']]['M']:g}"
                for key, suppressed in r['values'].items():
                    if key.startswith('suppress:'):
                        self.assertEqual(suppressed, not key.endswith(m), (design, r['name'], key))
            defaults = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
            for key, value in rows[-1]['values'].items():
                if key.startswith('param:'):
                    self.assertEqual(defaults[key[6:]], value, (design, key))
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)


    def test_plain_constructions(self):
        for design in cat.DESIGNS:
            for c in recipe(design):
                p = c['params']
                self.assertNotEqual(c['command'], 'sketch.fillet', design)
                self.assertNotEqual(p.get('operation'), 'intersect', (design, p.get('name')))
                self.assertNotEqual(p.get('direction'), 'symmetric', (design, p.get('name')))

    def test_each_thread_is_added_on_a_part_of_its_own_size_row(self):
        for design in cat.DESIGNS:
            now, defaults, rows, threads = {}, {}, [], []
            for c in recipe(design):
                name, p = c['command'], c['params']
                if name == 'parameters.add' and p['unit'] == 'mm':
                    defaults[p['name']] = now[p['name']] = p['expression']
                elif name == 'parameters.change':
                    now[p['name']] = p['expression']
                elif name == 'solid.thread':
                    threads.append((p, dict(now)))
                elif name == 'config.configure':
                    self.assertEqual(now, defaults, design)
                elif name == 'config.row':
                    rows.append(p['values'])
            self.assertTrue(threads)
            for p, sizes in threads:
                own = f"suppress:{p['name']}"
                matching = [r for r in rows if not r[own]]
                self.assertIn(sizes, [{n: r.get(f'param:{n}', defaults[n]) for n in defaults} for r in matching], (design, p['name']))
                v = {n: float(x) for n, x in sizes.items()}
                point = p['faces'][0]['point']
                drill = cat.THREADS[p['designation'][1:]]['pilot']
                if design == 'shklb-slit':                                   # along x, in the left half
                    off = math.hypot(point[1] + v['block_t'] / 2, point[2] - v['height'] - v['screw_e'])
                    self.assertTrue(0 < point[0] < v['bore_x'] - v['slit_c'] / 2, (design, p['name']))
                else:                                                        # along z
                    screw = v['bore_x']
                    if design == 'shklb-side-slit':
                        screw += v['screw_e']
                    if design == 'shklb-split':
                        screw += v['screw_e'] / 2 * (-1 if 'Left' in p['name'] else 1)
                    off = math.hypot(point[0] - screw, point[1] + v['block_t'] / 2)
                    low, high = ((v['height'] + v['shaft_d'] / 2, v['top_h1']) if design == 'shklb-standard' else
                                 (v['height'] - v['slit_c'] / 2 - v['thread_depth'], v['height'] - v['slit_c'] / 2))
                    self.assertTrue(low < point[2] < high, (design, p['name']))
                self.assertAlmostEqual(off, drill / 2, delta=.001, msg=(design, p['name']))


class Check(unittest.TestCase):
    CODES = [f'SHK{k}BT{d}' for k in 'LSWP' for d in SIZES]

    def test_the_calculated_model_passes(self):
        for code in self.CODES:
            self.assertEqual(failures(GEN.parse(code)), [], code)

    def test_the_mirror_image_fails(self):
        for code in self.CODES:
            found = failures(GEN.parse(code), mirrored=True)
            self.assertTrue(any('left face area' in n for n in found), (code, found))
            self.assertTrue(any('R1 edges' in n for n in found), (code, found))

    def test_no_tap_drill_is_verified(self):
        for d in SIZES:
            part = GEN.parse(f'SHKSBT{d}')
            drill = cat.THREADS[f"{part.spec['M']:g}"]['pilot'] - .2
            self.assertEqual(failures(part, drill=drill), [], d)

    def test_swapped_letters_fail(self):
        for code, letters in (('SHKLBT8', ('W', 'W1')), ('SHKLBT20', ('H', 'W')), ('SHKSBT12', ('E', 'A')), ('SHKWBT16', ('E', 'L1')),
                              ('SHKWBT20', ('l', 'C')), ('SHKPBT8', ('L1', 'A')), ('SHKLBT10', ('T', 'S')), ('SHKPBT30', ('T', 'W1'))):
            part = GEN.parse(code)
            one, two = letters
            moved = {one: part.spec[two], two: part.spec[one]}
            self.assertTrue(failures(part, **moved), (code, letters))


if __name__ == '__main__':
    unittest.main()
