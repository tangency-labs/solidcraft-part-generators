"""MISUMI T-shaped cast shaft supports: the printed values, the check, the recipe and the two code readers."""
import csv
import json
import math
from pathlib import Path
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

ID = 'misumi.shtbt.shaft-support'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
SET, SLIT, SPLIT = 'shtbt-set-screw', 'shtbt-wide-slit', 'shtbt-wide-split'

# pp.304 and 305, typed from the page a second time, row by row in the order of the columns of data/.
PAGE_SET = {  # No: D H L H1 T L1 d L2 A S B1 B2 B3 M mass mass_al
    '815': (8, 15, 42, 24, 10, 32, 5.5, 18, 21, 6, 14, 8, 2, 4, 29, 10), '1020': (10, 20, 42, 30, 10, 32, 5.5, 18, 21, 6, 14, 8, 2, 4, 46, 16),
    '1220': (12, 20, 42, 32, 10, 32, 5.5, 20, 21, 6, 14, 8, 2, 4, 49, 17), '1320': (13, 20, 42, 32, 10, 32, 5.5, 20, 21, 6, 14, 8, 2, 4, 46, 16),
    '1625': (16, 25, 48, 40, 10, 38, 5.5, 25, 24, 8, 14, 8, 2, 4, 72, 25), '2025': (20, 25, 60, 43, 16, 45, 6.6, 30, 30, 10, 14, 8, 2, 6, 153, 53),
    '2030': (20, 30, 60, 48, 16, 45, 6.6, 30, 30, 10, 14, 8, 2, 6, 178, 62), '2530': (25, 30, 70, 50, 16, 56, 6.6, 35, 35, 12, 14, 8, 2, 6, 201, 70),
    '3030': (30, 30, 84, 53, 20, 64, 9, 44, 42, 12, 14, 8, 2, 6, 314, 109)}
# Wide types: D H L H1 T T1 L1 d L2 S, then E of the slit and of the split type, then C M d1 d2 l.
PAGE_WIDE = ((10, 20, 62, 30, 20, None, 50, 6.6, 38, 6, 12, 24, 2, 6, 11, 6.6, 6.5), (12, 20, 62, 30, 20, None, 50, 6.6, 38, 6, 12, 24, 2, 6, 11, 6.6, 6.5),
             (16, 25, 62, 38, 25, None, 50, 6.6, 38, 6, 12.5, 25, 2, 6, 11, 6.6, 6.5), (20, 30, 85, 48, 30, 15, 70, 6.6, 58, 8, 20.5, 41, 2, 8, 14, 9, 9),
             (25, 30, 85, 48, 30, 15, 70, 6.6, 58, 8, 20.5, 41, 2, 8, 14, 9, 9), (30, 30, 110, 53, 40, 20, 90, 6.6, 70, 10, 24, 48, 3, 8, 14, 9, 9))
MASS = {SLIT: ((181, 62), (176, 61), (264, 91), (614, 211), (574, 197), (1038, 357)), SPLIT: ((177, 61), (172, 59), (260, 89), (605, 208), (566, 195), (1019, 351))}
SAMPLES = {SET: ('SHTBT815', 'SHTBM1320', 'SHTBS2030', 'SHTBA3030'), SLIT: ('SHTCTN10', 'SHTCMN16', 'SHTCTN25', 'SHTCMN30'),
           SPLIT: ('SHTDTN12', 'SHTDMN16', 'SHTDTN20', 'SHTDMN30')}


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def named(design, command):
    return [c['params'] for c in recipe(design) if c['command'] == command]


def evaluated(value, values):
    return float(value) if not isinstance(value, str) else eval(value, {'__builtins__': {}}, values)


def defaults(design):
    return {p['name']: float(p['expression']) for p in named(design, 'parameters.add') if p['unit'] != 'text'}


def parameters(code):
    """-> (design, parameter values, suppressed features) of the inserted part, as the reader and the row give them."""
    design = GEN.parse(code).design
    reply = READERS[design].parse(code)[0]
    row = next(p['values'] for p in named(design, 'config.row') if p['name'] == reply['configuration'])
    values = defaults(design) | {k[6:]: float(v) for k, v in row.items() if k.startswith('param:')}
    return design, values, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}


