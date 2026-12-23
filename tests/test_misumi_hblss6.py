"""MISUMI 6 series brackets: the printed values, the check (sides, swapped letters, mirror images, taps), the recipes and the two code readers."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from runtime.check import label
from tests import rhai_reader, thread_picks

GEN = next(g for g in registry.generators() if g.id == 'misumi.hblss6.bracket')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
SETS = ['SET', 'SST', 'SEU', 'SSU', 'SEP', 'SSP']
SHAPES = list(cat.THIN) + list(cat.FLANGE) + list(cat.TRIANGLE)


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def built(code):
    """The inspect.measure, model.faces and model.threads replies for the recipe's features of `code`: whole faces of each feature, not
    trimmed by the later ones."""
    design = GEN.parse(code).design
    commands = recipe(design)
    reply = READERS[design].parse(code)[0]
    row = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    off = {k.removeprefix('suppress:') for k, v in row.items() if k.startswith('suppress:') and v}
    names = {c['params']['name']: float(c['params']['expression']) for c in commands
             if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    names.update({k.removeprefix('param:'): float(v) for k, v in row.items() if k.startswith('param:')})

    def at(v):
        if isinstance(v, list):
            return [at(x) for x in v]
        return float(eval(v, {'__builtins__': {}}, dict(names))) if isinstance(v, str) else float(v)

    faces, threads, box, sketch = [], [], [[math.inf] * 3, [-math.inf] * 3], {}

    def grow(point):
        for i in range(3):
            box[0][i], box[1][i] = min(box[0][i], point[i]), max(box[1][i], point[i])

    def flat(normal, centroid):
        faces.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': centroid})

    def round_face(radius, origin, axis):
        faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': origin, 'axis': axis}})

    for command in commands:
        name, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if name == 'sketch.create':
            sketch = {'x': at(p['offset']), 'lines': []}
        elif name == 'sketch.line':
            points = [at(q) for q in p['points']]
            sketch['lines'] += list(zip(points, points[1:] + (points[:1] if p.get('closed') else [])))
        elif name == 'solid.extrude':
            x, length = sketch['x'], at(p['distance'])
            for (a, b), (c, d) in sketch['lines']:
                size = math.hypot(c - a, d - b)
                flat([0, (d - b) / size, (a - c) / size], [x + length / 2, (a + c) / 2, (b + d) / 2])
                if p.get('operation') != 'cut':
                    for px in (x, x + length):
                        grow([px, a, b])
        elif name == 'solid.cylinder':
            axis = [int(p['axis'] == a) for a in 'XYZ']
            base = at(p['base'])
            round_face(at(p['diameter']) / 2, list(base), axis)
            for end in (0, at(p['height'])):
                flat(list(axis), [base[i] + end * axis[i] for i in range(3)])
        elif name == 'solid.box':
            low = at(p['corner'])
            high = [low[i] + at(p[k]) for i, k in enumerate(('length', 'width', 'height'))]
            mid = [(a + b) / 2 for a, b in zip(low, high)]
            for i in range(3):
                for side in (low, high):
                    flat([int(j == i) for j in range(3)], [side[i] if j == i else mid[j] for j in range(3)])
            grow(low)
            grow(high)
        elif name == 'solid.thread':
            half = names['width'] / 2
            side = -1 if p['from'][0] < 0 else 1
            threads.append({'designation': p['designation'], 'axis_point': [side * half, *p['from'][1:]], 'axis': [-side, 0, 0],
                            'start': 0.0, 'end': at(p['length'])})
    return {'bodies': [{'closed': True, 'bbox': {'min': box[0], 'max': box[1]}, 'volume_mm3': 1.0}]}, faces, threads


def failed(code, change=None, measured=None):
    reply = built(measured or code)
    if change:
        change(*reply)
    return [r[1] for r in checker.evaluate(GEN.parse(code), *reply).rows if label(r[0]) == 'FAIL']


def points(faces, threads):
    for f in faces:
        yield f['cylinder']['origin'] if 'cylinder' in f else f['centroid']
    for t in threads:
        yield t['axis_point']


def mirror_x(measurement, faces, threads):
    box = measurement['bodies'][0]['bbox']
    box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
    for p in points(faces, threads):
        p[0] = -p[0]
    for t in threads:
        t['axis'][0] = -t['axis'][0]


def swap_legs(measurement, faces, threads):
    box = measurement['bodies'][0]['bbox']
    vectors = [box['min'], box['max'], *points(faces, threads)]
    vectors += [f['cylinder']['axis'] if 'cylinder' in f else f['plane_normal'] for f in faces]
    for v in vectors:
        v[1], v[2] = v[2], v[1]


class Printed(unittest.TestCase):
    def test_thin_brackets(self):
        """p.2747: leg, thickness, width, hole, foot holes, upright holes, holes from the right side face."""
        want = {'HBLSS6': (30, 5, 20, 7, 20, 15, [10]), 'HBLSSB6': (30, 5, 20, 7, 20, 15, [10]), 'HBLSD6': (30, 5, 50, 7, 20, 15, [10, 40]),
                'HBLSDB6': (30, 5, 50, 7, 20, 15, [10, 40]), 'HBLSD6-50': (30, 5, 40, 7, 20, 15, [10, 30]),
                'HBLSD6-P': (30, 5, 50, 7, 15, 15, [10, 30]), 'HBLST6': (30, 5, 80, 7, 20, 15, [10, 40, 70]), 'HBLSP6': (25, 3, 20, 7, 17, 17, [10])}
        self.assertEqual({k: (*(s[n] for n in ('leg', 'leg_t', 'width', 'hole_d', 'foot_at', 'up_at')),
                              [s['width'] / 2 + s[x] for x in ('hole_x1', 'hole_x2', 'hole_x3') if s[x] is not None]) for k, s in cat.THIN.items()}, want)
        self.assertEqual([k for k, s in cat.THIN.items() if s['tab_h']], ['HBLSP6'])
        self.assertEqual(cat.THIN['HBLSP6']['tab_h'], 0.9)

    def test_extruded_brackets(self):
        """pp.2742, 2743 and 2746: foot, upright, thickness, width, foot holes, upright holes, holes from the right side face."""
        three, four = [10, 40, 70], [15, 35, 65, 85]
        want = {'HBLTH6': (51, 51, 9, 22, [41], [41], [10]), 'HBLTF6': (55, 85, 9, 20, [45], [45, 75], [10]),
                'HBLTSW6': (85, 85, 9, 20, [45, 75], [45, 75], [10]), 'HBLTT6': (51, 51, 9, 80, [41], [41], three),
                'NBLTT6': (51, 51, 9, 80, [41], [41], three), 'HBLUT6': (80, 80, 14, 80, [70], [70], three),
                'HBLUF6': (80, 80, 14, 100, [70], [70], four), 'HBLTTW6': (85, 85, 9, 80, [45, 75], [45, 75], three),
                'HBLTFW6': (85, 85, 9, 100, [45, 75], [45, 75], four)}
        for key, s in cat.FLANGE.items():
            base, tapped = key.removesuffix('-C'), key.endswith('-C')
            have = lambda *names: [s[n] for n in names if s[n] is not None]
            xs = [s['width'] / 2 + x for x in have('hole_x1', 'hole_x2', 'hole_x3', 'hole_x4')]
            self.assertEqual((s['foot_leg'], s['up_leg'], s['leg_t'], s['width'], have('foot_1', 'foot_2'), have('up_1', 'up_2'), xs), want[base], key)
            self.assertEqual((s['hole_d'], s['boss_at'], s['core_d'], s['tap_len']), (7, 12, 4.2, 15 if tapped else None), key)
        self.assertEqual({k.removesuffix('-C') for k in cat.FLANGE}, set(want))
        self.assertEqual([k for k in cat.FLANGE if k.endswith('-C')], ['HBLTT6-C', 'HBLUF6-C', 'HBLTTW6-C', 'HBLTFW6-C'])

    def test_triangle_brackets(self):
        for key, s in cat.TRIANGLE.items():
            self.assertEqual([s[n] for n in ('leg', 'leg_t', 'width', 'at_1', 'at_2')], [60, 5, 26, 15, 45], key)
        names = ('cb_floor', 'tab_w', 'tab_h', 'tab_in', 'tab_end')
        self.assertEqual([cat.TRIANGLE['HBLDSWT6'][n] for n in names], [3.5, 8, 1, 4.5 - 1, 3])
        self.assertEqual([cat.TRIANGLE['HBLDSW6'][n] for n in names], [None] * 5)
        self.assertEqual([cat.TRIANGLE['HBLDSWT6'][n] for n in ('r_out', 'r_in')], [6, 1])

    def test_part_tables(self):
        """Mass, screw, count, load as the four part tables print them (their text layer joins a row into one string, so they are typed here)."""
        self.assertEqual({k: (r['mass_g'], r['screw'], r['screw_qty'], r['nut_qty'], r['load_n']) for k, r in cat.TYPES.items()}, {
            'HBLSS6': (14, 'CBM6-12', 2, 2, 980), 'HBLSSB6': (14, 'CBM6-12', 2, 2, 980), 'HBLSD6': (35, 'CBM6-12', 4, 4, 1568),
            'HBLSDB6': (35, 'CBM6-12', 4, 4, 1568), 'HBLSD6-50': (28, 'CBM6-12', 4, 4, 1568), 'HBLST6': (56, 'CBM6-12', 6, 6, 2352),
            'HBLSP6': (33, 'CBM6-12', 2, 2, 980), 'HBLTH6': (44, 'CBM6-15', 2, 2, 1176), 'HBLTF6': (62, 'CBM6-15', 3, 3, 1470),
            'HBLTSW6': (76, 'CBM6-15', 4, 4, 1764), 'HBLDSW6': (100, 'CBM6-12', 4, 4, 1764), 'HBLDSWT6': (110, 'CBM6-12', 4, 4, 1764),
            'NBLTT6': (180, 'CBM6-15', 6, 6, 2744), 'HBLTT6': (180, 'CBM6-15', 6, 6, 2744), 'HBLUT6': (409, 'CBM6-20', 6, 6, 2744),
            'HBLUF6': (512, 'CBM6-20', 8, 8, 2940), 'HBLTTW6': (308, 'CBM6-15', 12, 12, 4116), 'HBLTFW6': (384, 'CBM6-15', 16, 16, 4410)})
        self.assertTrue(all(r['nut'] == 'HNTT6-6' for r in cat.TYPES.values()))

    def test_alteration_tables(self):
        black, large = ['SET', 'SEU', 'SEP'], [*SETS, 'SEC']
        self.assertEqual({k: cat.split(r['alts']) for k, r in cat.TYPES.items()}, {
            'HBLSS6': SETS, 'HBLSSB6': black, 'HBLSD6': ['P', *SETS], 'HBLSDB6': black, 'HBLSD6-50': SETS, 'HBLST6': SETS, 'HBLSP6': SETS,
            'HBLTH6': ['C'], 'HBLTF6': ['C', *large], 'HBLTSW6': [], 'HBLDSW6': [], 'HBLDSWT6': [], 'NBLTT6': [], 'HBLTT6': ['C', *large],
            'HBLUT6': large, 'HBLUF6': ['C', *large], 'HBLTTW6': ['C', *large], 'HBLTFW6': ['C', *large]})


class Check(unittest.TestCase):
    def test_every_shape_passes(self):
        for code in SHAPES + ['HBLTH6-C', 'HBLTF6-C']:
            self.assertEqual(failed(code), [], code)

    def test_swapped_foot_and_upright_letters_fail(self):
        for code in ('HBLSS6', 'HBLSSB6', 'HBLSD6', 'HBLSDB6', 'HBLSD6-50', 'HBLST6'):
            names = failed(code, swap_legs)
            self.assertTrue(any(n.startswith('foot hole') and n.endswith('along the leg') for n in names), code)
            self.assertTrue(any(n.startswith('upright hole') and n.endswith('along the leg') for n in names), code)
        names = failed('HBLTF6', swap_legs)
        for name in ('foot tip face, +Y', 'upright tip face, +Z', 'foot hole count', 'upright hole count'):
            self.assertIn(name, names)

    def test_the_mirror_image_of_an_offset_bracket_fails(self):
        for code in ('HBLTH6', 'HBLSD6-P'):
            names = failed(code, mirror_x)
            self.assertTrue(any(n.startswith('foot hole 10 from the right side face') for n in names), code)
            self.assertTrue(any(n.startswith('upright hole 10 from the right side face') for n in names), code)

    def test_symmetric_brackets_are_their_own_mirror(self):
        for code in SHAPES:
            if code not in ('HBLTH6', 'HBLSD6-P'):
                self.assertEqual(failed(code, mirror_x), [], code)

    def test_near_shapes_are_told_apart(self):
        for code, other in (('HBLSD6', 'HBLSD6-50'), ('HBLSD6-50', 'HBLSD6'), ('HBLSD6-P', 'HBLSD6'), ('HBLSD6', 'HBLSD6-P'),
                            ('HBLTT6', 'HBLUT6'), ('HBLTTW6', 'HBLTFW6'), ('HBLUF6', 'HBLUT6'), ('HBLTSW6', 'HBLTF6')):
            self.assertTrue(failed(code, measured=other), (code, other))

    def test_with_and_without_tabs_are_told_apart(self):
        names = failed('HBLDSWT6', measured='HBLDSW6')
        for name in ('foot tab underside, -Z', 'upright tab back, -Y', 'foot corner tab ends 3.5 past the other mounting face',
                     'upright end tab starts 3 from the upright tip', 'foot counterbore floor 3.5 from the mounting face'):
            self.assertIn(name, names)
        names = failed('HBLDSW6', measured='HBLDSWT6')
        for name in ('foot underside, -Z', 'upright back, -Y', 'foot holes plain, as drawn: floors inside the leg'):
            self.assertIn(name, names)

    def test_tabs_on_the_inner_side_fail(self):
        def inner(measurement, faces, threads):
            measurement['bodies'][0]['bbox']['min'][1:] = [0, 0]
            for f in faces:
                if 'centroid' in f:
                    f['centroid'][1:] = [abs(v) for v in f['centroid'][1:]]
        for code in ('HBLSP6', 'HBLDSWT6'):
            names = failed(code, inner)
            self.assertIn('foot tab underside, -Z', names)
            self.assertIn('upright tab back, -Y', names)
            self.assertTrue(any('tab' in n and n.startswith('foot') and 'underside' not in n for n in names), code)

    def test_a_second_pocket_over_the_counterbore_fails(self):
        def pocket(measurement, faces, threads):
            faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': 5.45, 'origin': [0, 5, 19.9], 'axis': [0, 1, 0]}})
        for code in cat.TRIANGLE:
            self.assertEqual(failed(code, pocket), ['upright: no other bore'], code)

    def test_cover_taps(self):
        def taken(measurement, faces, threads):
            threads.clear()
        def shallow(measurement, faces, threads):
            threads[0]['end'] = 12.0
        def one_side(measurement, faces, threads):
            threads[1].update(axis_point=list(threads[0]['axis_point']), axis=list(threads[0]['axis']))
        for code in ('HBLTT6-C', 'HBLUF6-C', 'HBLTTW6-C', 'HBLTFW6-C'):
            self.assertIn('threads in the part', failed(code, taken), code)
            self.assertEqual(failed(code, shallow), ['M5 thread depth from the right side face, -X'], code)
            self.assertIn('M5 thread in the boss hole starts at the left side face, +X', failed(code, one_side), code)
            self.assertEqual(failed(code.removesuffix('-C'), measured=code), ['threads in the part'], code)
        for code in ('HBLTH6-C', 'HBLTF6-C'):
            rows = checker.evaluate(GEN.parse(code), *built(code)).rows
            self.assertTrue(any(label(r[0]) == 'GAP' and r[1].startswith('M5 cover taps') for r in rows), code)

    def test_a_curved_face_is_never_taken_for_a_flat(self):
        def curved(measurement, faces, threads):
            for f in faces:
                if f['surface_type'] == 'plane' and f['centroid'][2] == 5:
                    f['surface_type'] = 'bspline'
        self.assertIn('foot thickness: inner face at z = 5', failed('HBLSS6', curved))

    def test_a_scaled_size_is_never_compared(self):
        def resized(measurement, faces, threads):
            for f in faces:
                if 'cylinder' in f and f['cylinder']['radius'] not in (3.5, 2.1):
                    f['cylinder']['radius'] += 0.3
        for code in [*cat.FLANGE, *cat.TRIANGLE]:
            self.assertEqual(failed(code, resized), [], code)
            rows = checker.evaluate(GEN.parse(code), *built(code)).rows
            self.assertTrue([r for r in rows if label(r[0]) == 'GAP' and r[2] == 'not printed'], code)


class Recipe(unittest.TestCase):
    def test_threads_are_picked_on_the_boss_hole(self):
        count = sum(thread_picks.check_picks(self, recipe(d), d) for d in cat.DESIGNS)
        self.assertEqual(count, 2)
        for thread, names, live in thread_picks.picks(recipe('hblss6-flange-bracket')):
            point = thread_picks.pick_of(thread)
            self.assertEqual([c['name'] for c in thread_picks.walls(point, live)], ['BossHole'])
            self.assertEqual(thread['from'][1:], [names['boss_at']] * 2)
            self.assertEqual(math.copysign(1, thread['from'][0]), math.copysign(1, point[0]))
            self.assertGreater(abs(thread['from'][0]), max(s['width'] for s in cat.FLANGE.values()))
            # the sizes in force while the thread is made are those of the tapped bracket HBLTT6-C, and its bore is in every tapped size
            self.assertTrue(all(names[k] == v for k, v in cat.FLANGE['HBLTT6-C'].items() if k in names and v is not None))
            for s in cat.FLANGE.values():
                if s['tap_len']:
                    self.assertLess(abs(point[0]), s['width'] / 2)

    def test_the_diagonal_leaves_the_printed_legs_whole(self):
        """The diagonal of the triangle brackets meets the leg tips, and the scaled walls stay clear of every screw hole."""
        for key, s in cat.TRIANGLE.items():
            self.assertGreater(s['k_out'] - s['leg'] - s['r_out'] * 0.41421356, 0, key)
            self.assertGreater(s['k_in'] - s['leg_t'] - s['r_in'] * 2.41421356, s['at_2'] + s['hole_d'] / 2, key)
        for key, s in cat.FLANGE.items():
            first = min(v for n, v in s.items() if n in ('foot_1', 'up_1'))
            self.assertLess(s['web_k'] - s['leg_t'], first - s['hole_d'] / 2, key)
            self.assertLess(s['cav_k'], s['web_k'], key)
            self.assertGreater((s['cav_k'] - 2 * s['boss_at']) / math.sqrt(2), s['boss_d'] / 2, key)
            if s['slot_in']:
                self.assertTrue(s['cav_k'] < s['slot_in'] < s['slot_out'] < s['web_k'], key)


class Codes(unittest.TestCase):
    REFUSED = {
        'HBLTH6-SET': 'does not list HBLTH6; it prints HBLH6',
        'HBLTH6-SEC': 'does not list HBLTH6; it prints HBLH6',
        'HBLH6': 'did you mean HBLTH6?',
        'HBLH6-SST': 'did you mean HBLTH6?',
        'HBLST6-P': 'did you mean HBLSD6-P?',
        'HBLSTB6': 'did you mean HBLST6?',
        'HBLSSB6-SST': 'SST is not one printed alteration code of HBLSSB6',
        'HBLSDB6-SSP': 'SSP is not one printed alteration code of HBLSDB6',
        'HBLSDB6-P': 'P is not one printed alteration code of HBLSDB6',
        'HBLSD6-50-P': 'P is not one printed alteration code of HBLSD6-50',
        'HBLSD6-40': '40 is not one printed alteration code of HBLSD6',
        'HBLSS6-SEC': 'SEC is not one printed alteration code of HBLSS6',
        'HBLSS6-C': 'C is not one printed alteration code of HBLSS6',
        'HBLUT6-C': 'C is not one printed alteration code of HBLUT6',
        'HBLTT6-C-SET': 'C-SET is not one printed alteration code of HBLTT6',
        'NBLTT6-SET': 'no alteration is printed for NBLTT6 (2019 US catalog p.2746)',
        'HBLTSW6-C': 'no alteration is printed for HBLTSW6 (2019 US catalog p.2743)',
        'HBLDSW6-SET': 'no alteration is printed for HBLDSW6',
        'HBLDSWT6-SET': 'no alteration is printed for HBLDSWT6',
        'HBLSD650': 'HBLSD650: did you mean HBLSD6-50?',
        'HBLSD6P': 'HBLSD6P: did you mean HBLSD6-P?',
        'HBLSD6-50SET': '50SET is not one printed alteration code of HBLSD6',
        'HBLTT6C': 'HBLTT6C: did you mean HBLTT6-C?',
        'HBLTF6SEC': 'HBLTF6SEC: did you mean HBLTF6-SEC?',
        'HBLTT66': 'is not an ordering code',
    }

    def test_refusals_give_the_same_words(self):
        for code, words in self.REFUSED.items():
            with self.assertRaises(ValueError, msg=code) as python:
                GEN.parse(code)
            self.assertIn(words, str(python.exception), code)
            self.assertEqual(rhai_reader.read(GEN.dir, code), (None, str(python.exception)), code)

    def test_every_offered_code_reads_alike(self):
        codes = [f'{base}-{alt}' if alt else base for base, row in cat.TYPES.items() for alt in ['', *cat.split(row['alts'])]]
        self.assertEqual(len(codes), 18 + 4 * 6 + 7 + 2 * 3 + 1 + 5 * 8 + 7)
        for code in codes + ['hblsd6-50', 'Hbltt6-c']:
            part = GEN.parse(code)
            design, message = rhai_reader.read(GEN.dir, code)
            self.assertEqual(design, part.design, message)
            reply = READERS[design].parse(code)[0]
            self.assertEqual(reply['configuration'], part.shape, code)
            self.assertEqual(reply['properties']['part_number'], code.upper())
            self.assertEqual(reply['properties']['material'], part.material)

    def test_refused_codes_of_the_list_give_the_reason_there(self):
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                code, reason = line[1:].split('  # ', 1)
                self.assertEqual(rhai_reader.read(GEN.dir, code), (None, reason))

    def test_every_shape_has_a_code(self):
        self.assertEqual({GEN.parse(line.code).shape for line in GEN.codes() if line.valid}, set(SHAPES))

    def test_display_name(self):
        import tomllib
        self.assertLessEqual(len(tomllib.loads((GEN.dir / 'generator.toml').read_text())['name']), 128)


if __name__ == '__main__':
    unittest.main()
