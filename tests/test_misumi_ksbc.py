"""MISUMI perpendicular post clamps (2019 US pp.2260-2261): the printed values, the check on the recipe's own shape, the two code readers."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.ksbc.post-clamp'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGNS = ('perpendicular', 't-shaped')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / 'parametric' / d / f'{d}.recipe.json').read_text())['commands'] for d in DESIGNS}

# p.2260, typed from the page: D -> A, A1, B, C, C1, D1, E, F, F1, G, G1, H, K, S, d, M, S1, d1, M1. None: a printed dash.
PERPENDICULAR = {
    8: (34, None, 25, 12, None, None, 8, 13, None, 13, None, 8, None, 16, 4.5, 4, 15, 4.5, 4),
    10: (37, 35, 25, 16, 12, 8, 8, 15, 14, 14, 13, 9, 8, 17, 4.5, 4, 16, 5.5, 5),
    12: (42, 41, 28, 16, 16, 10, 10, 17, 16, 15, 15, 10, 9, 20, 4.5, 4, 18, 5.5, 5),
    15: (51, 45, 32, 22, 18, 10, 12, 21, 18, 18, 15, 12, 9, 23, 5.5, 5, 22, 5.5, 5),
    20: (62, 58, 40, 28, 22, 15, 15, 25, 23, 22, 20, 15, 13, 29, 6.6, 6, 28, 6.6, 6),
    25: (76, 66, 45, 32, 25, 15, 18, 33, 28, 25, 20, 18, 13, 34, 6.6, 6, 30, 6.6, 6),
    30: (89, 79, 60, 40, 30, 20, 23, 37, 32, 29, 24, 21, 16, 44, 9, 8, 40, 9, 8),
    35: (101, 92, 65, 45, 35, 25, 26, 43, 39, 32, 27, 24, 19, 50, 9, 8, 45, 9, 8)}
COLUMNS = ('A', 'A1', 'B', 'C', 'C1', 'D1', 'E', 'F', 'F1', 'G', 'G1', 'H', 'K', 'S', 'd', 'M', 'S1', 'd1', 'M1')
# p.2261: D -> A, B, C, E, F, G, H, K, S1, S2, S3, T, W; M5 and N 5.5 on every size.
TSHAPED = {10: (35, 25, 17, 14, 13, 8, 9, 16, 15, 16.5, None, 8, 1), 12: (40, 32, 19, 15, 16, 9, 10, 19, 16, 20, None, 9, 1),
           15: (50, 32, 22, 16, 28, 6, 11, 26.5, 18, 22, 15, 10, 2), 20: (55, 38, 27, 19, 30, 6, 14, 26, 20, 28, 15, 12, 3),
           25: (65, 44, 35, 22, 37, 6, 17, 30.5, 22, 34, 18, 16, 3), 30: (75, 50, 41, 25, 44, 6, 20, 35, 26, 40, 20, 19, 3)}
T_COLUMNS = ('A', 'B', 'C', 'E', 'F', 'G', 'H', 'K', 'S1', 'S2', 'S3', 'T', 'W')
EQUAL = (8, 10, 12, 15, 20, 25, 30, 35)
UNEQUAL = EQUAL[1:]
OFFERED = {'KSBC': EQUAL, 'MSBC': EQUAL, 'ASBC': EQUAL[:-1], 'SSBC': EQUAL[:-1], 'KSLC': UNEQUAL, 'MSLC': UNEQUAL[1:], 'ASLC': UNEQUAL,
           'SSLC': UNEQUAL, 'KLTTS': (10, 12, 15, 20, 25, 30), 'MLTTS': (10, 12, 15, 20, 25, 30), 'ALTTS': (10, 12, 15, 20, 25),
           'SLTTS': (10, 12, 15, 20)}


def offered():
    codes = [f'{t}{d}' for t, sizes in OFFERED.items() for d in sizes]
    return codes + [f'{t}{d}-ALW' for t in ('ASBC', 'ASLC') for d in OFFERED[t]]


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


# ---- the recipe followed by calculation ----

def built(code):
    """The boxes, cuts and threads the recipe makes for `code`, without what the configuration row suppresses, as
    {'boxes': {body: [low, high]}, 'slits': [(body, low, high)], 'holes': {name: [body, axis, center, radius, start, end]},
    'threads': {name: [designation, length or None]}}."""
    design = 't-shaped' if 'TTS' in code else 'perpendicular'
    reply = READERS[design].parse(code)[0]
    recipe = RECIPES[design]
    values = {c['params']['name']: c['params']['expression'] for c in recipe if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items() if k.startswith('param:')})
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    numbers = {k: float(v) for k, v in values.items() if k not in ('part_type', 'size_code', 'alteration')}

    def at(v):
        return float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)

    shape = {'boxes': {}, 'slits': [], 'holes': {}, 'threads': {}}
    for command in recipe:
        name, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if name == 'solid.box':
            low = [at(v) for v in p['corner']]
            high = [a + at(p[k]) for a, k in zip(low, ('length', 'width', 'height'))]
            if p['operation'] == 'new':
                shape['boxes'][p['body_name']] = [low, high]
            else:
                shape['slits'] += [(body, low, high) for body in p['targets']]
        elif name == 'solid.cylinder':
            axis = 'XYZ'.index(p['axis'])
            base = [at(v) for v in p['base']]
            for body in p['targets']:
                center = [v for i, v in enumerate(base) if i != axis]
                key = p['name'] if len(p['targets']) == 1 else f"{p['name']}@{body}"
                shape['holes'][key] = [body, axis, center, at(p['diameter']) / 2, base[axis], base[axis] + at(p['height'])]
        elif name == 'solid.thread':
            shape['threads'][p['name']] = [p['designation'], at(p['length']) if 'length' in p else None]
    return shape


def stations(shape, hole):
    """Where the hole meets the flat faces of its body: (low, high); None at an end that is not a flat face."""
    body, axis, center, radius, start, end = hole
    low, high = shape['boxes'][body]
    a, b = max(start, low[axis]), min(end, high[axis])
    for name, slit_low, slit_high in shape['slits']:
        others = [i for i in range(3) if i != axis]
        if name == body and axis == 2 and all(slit_low[i] < c < slit_high[i] for i, c in zip(others, center)):
            if a < slit_high[2] and b > slit_high[2]:
                a = slit_high[2]
            if a < slit_low[2] < b:
                b = slit_low[2]
    return round(a, 3), round(b, 3)


def circle(axis, center, radius, station):
    def point(angle):
        p = [center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)]
        p.insert(axis, station)
        return p
    return {'start': point(0), 'mid': point(2), 'end': point(4)}


def break_in(holes, center, radius):
    """The curved edge where a clamp drill along x enters the second bore, as SolidCraft measures it: two opposite points of a closed edge."""
    bore = next(h for k, h in holes.items() if k.startswith('SecondBore'))
    def point(angle):
        y, z = center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)
        return [bore[2][0] - math.sqrt(bore[3] ** 2 - (z - bore[2][1]) ** 2), y, z]
    return {'start': point(.6), 'mid': point(.6 + math.pi), 'end': point(.6)}


def measured(part, shape, taps=None):
    bodies, faces, edges = [], {b: [] for b in shape['boxes']}, {b: [] for b in shape['boxes']}
    volume = checker.volumes(part, taps)
    for name, (low, high) in shape['boxes'].items():
        bodies.append({'name': name, 'closed': True, 'volume_mm3': volume[name], 'bbox': {'min': list(low), 'max': list(high)}})
    for key, hole in shape['holes'].items():
        body, axis, center, radius, start, end = hole
        origin = list(center)
        origin.insert(axis, 0.0)
        faces[body].append({'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': origin,
                                                                     'axis': [float(i == axis) for i in range(3)]}})
        a, b = stations(shape, hole)
        ends = [a, b]
        if key.startswith('ClampDrill'):
            ends = [a]                                     # the far end runs into the second bore
            edges[body].append(break_in(shape['holes'], center, radius))
        if not key.startswith(('Bore', 'SecondBore', 'ThroughBore', 'EndBore')):
            edges[body] += [circle(axis, center, radius, s) for s in ends]
    for body, low, high in shape['slits']:
        top = shape['boxes'][body][1]
        for z, normal in ((low[2], 1), (high[2], -1)):
            faces[body].append({'surface_type': 'plane', 'plane_normal': [0, 0, normal], 'centroid': [(low[0] + top[0]) / 2, 0, z]})
    threads = []
    for name, (designation, length) in shape['threads'].items():
        hole = shape['holes'][name.replace('Thread', 'Drill')]
        axis, center = hole[1], hole[2]
        a, b = stations(shape, hole)
        point = list(center)
        point.insert(axis, a)
        threads.append({'designation': designation, 'axis_point': point, 'axis': [float(i == axis) for i in range(3)],
                        'start': 0.0, 'end': length or b - a})
    return {'bodies': bodies}, faces, edges, threads


def failed(code, change=None, after=None):
    part = GEN.parse(code)
    shape = built(code)
    if change:
        change(shape)
    model = measured(part, shape)
    if after:
        after(*model)
    return {r[1] for r in checker.evaluate(part, *model).rows if not r[0]}


def mirrored(axis):
    def after(measurement, faces, edges, threads):
        def flip(p):
            p[axis] = -p[axis]
        for body in measurement['bodies']:
            box = body['bbox']
            box['min'][axis], box['max'][axis] = -box['max'][axis], -box['min'][axis]
        for found in faces.values():
            for face in found:
                if 'cylinder' in face:
                    flip(face['cylinder']['origin'])
                else:
                    flip(face['centroid'])
                    flip(face['plane_normal'])
        for found in edges.values():
            for edge in found:
                for p in edge.values():
                    flip(p)
        for thread in threads:
            flip(thread['axis_point'])
            flip(thread['axis'])
    return after


def ray_volume(shape, body, grid=240):
    """The volume of a body by rays along z through the middle of a grid: exact along each ray."""
    low, high = shape['boxes'][body]
    holes = [h for h in shape['holes'].values() if h[0] == body]
    slits = [s for s in shape['slits'] if s[0] == body]
    dx, dy = (high[0] - low[0]) / grid, (high[1] - low[1]) / grid
    total = 0.0
    for i in range(grid):
        x = low[0] + (i + .5) * dx
        for j in range(grid):
            y = low[1] + (j + .5) * dy
            gone = [(s[1][2], s[2][2]) for s in slits if s[1][0] < x < s[2][0] and s[1][1] < y < s[2][1]]
            for _, axis, (u, v), r, start, end in holes:
                if axis == 2:
                    if (x - u)**2 + (y - v)**2 < r * r:
                        gone.append((start, end))
                    continue
                along, across, c_across, c_z = (x, y, u, v) if axis == 0 else (y, x, u, v)
                if start < along < end and abs(across - c_across) < r:
                    half = math.sqrt(r * r - (across - c_across)**2)
                    gone.append((c_z - half, c_z + half))
            length, z = 0.0, low[2]
            for a, b in sorted(gone):
                if a > z:
                    length += min(a, high[2]) - z
                z = max(z, b)
                if z >= high[2]:
                    break
            total += (length + max(0.0, high[2] - z)) * dx * dy
    return total


class Printed(unittest.TestCase):
    def test_perpendicular_cells(self):
        for d, printed in PERPENDICULAR.items():
            row = cat.PERPENDICULAR[str(d)]
            got = tuple(None if not row[c] else float(row[c].lstrip('M')) for c in COLUMNS)
            self.assertEqual(got, tuple(None if v is None else float(v) for v in printed), d)

    def test_t_cells(self):
        for d, printed in TSHAPED.items():
            row = cat.TSHAPED[str(d)]
            got = tuple(None if not row[c] else float(row[c]) for c in T_COLUMNS)
            self.assertEqual(got, tuple(None if v is None else float(v) for v in printed), d)
            self.assertEqual((row['M'], row['N']), ('M5', '5.5'))

    def test_included_screws(self):
        lengths = {8: (15, 10), 10: (15, 15), 12: (18, 15), 15: (20, 20), 20: (25, 25), 25: (30, 25), 30: (35, 35), 35: (40, 40)}
        for d, (first, second) in lengths.items():
            m, m1 = PERPENDICULAR[d][15], PERPENDICULAR[d][18]
            self.assertEqual(cat.PERPENDICULAR[str(d)]['screws'], f'M{m}-{first}, 2 pcs. / M{m1}-{second}, 2 pcs.')
        for d, (length, count) in {10: (16, 4), 12: (18, 4), 15: (20, 6), 20: (25, 6), 25: (30, 6), 30: (35, 6)}.items():
            row = cat.TSHAPED[str(d)]
            self.assertEqual((int(row['screw_length']), int(row['screw_count'])), (length, count), d)
        self.assertEqual(GEN.parse('KSLC10').screws, 'CB M4-15, 2 pcs.; M5, 2 pcs. on the D1 side, shorter than listed, length not printed')
        self.assertEqual(GEN.parse('ASBC15-ALW').screws, 'SCB (stainless) M5-20, 2 pcs. / M5-20, 2 pcs.')
        self.assertEqual(GEN.parse('MLTTS12').screws, 'SCB5-18, 4 pcs.')
        for code in ('KSBC8', 'MSBC20', 'KSLC10', 'ASBC15-ALW', 'MLTTS12', 'KLTTS30'):
            design = rhai_reader.read(GEN.dir, code)[0]
            self.assertEqual(READERS[design].parse(code)[0]['properties']['included_screws'], GEN.parse(code).screws, code)

    def test_offered_types(self):
        self.assertEqual({k: tuple(int(v) for v in cat.offered_as(k)) for k in cat.TYPES}, OFFERED)

    def test_the_printed_lengths_add_up(self):
        for d, r in PERPENDICULAR.items():
            v = dict(zip(COLUMNS, r))
            self.assertEqual(v['A'], v['E'] + v['F'] + v['G'], d)
            if d > 8:
                self.assertEqual(v['A1'], v['E'] + v['F1'] + v['G1'], d)
        for d, r in TSHAPED.items():
            v = dict(zip(T_COLUMNS, r))
            self.assertEqual(v['A'], v['E'] + v['F'] + v['G'], d)
            self.assertEqual(v['C'], 2 * v['T'] + v['W'], d)
            self.assertEqual(v['K'], v['A'] - v['E'] - d / 2, d)

    def test_the_thread_and_every_hole_keep_their_walls(self):
        for code in offered():
            p = GEN.parse(code)
            if p.family == 't':
                self.assertGreater(p.h - p.hole / 2, p.d / 2, code)
                self.assertGreater(p.s2 / 2 - p.hole / 2, p.d / 2, code)
                self.assertLess(p.s2 / 2 + p.hole / 2, p.b / 2, code)
                continue
            self.assertLessEqual(2 * float(p.thread[1:]), p.f - 1 - p.d2 / 2, code)
            self.assertGreater(p.h - p.hole1 / 2, p.d2 / 2, code)
            self.assertGreater(p.s / 2 - p.hole / 2, p.d / 2, code)
            self.assertLess(p.f + p.h + p.hole1 / 2, p.a - p.e, code)


class Codes(unittest.TestCase):
    def test_every_offered_code_in_both_readers(self):
        self.assertEqual(len(offered()), 92)
        for code in offered():
            self.assertEqual(python(code), (code, None), code)
            self.assertEqual(solidcraft(code), (code, None), code)

    def test_codes_txt(self):
        lines = [l.split('#')[0].strip() for l in (GEN.dir / 'codes.txt').read_text().splitlines()]
        good = {l for l in lines if l and not l.startswith('!')}
        self.assertEqual(good, set(offered()))
        for code in (l[1:] for l in lines if l.startswith('!')):
            self.assertIsNone(python(code)[0], code)
            self.assertIsNone(solidcraft(code)[0], code)

    def test_refusals_say_why_in_both_readers(self):
        wanted = {
            'KSLC8': 'KSLC8: D 8 is not offered as KSLC (2019 US catalog p.2260); offered: 10, 12, 15, 20, 25, 30, 35',
            'MSLC10': 'MSLC10: D 10 is not offered as MSLC', 'ASBC35': 'ASBC35: D 35 is not offered as ASBC',
            'SSBC35': 'SSBC35: D 35 is not offered as SSBC', 'ALTTS30': 'ALTTS30: D 30 is not offered as ALTTS (2019 US catalog p.2261)',
            'SLTTS25': 'SLTTS25: D 25 is not offered as SLTTS', 'KSBC14': 'KSBC14: D 14 is not listed', 'KLTTS8': 'KLTTS8: D 8 is not listed',
            'KSBC15-ALW': 'ALW (clear anodize) applies to ASBC and ASLC only', 'ALTTS15-ALW': 'applies to ASBC and ASLC only',
            'SSLC20-ALW': 'order SSLC20', 'ASBC35-ALW': 'ASBC35-ALW: D 35 is not offered as ASBC',
            'KSBC015': 'KSBC015: did you mean KSBC15?', 'KSBC15.0': 'did you mean KSBC15?',
            'KSLC15-10': 'D1 of D 15 is 10 (2019 US catalog p.2260); did you mean KSLC15?',
            'KSLC15-12': 'D1 of D 15 is 10', 'KSBC15A': 'is not a MISUMI perpendicular post clamp ordering code'}
        for code, text in wanted.items():
            for reader in (python, solidcraft):
                got, message = reader(code)
                self.assertIsNone(got, code)
                self.assertIn(text, message, f'{code} {reader.__name__}')

    def test_the_readers_agree_on_other_spellings(self):
        spellings = []
        for typ in ('KSBC', 'ASBC', 'KSLC', 'KLTTS'):
            for tail in ('15', '-15', ' 15', '015', '15ALW', '15-ALW', '15 ALW', '15_alw', '015-ALW', '15.0', '15-10', '15x10', '15-', '',
                         '-ALW', 'ALW', '1500', '0', '15--ALW'):
                spellings += [typ + tail, (typ + tail).lower()]
        for code in spellings:
            one, two = python(code), solidcraft(code)
            self.assertEqual(one[0], two[0], code)
            if one[0] is None and 'is not a' not in one[1]:
                self.assertEqual(one[1], two[1], code)


class Recipe(unittest.TestCase):
    def test_static(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)

    def test_every_offered_code_passes_the_check(self):
        for code in offered():
            self.assertEqual(failed(code), set(), code)

    def test_thread_pick_points_lie_on_their_drill_as_built(self):
        for design, recipe in RECIPES.items():
            values = {c['params']['name']: c['params']['expression'] for c in recipe if c['command'] == 'parameters.add'}
            numbers = {}
            for k, v in values.items():
                if k not in ('part_type', 'size_code', 'alteration'):
                    numbers[k] = float(v)
            drills = {c['params']['name']: c['params'] for c in recipe if c['command'] == 'solid.cylinder'}
            for c in recipe:
                if c['command'] != 'solid.thread':
                    continue
                p = c['params']
                drill = drills[p['name'].replace('Thread', 'Drill')]
                axis = 'XYZ'.index(drill['axis'])
                base = [float(eval(v, {'__builtins__': {}}, numbers)) for v in drill['base']]
                point = p['faces'][0]['point']
                radius = float(eval(drill['diameter'], {'__builtins__': {}}, numbers)) / 2
                self.assertAlmostEqual(math.dist(*[[v for i, v in enumerate(q) if i != axis] for q in (point, base)]), radius, 3, p['name'])
                self.assertGreater(point[axis], base[axis], p['name'])
                self.assertLess(point[axis], base[axis] + float(eval(drill['height'], {'__builtins__': {}}, numbers)), p['name'])
                self.assertEqual(p['from'][axis], -1000, p['name'])

    def test_the_volume_formula_against_rays(self):
        for code in ('KSBC8', 'KSBC35', 'KSLC10', 'KLTTS10', 'KLTTS30'):
            part, shape = GEN.parse(code), built(code)
            for body, want in checker.volumes(part).items():
                self.assertAlmostEqual(ray_volume(shape, body) / want, 1, delta=1e-3, msg=f'{code} {body}')

    def test_swapped_letters_fail(self):
        def swap(a, b):
            def change(shape):
                holes = shape['holes']
                for key in holes:
                    if key.startswith(a[0]):
                        other = key.replace(a[0], b[0])
                        holes[key][2], holes[other][2] = holes[other][2], holes[key][2]
            return change

        def move_second_bore(shape):                        # E and G swapped
            low, high = shape['boxes']['Main']
            shape['boxes']['Cap'][0][0] = -23.0 + 0
            high[0] -= 6

        self.assertIn('E left face to the first bore axis', failed('KSBC20', move_second_bore))

        def h_for_k(shape):
            for key, hole in shape['holes'].items():
                if key.startswith('Slit'):
                    hole[2][0] += 2                         # KSLC20 drawn with H 15 where it prints K 13
        self.assertIn('slit screw, +B side: K and S1 place, d1 in the front half', failed('KSLC20', h_for_k))

        def s_for_s1(shape):
            for key, hole in shape['holes'].items():
                if key.startswith('Clamp'):
                    hole[2][0] = math.copysign(14, hole[2][0])     # KSBC20 with S1 28 for S 29
        self.assertIn('clamp screw, +B side: S place, d through the cap', failed('KSBC20', s_for_s1))

        def s1_for_s2(shape):
            for key, hole in shape['holes'].items():
                if 'S2' in key:
                    hole[2][1] = math.copysign(10, hole[2][1])
        self.assertIn('F pair (S2), +B side: N through the front half', failed('KLTTS20', s1_for_s2))

        def clear_and_thread_sides(shape):
            for hole in shape['holes'].values():
                hole[0] = {'Front': 'Back', 'Back': 'Front'}[hole[0]] if hole[1] == 2 else hole[0]
        self.assertTrue(failed('KLTTS20', clear_and_thread_sides))

    def test_the_mirror_image_fails(self):
        for code in ('KSBC20', 'KSLC20', 'KLTTS20'):
            for axis in (0, 2):
                self.assertTrue(failed(code, after=mirrored(axis)), f'{code} mirrored in axis {axis}')

    def test_the_tap_drill_diameter_is_never_checked(self):
        # The page prints no tap drill: a model drilled otherwise still passes, and the report says it is not checked.
        for code in ('KSBC20', 'KSLC10', 'KLTTS20'):
            part, shape = GEN.parse(code), built(code)
            taps = []
            for key, hole in shape['holes'].items():
                if 'Drill' in key:
                    hole[3] -= .05
            for name in ('ClampDrill', 'SlitDrill') if part.family != 't' else ('DrillS1', 'DrillS1'):
                taps.append(next(h[3] for k, h in shape['holes'].items() if k.startswith(name)))
            rows = checker.evaluate(part, *measured(part, shape, tuple(taps))).rows
            self.assertEqual({r[1] for r in rows if not r[0]}, set(), code)
            self.assertIn('tap drill diameter', [r[1] for r in rows], code)

    def test_k_is_measured_from_the_through_bore(self):
        def move(measurement, faces, edges, threads):
            for face in faces['Back']:
                if 'cylinder' in face and face['cylinder']['axis'][1] == 1:
                    face['cylinder']['origin'][0] += 1
        self.assertIn('K right face to the side of the through bore', failed('KLTTS20', after=move))

    def test_swapped_bores_fail(self):
        for code in ('KSLC10', 'KSLC35'):
            def swap(shape):
                holes = shape['holes']
                first = [k for k in holes if k.startswith('Bore')]
                second = next(k for k in holes if k.startswith('SecondBore'))
                d, d1 = holes[first[0]][3], holes[second][3]
                for key in first:
                    holes[key][3] = d1
                holes[second][3] = d
            wrong = failed(code, swap)
            self.assertIn('D1 second bore', wrong)
            self.assertIn('Main: D bore along C', wrong)

    def test_a_thread_beside_a_clearance_hole_has_a_length(self):
        for design, recipe in RECIPES.items():
            for c in recipe:
                if c['command'] == 'solid.thread':
                    self.assertEqual(c['params']['extent'], 'length', c['params']['name'])

    def test_design_ids_are_the_family_s_own(self):
        for design in DESIGNS:
            text = (GEN.dir / 'parametric' / design / 'generator.toml').read_text()
            self.assertIn(f'id = "ksbc-{design}"', text)

    def test_a_missing_thread_or_body_fails(self):
        self.assertIn('threads in the part', failed('KSBC15', after=lambda m, f, e, t: t.pop()))
        self.assertIn('closed bodies', failed('KLTTS15', after=lambda m, f, e, t: m['bodies'].pop()))


if __name__ == '__main__':
    unittest.main()