def circle(a, b, c):
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    square = lambda p: p[0] ** 2 + p[1] ** 2
    x = (square(a) * (b[1] - c[1]) + square(b) * (c[1] - a[1]) + square(c) * (a[1] - b[1])) / d
    y = (square(a) * (c[0] - b[0]) + square(b) * (a[0] - c[0]) + square(c) * (b[0] - a[0])) / d
    return x, y, math.hypot(a[0] - x, a[1] - y)


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def built(code, values=None, off=None):
    """CALCULATED replies of inspect.measure, model.faces and model.threads from the recipe's commands. SolidCraft did not make them.
    The volumes are the checker's own sum (tested against an integration of its own below), fed with these bores."""
    design, have, suppressed = parameters(code)
    values, off = values or have, suppressed if off is None else off
    at = lambda v: evaluated(v, values)
    bodies, sketch, holes, threads, slit = {}, None, {}, [], None
    for command in recipe(design):
        kind, p = command['command'], command['params']
        if p.get('name') in off and kind != 'sketch.create':
            continue
        if kind == 'solid.box':
            corner, size = [at(v) for v in p['corner']], [at(p[k]) for k in ('length', 'width', 'height')]
            box = corner, [c + s for c, s in zip(corner, size)]
            if p['operation'] == 'new':
                bodies[p['body_name']] = dict(boxes=[box], cylinders=[], flats=[])
            elif p['operation'] == 'join':
                bodies[p['targets'][0]]['boxes'].append(box)
            else:
                slit = box
        elif kind == 'sketch.create':
            sketch = p['plane']
        elif kind == 'sketch.arc.three_point':
            points = [[at(v) for v in p[k]] for k in ('start', 'through', 'end')]
            arc = circle(*points)
        elif kind == 'solid.extrude':
            origin = [at(v) for v in sketch['origin']]
            x, y = sketch['x_dir'], sketch['y_dir']
            center = [origin[i] + arc[0] * x[i] + arc[1] * y[i] for i in range(3)]
            bodies[p['targets'][0]]['cylinders'].append({'origin': center, 'axis': cross(x, y), 'radius': arc[2]})
        elif kind == 'solid.cylinder':
            base, r, body = [at(v) for v in p['base']], at(p['diameter']) / 2, bodies[p['targets'][0]]
            if p['axis'] == 'Y':
                body['cylinders'].append({'origin': base, 'axis': [0, 1, 0], 'radius': r})
            else:
                body['cylinders'].append({'origin': base, 'axis': [0, 0, 1], 'radius': r})
                holes[p['name']] = (base[0], base[1], base[2], base[2] + at(p['height']), r), p['targets'][0]
        elif kind == 'solid.thread':
            (x, y, low, high, r), name = holes[p['name'].replace('Thread', 'Bore')]
            top = max(box[1][2] for box in bodies[name]['boxes'])
            if p['extent'] == 'full':
                (bore,) = [c for c in bodies[name]['cylinders'] if c['axis'][1] and c['radius'] > 1.5]
                low, high = bore['origin'][2] + math.sqrt(bore['radius'] ** 2 - r ** 2), top
            else:
                high = min(high, top if slit is None else slit[0][2])
                low = high - p['length']
            threads.append({'designation': p['designation'], 'axis': [0, 0, 1], 'axis_point': [x, y, -1], 'start': low + 1, 'end': high + 1})
    measured, faces = [], {}
    part = GEN.parse(code)
    for name, body in bodies.items():
        lows = [min(box[0][i] for box in body['boxes']) for i in range(3)]
        highs = [max(box[1][i] for box in body['boxes']) for i in range(3)]
        found = [{'cylinder': c} for c in body['cylinders']]
        flat = lambda x, y, z, axis, sign, area: found.append({'surface_type': 'plane', 'centroid': [x, y, z], 'area': area,
                                                              'plane_normal': [sign if i == axis else 0 for i in range(3)]})
        for (x0, _, z0), (x1, _, z1) in body['boxes']:
            flat(x0, 0, (z0 + z1) / 2, 0, -1, 100)
            flat(x1, 0, (z0 + z1) / 2, 0, 1, 100)
        if len(body['boxes']) > 1:                          # the flange top, on both sides of the upright
            flange, upright = body['boxes']
            for side in (0, 1):
                flat((flange[side][0] + upright[side][0]) / 2, 0, flange[1][2], 2, 1, 100)
        if slit and name == 'Support':
            x = slit[1][0] - 1
            center = math.copysign((abs(x) + values['shaft_d'] / 2) / 2, x)
            area = (abs(x) - values['shaft_d'] / 2) * values['depth_t']
            flat(center, 0, slit[0][2], 2, 1, area)
            flat(center, 0, slit[1][2], 2, -1, area)
        verticals = {}
        for x, y, a, b, r in (h for h, owner in holes.values() if owner == name):
            verticals.setdefault((x, y), []).append((a, b, r))
        for (x, y), cuts in verticals.items():
            inside = [c for c in cuts if any(o[0] <= c[0] and o[1] >= c[1] and o[2] > c[2] for o in cuts)]
            for a, b, r in inside:                           # a narrow cut inside a wider one leaves no wall
                found[:] = [f for f in found if f.get('cylinder') != {'origin': [x, y, a], 'axis': [0, 0, 1], 'radius': r}]
            cuts = [c for c in cuts if c not in inside]
            wide = [c for c in cuts if c[2] > 3.4 or c[0] > 0]
            if len(wide) > 1:                                # the floor of the counterbore
                flat(x, y, max(c[0] for c in wide), 2, 1, 50)
            for a, b, r in cuts:
                if a > 0 and r < 3.45:                       # the floor of a tapped bore that stops inside the part
                    if values.get('screw_e') and a < values['axis_h'] - values['slit_c'] / 2:
                        flat(x, y, a, 2, 1, math.pi * r * r)
        faces[name] = found
        measured.append({'name': name, 'closed': True, 'bbox': {'min': lows, 'max': highs}})
    pilots = []
    screws = [(h, owner) for n, (h, owner) in holes.items() if n.startswith(('ScrewBore', 'SetBore'))]
    for (x, y, a, b, r), _ in screws:
        pilots.append((r, values['axis_h'] - values['slit_c'] / 2 - a if part.wide else 0))
    for body, volume in zip(measured, checker.body_volumes(part, pilots)):
        body['volume_mm3'] = volume
    return {'bodies': measured}, faces, threads


def failed(code, replies):
    return [r[1] for r in checker.evaluate(GEN.parse(code), *replies).rows if not r[0]]


def mirrored(replies, axis, about=0.0):
    measured, faces, threads = json.loads(json.dumps(replies))
    turn = lambda p: [2 * about - v if i == axis else v for i, v in enumerate(p)]
    sign = lambda n: [-v if i == axis else v for i, v in enumerate(n)]
    for body in measured['bodies']:
        a, b = turn(body['bbox']['min']), turn(body['bbox']['max'])
        body['bbox'] = {'min': [min(p) for p in zip(a, b)], 'max': [max(p) for p in zip(a, b)]}
    for found in faces.values():
        for face in found:
            if 'cylinder' in face:
                face['cylinder']['origin'] = turn(face['cylinder']['origin'])
            else:
                face['centroid'], face['plane_normal'] = turn(face['centroid']), sign(face['plane_normal'])
    for thread in threads:
        thread['axis_point'], thread['axis'] = turn(thread['axis_point']), sign(thread['axis'])
    return measured, faces, threads


def integrated(part, pilots, step=.1):
    """The volume of each body by columns over the footprint, from the letters alone: a second way to the checker's sum."""
    s = part.spec
    H, H1, T, L, L2, S, R = s['H'], s['H1'], s['T'], s['L'], s['L2'], s['S'], s['D'] / 2
    h = s['C'] / 2 if part.wide else 0
    quarter = lambda u: 1 - math.sqrt(max(1 - (1 - u) ** 2, 0)) if u < 1 else 0          # what R1 takes, u mm in from the edge
    holes = []                                                                            # (x, y, radius, z0, z1, body)
    for y in ([0] if not part.wide or s['T1'] is None else [-s['T1'] / 2, s['T1'] / 2]):
        holes += [(x, y, s['d'] / 2, 0, S, 0) for x in (-s['L1'] / 2, s['L1'] / 2)]
    screws = [] if not part.wide else [-s['E'] / 2, s['E'] / 2] if part.split else [s['E']]
    upper = 1 if part.split else 0
    for x, (rm, depth) in zip(screws, pilots):
        holes += [(x, 0, s['d2'] / 2, H + h, H1 - s['l'], upper), (x, 0, s['d1'] / 2, H1 - s['l'], H1, upper), (x, 0, rm, H - h - depth, H - h, 0)]
    volumes = [0.0, 0.0] if part.split else [0.0]
    nx, ny = round(L / step), round(T / 2 / step)
    for i in range(nx):
        x = -L / 2 + L / nx * (i + .5)
        for j in range(ny):
            y = T / 2 / ny * (j + .5)                                                     # half: nothing differs from front to back
            cell = 2 * (L / nx) * (T / 2 / ny)
            inside = abs(x) < L2 / 2
            top = H1 - max(quarter(L2 / 2 - abs(x)), quarter(T / 2 - y)) if inside else S - quarter(T / 2 - y)
            r = R + max(y - (T / 2 - 1), 0)                                               # the bore with C1
            w = math.sqrt(r * r - x * x) if abs(x) < r else 0
            spans = [[(0, top)]]
            if part.split:
                spans = [[(0, min(top, H - h))], [(H + h, top)] if inside else []]
            cuts = [(H - w, H + w)] if w else []
            if part.slit and x > 0 and inside:
                cuts.append((H - h, H + h))
                if w:
                    cuts = [(min(H - w, H - h), max(H + w, H + h))]
            for body, parts_ in enumerate(spans):
                for z0, z1 in parts_:
                    length = z1 - z0 - sum(max(min(b, z1) - max(a, z0), 0) for a, b in cuts)
                    for hx, hy, hr, a, b, owner in holes:
                        for yy in {y, -y}:                                                 # a hole in one half counts half
                            if owner == body and (x - hx) ** 2 + (yy - hy) ** 2 < hr * hr:
                                length -= max(min(b, z1) - max(a, z0), 0) / (2 if y != -y else 1)
                    if not part.wide and x * x + y * y < pilots[0][0] ** 2:
                        length -= top - (H + math.sqrt(R * R - x * x))
                    volumes[body] += length * cell
    return volumes


class Printed(unittest.TestCase):
    def test_every_cell_of_the_size_tables(self):
        self.assertEqual(list(cat.SIZES[SET]), list(PAGE_SET))
        for no, row in PAGE_SET.items():
            have = cat.SIZES[SET][no]
            self.assertEqual(tuple(have[k] for k in 'D H L H1 T L1 d L2 A S B1 B2 B3 M mass mass_al'.split()), row, no)
            self.assertEqual(no, f"{have['D']}{have['H']}")
        for design, e, page in ((SLIT, 10, 304), (SPLIT, 11, 305)):
            self.assertEqual(list(cat.SIZES[design]), [str(r[0]) for r in PAGE_WIDE])
            for row, mass in zip(PAGE_WIDE, MASS[design]):
                have = cat.SIZES[design][str(row[0])]
                self.assertEqual(tuple(have[k] for k in 'D H L H1 T T1 L1 d L2 S E C M d1 d2 l mass mass_al'.split()),
                                 row[:10] + (row[e],) + row[12:] + mass, (design, row[0]))
                self.assertEqual(have['page'], page)

    def test_a_is_half_of_l_as_printed(self):
        self.assertTrue(all(r['A'] == r['L'] / 2 for r in cat.SIZES[SET].values()))

    def test_tap_drill_is_the_size_less_the_coarse_pitch(self):
        for size, row in cat.THREADS.items():
            self.assertLess(abs(int(size) - row['pitch'] - row['pilot']), .06, size)

    def test_the_scaled_depths_follow_the_drawing(self):
        """Points on the page: the thread 12.03 and the drill 14.85 below the lower face; the printed heights of the same view."""
        drawn = {'H1': 37.6, 'H': 22.56, 'S': 7.52, 'C': 1.5, 'l': 6.76}
        for row in PAGE_WIDE:
            values = {'H1': row[3], 'H': row[1], 'S': row[9], 'C': row[12], 'l': row[16]}
            per_mm = max(drawn[k] / values[k] for k in drawn)
            for column, length in (('thread_depth', 12.03), ('drill_depth', 14.85)):
                want = length / per_mm
                have = cat.DEPTHS[str(row[0])][column]
                self.assertTrue(have <= want + .011 and want - have < .12, (row[0], column, have, want))


class Shape(unittest.TestCase):
    def test_rows_switch_the_printed_threads_and_base_holes(self):
        for design in (SET, SLIT, SPLIT):
            for row in named(design, 'config.row'):
                spec = cat.SIZES[design][row['name']]
                on = {k[9:] for k, v in row['values'].items() if k.startswith('suppress:') and not v}
                threads = [p for p in named(design, 'solid.thread') if p['name'] in on]
                self.assertEqual({p['designation'] for p in threads}, {f"M{spec['M']}"}, (design, row['name']))
                self.assertEqual(len(threads), 2 if design == SPLIT else 1)
                if design != SET:
                    self.assertEqual({p['length'] for p in threads}, {cat.DEPTHS[row['name']]['thread_depth']})
                    bores = [p for p in named(design, 'solid.cylinder') if p['name'].startswith('ScrewBore') and p['name'] in on]
                    for bore in bores:
                        self.assertEqual(bore['height'], f"slit_c/2+{cat.DEPTHS[row['name']]['drill_depth']}")
                    self.assertEqual(sum(n.startswith('BaseHole') for n in on), 2 if spec['T1'] is None else 4)

    def test_threads_are_picked_on_their_bore_with_the_first_values(self):
        for design in (SET, SLIT, SPLIT):
            values, made = defaults(design), {}
            for command in recipe(design):
                p = command['params']
                if command['command'] == 'solid.cylinder':
                    made[p['name']] = p
                elif command['command'] == 'timeline.suppress':
                    made.pop(p['feature'], None)
                elif command['command'] == 'solid.thread':
                    with self.subTest(design=design, thread=p['name']):
                        bore = made[p['name'].replace('Thread', 'Bore')]
                        base = [evaluated(v, values) for v in bore['base']]
                        x, y, z = p['faces'][0]['point']
                        self.assertEqual(p['faces'][0]['body'], bore['targets'][0])
                        self.assertAlmostEqual(math.hypot(x - base[0], y - base[1]), evaluated(bore['diameter'], values) / 2)
                        self.assertEqual(bore['diameter'], cat.THREADS[p['designation'][1:]]['pilot'])
                        self.assertTrue(base[2] < z < base[2] + evaluated(bore['height'], values))
                        self.assertGreater(p['from'][2], 200)

    def test_every_code_passes_its_check(self):
        codes = [line for line in GEN.codes() if line.valid]
        self.assertEqual(len(codes), 60)
        for line in codes:
            with self.subTest(code=line.code):
                self.assertEqual(failed(line.code, built(line.code)), [])

    def test_the_volume_agrees_with_an_integration(self):
        for code in ('SHTBT815', 'SHTCTN16', 'SHTDMN16'):
            part = GEN.parse(code)
            design, values, off = parameters(code)
            if part.wide:
                pilot = cat.THREADS[str(part.spec['M'])]['pilot'] / 2
                pilots = [(pilot, part.depths['drill_depth'])] * (2 if part.split else 1)
            else:
                pilots = [(cat.THREADS[str(part.spec['M'])]['pilot'] / 2, 0)]
            for ours, other in zip(checker.body_volumes(part, pilots), integrated(part, pilots, .04)):
                self.assertLess(abs(ours - other), 4e-4 * other, (code, ours, other))

    def test_the_volume_is_near_the_printed_mass(self):
        for line in GEN.codes():
            if not line.valid:
                continue
            part = GEN.parse(line.code)
            volume = sum(b['volume_mm3'] for b in built(line.code)[0]['bodies'])
            aluminum = part.kind['material'].startswith('aluminum')
            mass = volume * (2.7 if aluminum else 7.85) / 1000
            want = part.spec['mass_al' if aluminum else 'mass']
            if part.size != '815':          # printed 29 g (aluminum 10), about three quarters of its printed block
                self.assertLess(abs(mass - want), .09 * want + 1, (line.code, mass, want))

    def test_swapped_letters_fail(self):
        pairs = {SET: ['base_l pitch_l', 'tower_l pitch_l', 'axis_h top_h', 'depth_t shaft_d', 'hole_d foot_s', 'tower_l base_l'],
                 SLIT: ['base_l pitch_l', 'tower_l pitch_l', 'cbore_d clearance_d', 'cbore_l slit_c', 'screw_e depth_t', 'axis_h top_h', 'foot_s hole_d'],
                 SPLIT: ['base_l pitch_l', 'tower_l screw_e', 'cbore_d clearance_d', 'cbore_l slit_c', 'base_t1 pitch_l', 'depth_t shaft_d']}
        for design, swaps in pairs.items():
            for code in SAMPLES[design]:
                _, values, off = parameters(code)
                for swap in swaps:
                    a, b = swap.split()
                    if values[a] != values[b] and not (a == 'base_t1' and part_has_two_holes(code)):
                        with self.subTest(code=code, swap=swap):
                            self.assertNotEqual(failed(code, built(code, values | {a: values[b], b: values[a]}, off)), [])

    def test_a_small_change_of_each_dimension_names_its_row(self):
        rows = dict(shaft_d='D shaft bore', axis_h='H mounting face', base_l='L left end', top_h='H1 mounting', depth_t='T front face', pitch_l='L1 / 2',
                    hole_d='base hole: d', tower_l='L2 left side', bore_a='A left end', foot_s='S left flange', base_t1='T1 / 2', screw_e='from the bore axis',
                    slit_c='C height', cbore_d='d1 counterbore', clearance_d='d2 clearance', cbore_l='l counterbore')
        for design, codes in SAMPLES.items():
            for code in codes:
                _, values, off = parameters(code)
                for name in values:
                    if name == 'base_t1' and part_has_two_holes(code):
                        continue
                    with self.subTest(code=code, parameter=name):
                        self.assertIn(rows[name], ' '.join(failed(code, built(code, values | {name: values[name] + .1}, off))))

    def test_mirror_images_fail(self):
        for code in SAMPLES[SLIT]:
            wrong = ' '.join(failed(code, mirrored(built(code), 0)))
            self.assertIn('slit on the right side only', wrong)
            self.assertIn('right clamp screw: E', wrong)
        for codes in SAMPLES.values():
            for code in codes:                  # upside down
                self.assertNotEqual(failed(code, mirrored(built(code), 2, GEN.parse(code).spec['H1'] / 2)), [])

    def test_a_missing_round_fails(self):
        for codes in SAMPLES.values():
            for code in codes:
                measured, faces, threads = built(code)
                sharp = {n: [f for f in found if abs(f.get('cylinder', {}).get('radius', 0) - 1) > .01] for n, found in faces.items()}
                self.assertEqual(sum(row.startswith('R1') for row in failed(code, (measured, sharp, threads))), 3)

    def test_a_missing_chamfer_changes_the_volume(self):
        for code in ('SHTBT815', 'SHTCTN10', 'SHTDMN30'):
            measured, faces, threads = built(code)
            part = GEN.parse(code)
            measured['bodies'][0]['volume_mm3'] += math.pi * (part.spec['D'] + 2 / 3) / (2 if part.split else 1)
            self.assertIn('volume', ' '.join(failed(code, (measured, faces, threads))))

    def test_threads_of_the_wrong_size_or_missing_fail(self):
        for codes in SAMPLES.values():
            for code in codes:
                measured, faces, threads = built(code)
                self.assertIn('threads in all', failed(code, (measured, faces, threads[:-1])))
                self.assertNotEqual(failed(code, (measured, faces, [dict(t, designation='M5') for t in threads])), [])
                moved = [dict(t, start=t['start'] + .5, end=t['end'] + .5) for t in threads]
                self.assertNotEqual(failed(code, (measured, faces, moved)), [])

    def test_unprinted_values_are_gaps_and_never_pass(self):
        rows = checker.evaluate(GEN.parse('SHTDTN20'), *built('SHTDTN20')).rows
        for name in ('thread depth', 'tap drill', 'cast lettering', 'mass'):
            found = [r for r in rows if name in r[1]]
            self.assertTrue(found and all(r[0] is checker.GAP for r in found), name)


def part_has_two_holes(code):
    part = GEN.parse(code)
    return part.wide and part.spec['T1'] is None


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


class Codes(unittest.TestCase):
    def same(self, code):
        first, second = python(code), solidcraft(code)
        self.assertEqual(first, second, code)
        return first

    def test_printed_examples(self):
        for code in ('SHTBT3030', 'SHTCTN20', 'SHTDT N20'.replace(' ', ''), 'SHTDMN25', 'shtbt-815', 'SHTCT N10'):
            self.assertIsNotNone(self.same(code)[0], code)

    def test_the_narrow_clamp_types_are_refused(self):
        for code, kind, page in (('SHTCS2025', 'side slit', 304), ('SHTCT815', 'side slit', 304), ('SHTCM3030', 'side slit', 304),
                                 ('SHTCA1020', 'side slit', 304), ('SHTDT1320', 'split', 305), ('SHTDM815', 'split', 305), ('SHTDA3030', 'split', 305)):
            made, why = self.same(code)
            self.assertIsNone(made)
            self.assertEqual(why, f'{code}: the page prints no clearance hole and no counterbore for the clamp screw of the narrow {kind} types, '
                                  f'so they are not made (2019 US catalog p.{page})')

    def test_types_the_page_does_not_print(self):
        for code, text in (('SHTBTN20', 'the set screw type has no wide version'), ('SHTCSN20', 'not printed in stainless steel; nearest: SHTCTN or SHTCMN'),
                           ('SHTCAN10', 'not printed in aluminum'), ('SHTDS1020', 'the split type is not printed in stainless steel'),
                           ('SHTDSN16', 'nearest: SHTDTN or SHTDMN'), ('SHTDAN16', 'not printed in aluminum')):
            made, why = self.same(code)
            self.assertIsNone(made)
            self.assertIn(text, why)

    def test_a_refusal_names_the_right_code(self):
        for code, right in (('SHTBT820', 'order SHTBT815'), ('SHTBT8', 'order SHTBT815'), ('SHTBM20', 'order SHTBM2025 or SHTBM2030'),
                            ('SHTBT8-15', 'order SHTBT815'), ('SHTBA1325', 'order SHTBA1320'), ('SHTCTN1020', 'order SHTCTN10'),
                            ('SHTDMN2530', 'order SHTDMN25'), ('SHTDTN-20', 'order SHTDTN20')):
            made, why = self.same(code)
            self.assertIsNone(made, code)
            self.assertIn(right, why)

    def test_only_the_listed_sizes_are_accepted(self):
        for n in range(1, 4100):
            code = f'SHTBT{n}'
            self.assertEqual(python(code)[0] is not None, str(n) in PAGE_SET, code)
        for n in range(1, 60):
            for typ in ('SHTCTN', 'SHTDMN'):
                self.assertEqual(self.same(f'{typ}{n}')[0] is not None, n in (10, 12, 16, 20, 25, 30), f'{typ}{n}')

    def test_both_readers_agree_on_odd_spellings(self):
        for code in ('SHTCTN', 'SHTBT0815', 'SHTBT815X', 'SHTBT 2025', 'SHTBT_815', 'SHTBTN', 'SHTCTNN10', 'SHTCTN-10', 'SHTCT-N10',
                     'SHTDTN10.0', 'SHTBA-8-15', 'shtcmn30', 'SHTDT20'):
            self.same(code)

    def test_the_codes_belong_to_this_generator_alone(self):
        for code in ('SHTBT815', 'SHTCTN20', 'SHTDMN30'):
            self.assertEqual(registry.find(code).id, ID)
        for code in ('SHSTB10-25', 'SHSTA10-10', 'SHSPB10-25', 'SHSWB8-30'):     # misumi.shf.shaft-holder and misumi.shsp.bottom-mount-support
            self.assertIsNone(python(code)[0])
            self.assertEqual(solidcraft(code), (None, 'no template'))


class Package(unittest.TestCase):
    def test_the_manifest_states_what_the_page_says_of_the_pilot_hole(self):
        # p.305, beside the wide split type: "Pilot hole for tapped hole M may be through."
        manifest = tomllib.loads((GEN.dir / 'generator.toml').read_text())
        self.assertIn('may be through', ' '.join(manifest['guarantee']['not_guaranteed']))

    def test_tables_follow_the_data(self):
        for design in (SET, SLIT, SPLIT):
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, (design, name))

    def test_recipes_and_readers_are_sound(self):
        sources = set()
        for design in (SET, SLIT, SPLIT):
            folder = GEN.dir / 'parametric' / design
            self.assertEqual(recipe_static.check(folder), [])
            names = [p['name'] for p in named(design, 'parameters.add')]
            self.assertNotIn('g', names)
            self.assertLessEqual(len(names), 64)
            sources.add((folder / 'generator.rhai').read_text())
        self.assertEqual(len(sources), 1, 'the three designs share one reader')
        self.assertEqual(rhai_static.check(sources.pop()), [])

    def test_a_design_reads_back_as_its_code(self):
        for design, codes in SAMPLES.items():
            for code in codes:
                reply = READERS[design].parse(code)[0]['parameters']
                self.assertEqual(reply['part_type'] + reply['size_code'], code)

    def test_the_proof_measures_the_whole_part(self):
        for codes in SAMPLES.values():
            for code in codes:
                build = {'properties': built(code)[0]}
                for row in GEN.module('proof').dimensions(code, None, None, build):
                    self.assertAlmostEqual(row['ours'], row['printed'], msg=f"{code} {row['item']}")


if __name__ == '__main__':
    unittest.main()
