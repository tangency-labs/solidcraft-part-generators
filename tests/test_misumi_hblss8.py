"""MISUMI thin, block and plate brackets: the printed values, the check (swapped letters, turned parts, wrong side), the three recipes and their readers."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from runtime.check import label
from tests import rhai_reader

ID = 'misumi.hblss8.bracket'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = ['hblss8-' + d for d in cat.DESIGNS]
PLANES = {'XY': ([0, 0, 0], [1, 0, 0], [0, 1, 0]), 'YZ': ([0, 0, 0], [0, 1, 0], [0, 0, 1])}
SETS = ['SET', 'SST', 'SEU', 'SSU', 'SEP', 'SSP']
ALL = ['HBLSS8', 'HBLSSB8', 'HBLSD8', 'HBLSS8-45', 'HBLSD8-45', 'HBLBL6', 'HBLBL8', 'HBLPL6-5050', 'HBLPL6-6060', 'HBLPL8-8080']


def commands(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def circle(a, b, c):
    """Center and radius of the circle through three points of a sketch."""
    square = lambda p: p[0] * p[0] + p[1] * p[1]
    det = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    x = (square(a) * (b[1] - c[1]) + square(b) * (c[1] - a[1]) + square(c) * (a[1] - b[1])) / det
    y = (square(a) * (c[0] - b[0]) + square(b) * (a[0] - c[0]) + square(c) * (b[0] - a[0])) / det
    return [x, y], math.dist(a, (x, y))


def solids(code, change=None):
    """The active sketches and solids of the recipe with the row and the parameters the reader gives for `code`, every number worked out."""
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    recipe, reply = commands(design), READERS[design].parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in recipe if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    row = next(c['params']['values'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k[6:]: v for k, v in row.items() if k.startswith('param:')})
    values.update({k: v for k, v in reply['parameters'].items() if k in values})
    numbers = {k: float(v) for k, v in values.items()}
    numbers.update(change or {})
    off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}

    def at(v):
        if isinstance(v, list):
            return [at(x) for x in v]
        return float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)

    sketches, out = {}, []
    for command in recipe:
        name, p = command['command'], command['params']
        if name == 'sketch.create':
            plane = p['plane']
            origin, u, v = PLANES[plane] if isinstance(plane, str) else (at(plane['origin']), plane['x_dir'], plane['y_dir'])
            normal = cross(u, v)
            origin = [o + at(p.get('offset', 0)) * n for o, n in zip(origin, normal)]
            current = sketches[p['name']] = {'origin': origin, 'u': u, 'v': v, 'normal': normal, 'pieces': []}
        elif name == 'sketch.line':
            points = [at(q) for q in p['points']]
            current['pieces'] += [('line', a, b) for a, b in zip(points, points[1:] + (points[:1] if p.get('closed') else []))]
        elif name == 'sketch.arc.three_point':
            current['pieces'].append(('arc', at(p['start']), at(p['end']), at(p['through'])))
        elif name.startswith('solid.') and p['name'] not in off:
            kind = {'name': p['name'], 'cut': p['operation'] == 'cut'}
            if name == 'solid.extrude':
                out.append({**kind, 'sketch': sketches[p['sketch']], 'length': at(p['distance'])})
            else:
                out.append({**kind, 'base': at(p['base']), 'radius': at(p['diameter']) / 2, 'length': at(p['height']), 'axis': 'XYZ'.index(p['axis'])})
    return out, numbers


def built(code, change=None):
    """inspect.measure and model.faces of that recipe: the walls and ends of the one extrusion, the round walls and the floors of the holes."""
    parts, numbers = solids(code, change)
    body, cuts = parts[0], parts[1:]
    s, length = body['sketch'], body['length']
    space = lambda q, d: [s['origin'][i] + q[0] * s['u'][i] + q[1] * s['v'][i] + d * s['normal'][i] for i in range(3)]
    points = [p[1] for p in s['pieces']]
    ends = [space(p, d) for p in points for d in (0, length)]
    low, high = [min(p[i] for p in ends) for i in range(3)], [max(p[i] for p in ends) for i in range(3)]
    faces = []
    for _, a, b in s['pieces']:
        normal = cross([y - x for x, y in zip(space(a, 0), space(b, 0))], s['normal'])
        faces.append({'surface_type': 'plane', 'plane_normal': [n / math.hypot(*normal) for n in normal],
                      'centroid': space([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], length / 2)})
    middle = [(max(p[i] for p in points) + min(p[i] for p in points)) / 2 for i in (0, 1)]
    faces += [{'surface_type': 'plane', 'plane_normal': list(s['normal']), 'centroid': space(middle, d)} for d in (0, length)]
    leg = {1: numbers['upright_t'], 2: numbers['foot_t']} if 'foot_t' in numbers else {}         # a hole of a thin bracket passes one leg only
    for cut in cuts:
        axis, start = cut['axis'], cut['base'][cut['axis']]
        top = leg.get(axis, high[axis])
        across = [v for i, v in enumerate(cut['base']) if i != axis]
        a, b = max(start, low[axis]), min(start + cut['length'], top)
        for other in cuts:                                                   # the wall left beside a wider bore on the same axis line
            if other['axis'] == axis and other['radius'] > cut['radius'] and [v for i, v in enumerate(other['base']) if i != axis] == across:
                c, d = other['base'][axis], other['base'][axis] + other['length']
                a, b = (d, b) if c <= a else (a, c)
        put = lambda z: [z if i == axis else v for i, v in enumerate(cut['base'])]
        normal = [int(i == axis) for i in range(3)]
        faces.append({'surface_type': 'cylinder', 'centroid': put((a + b) / 2), 'cylinder': {'radius': cut['radius'], 'origin': put(start), 'axis': normal}})
        faces += [{'surface_type': 'plane', 'plane_normal': normal, 'centroid': put(z)} for z in (start, start + cut['length']) if low[axis] < z < top]
    return {'bodies': [{'closed': True, 'bbox': {'min': low, 'max': high}}]}, faces


def verdicts(code, measured=None):
    return checker.evaluate(GEN.parse(code), *(measured or built(code))).rows


def failed(code, measured=None):
    return [r[1] for r in verdicts(code, measured) if label(r[0]) == 'FAIL']


def moved(code, where):
    """The part of `code` with every point and direction sent through `where`, a mirror or a turn about the origin."""
    measurement, faces = built(code)
    box = measurement['bodies'][0]['bbox']
    ends = [where(box['min']), where(box['max'])]
    box['min'], box['max'] = [min(p) for p in zip(*ends)], [max(p) for p in zip(*ends)]
    for f in faces:
        f['centroid'] = where(f['centroid'])
        holder, keys = (f['cylinder'], ('origin', 'axis')) if 'cylinder' in f else (f, ('plane_normal',))
        for key in keys:
            holder[key] = where(holder[key])
    return measurement, faces


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READERS[design].parse(code)[0]['properties']['part_number'], None)


class Printed(unittest.TestCase):
    def test_thin_brackets(self):
        """Typed from pp.2786 and 2824."""
        figures = {'HBLSS8': dict(width=30, foot=40, upright=40, foot_t=6, upright_t=None, hole_d=9, foot_at=30, tip_at=None, upright_at=20, end_at=15, pitch=None),
                   'HBLSD8': dict(width=70, foot=40, upright=40, foot_t=6, upright_t=None, hole_d=9, foot_at=30, tip_at=None, upright_at=20, end_at=15, pitch=40),
                   'HBLSS8-45': dict(width=20, foot=51, upright=40, foot_t=14, upright_t=14, hole_d=9, foot_at=None, tip_at=10, upright_at=22.5, end_at=10, pitch=None),
                   'HBLSD8-45': dict(width=65, foot=51, upright=40, foot_t=14, upright_t=14, hole_d=9, foot_at=None, tip_at=10, upright_at=22.5, end_at=10, pitch=45)}
        figures['HBLSSB8'] = figures['HBLSS8']
        for key, want in figures.items():
            self.assertEqual({k: cat.SIZES[key][k] for k in want}, want, key)
            if want['pitch']:
                self.assertEqual(2 * want['end_at'] + want['pitch'], want['width'], key)

    def test_block_brackets(self):
        """Typed from pp.2748 and 2787."""
        keys = ('length', 'width', 'height', 'bore_d', 'hole_d', 'from_closed_end', 'from_bottom', 'from_side', 'wall', 'lower_wall')
        self.assertEqual([cat.SIZES['HBLBL6'][k] for k in keys], [30, 20, 25, 11, 7, 20, 15, 10, 5, 5])
        self.assertEqual([cat.SIZES['HBLBL8'][k] for k in keys], [35, 30, 35, 14, 9, 25, 20, 15, 6, 6])

    def test_plate_brackets(self):
        """Typed from pp.2749 and 2788: A, B, thickness, C, the rows from the ends and from the sides, then Z1 and Z2."""
        keys = ('length', 'width', 'thick', 'corner_c', 'outer_from_end', 'inner_from_end', 'row_from_side')
        self.assertEqual([cat.SIZES['HBLPL6-5050'][k] for k in keys], [90, 50, 12, 1, 10, 10 + 10 + 15, 15])
        self.assertEqual([cat.SIZES['HBLPL6-6060'][k] for k in keys], [100, 60, 12, 1, 10, 10 + 10 + 15, 15])
        self.assertEqual([cat.SIZES['HBLPL8-8080'][k] for k in keys], [140, 80, 16, 1, 15, 15 + 15 + 20, 20])
        for key, pitch in (('HBLPL6-5050', 20), ('HBLPL6-6060', 30), ('HBLPL8-8080', 40)):         # G, printed along both directions
            s = cat.SIZES[key]
            self.assertEqual((s['length'] - 2 * s['inner_from_end'], s['width'] - 2 * s['row_from_side']), (pitch, pitch), key)
            self.assertEqual([s[k] for k in ('hole_d', 'cb_d', 'cb_depth')], [9, 14, 9], key)
            self.assertEqual([s[k] for k in ('back_hole_d', 'back_cb_d', 'back_depth')], [None] * 3 if '8' in key else [6.5, 11, 6.5], key)

    def test_the_9090_plate_does_not_add_up(self):
        self.assertNotEqual(15 + 15 + 20 + 45 + 20 + 15 + 15, 140)

    def test_scaled_sizes(self):
        """The smallest result against the printed lengths in the same direction, rounded down to 0.1 mm."""
        points = {('HBLSS8', 'upright_t'): (2.53, [(17.33, 40), (12.34, 30)]), ('HBLSD8', 'upright_t'): (2.79, [(18.60, 40), (13.95, 30)]),
                  ('HBLPL8-8080', 'back_hole_d'): (6.53, [(6.53, 9), (71.36, 140)]), ('HBLPL8-8080', 'back_cb_d'): (10.09, [(10.09, 14), (71.36, 140)]),
                  ('HBLPL8-8080', 'back_depth'): (5.64, [(5.64, 9), (9.20, 16)])}
        points['HBLSSB8', 'upright_t'] = points['HBLSS8', 'upright_t']
        self.assertEqual({(s, n) for s, names in cat.SCALED.items() for n in names}, set(points))
        for (shape, name), (size, printed) in points.items():
            self.assertAlmostEqual(cat.SCALED[shape][name], math.floor(min(size * mm / pt for pt, mm in printed) * 10 + 1e-6) / 10, msg=(shape, name))

    def test_the_volume_agrees_with_the_printed_mass(self):
        """Aluminum 2.7 and steel 7.87 g/cm3, within 6 percent."""
        for key in ALL:
            parts, n = solids(key)
            area = lambda d: math.pi * d * d / 4
            if 'foot_t' in n:
                holes = sum(p['cut'] for p in parts) / 2
                volume = n['width'] * (n['foot'] * n['foot_t'] + (n['upright'] - n['foot_t']) * n['upright_t']) - holes * area(n['hole_d']) * (n['foot_t'] + n['upright_t'])
            elif 'bore_x' in n:
                bores = area(n['bore_d']) * (n['length'] - n['wall'] + n['height'] - n['lower_wall']) - 2 / 3 * n['bore_d'] ** 3
                volume = n['length'] * n['width'] * n['height'] - bores - area(n['hole_d']) * (n['wall'] + n['lower_wall'])
            else:
                front = area(n['cb_d']) * n['cb_depth'] + area(n['hole_d']) * (n['thick'] - n['cb_depth'])
                back = area(n['back_cb_d']) * n['back_depth'] + area(n['back_hole_d']) * (n['thick'] - n['back_depth'])
                volume = n['plate_l'] * n['plate_w'] * n['thick'] - 4 * (front + back)
            density = 7.87 if 'plate_l' in n else 2.7
            self.assertAlmostEqual(volume * density / 1000 / cat.TYPES[key]['mass_g'], 1, delta=.06, msg=key)

    def test_alterations(self):
        want = {k: SETS + ['SEC'] for k in ('HBLSS8', 'HBLSSB8', 'HBLSD8')} | {k: SETS for k in ('HBLSS8-45', 'HBLSD8-45', 'HBLBL6', 'HBLBL8')}
        for key in ALL:
            self.assertEqual(cat.alterations(key), want.get(key, ['DC']), key)
        self.assertEqual(list(cat.TYPES), ALL)
        self.assertEqual({k for k, t in cat.TYPES.items() if t['surface'] == 'black anodize'}, {'HBLSSB8'})


class Recipe(unittest.TestCase):
    def test_cuts_start_or_end_outside(self):
        """No cut ends flush with a face: a through hole overshoots both faces by 1 mm, a bore the face it opens in."""
        for code in ALL:
            parts, n = solids(code)
            tops = {'thin': (None, n.get('upright_t'), n.get('foot_t')), 'block': (n.get('length'), None, n.get('height')), 'plate': (None, None, n.get('thick'))}
            for p in parts[1:]:
                top, start = tops[cat.TYPES[code]['design']][p['axis']], p['base'][p['axis']]
                over = abs(start + p['length'] - top - 1) < 1e-9
                self.assertTrue(start == -1 or over, (code, p['name']))
                if 'Hole' in p['name']:
                    self.assertTrue(start == -1 and over, (code, p['name']))

    def test_plate_corners(self):
        points = [p[1] for p in solids('HBLPL6-5050')[0][0]['sketch']['pieces']]
        self.assertEqual({(abs(x), abs(y)) for x, y in points}, {(45, 24), (44, 25)})
        self.assertEqual(len(points), 8)

    def test_the_center_hole_comes_with_dc_only(self):
        for code in ('HBLPL6-5050', 'HBLPL8-8080'):
            self.assertNotIn('CenterHole', {p['name'] for p in solids(code)[0]})
            hole = next(p for p in solids(code + '-DC17')[0] if p['name'] == 'CenterHole')
            self.assertEqual((hole['radius'], hole['base'][:2]), (8.5, [0, 0]))


class Check(unittest.TestCase):
    def test_every_code_passes(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(failed(line.code), [], line.code)

    def test_every_printed_size_is_checked(self):
        """A part with one parameter 0.1 mm off fails; only the scaled sizes may differ."""
        for code in (*ALL, 'HBLPL8-8080-DC12'):
            typ = cat.parse(code).part_type
            numbers, scaled = solids(code)[1], cat.SCALED.get(typ, {})
            for name in numbers:
                measured = built(code, {name: numbers[name] + .1})
                if name in scaled or name == 'pitch' and not cat.SIZES[typ]['pitch'] or name == 'center_d' and 'DC' not in code:
                    self.assertEqual(failed(code, measured), [], (code, name))
                else:
                    self.assertTrue(failed(code, measured), (code, name))

    def test_swapped_letters_fail(self):
        for code, pairs in {'HBLSD8': [('foot_at', 'upright_at'), ('end_at', 'upright_at'), ('width', 'foot')], 'HBLSS8-45': [('foot', 'upright')],
                            'HBLBL6': [('length', 'height'), ('bore_x', 'bore_z'), ('bore_d', 'hole_d')], 'HBLBL8': [('bore_x', 'bore_z'), ('width', 'length')],
                            'HBLPL6-6060': [('inner_x', 'outer_x'), ('cb_d', 'back_cb_d'), ('cb_depth', 'back_depth'), ('hole_d', 'back_hole_d')],
                            'HBLPL8-8080': [('inner_x', 'outer_x')]}.items():
            numbers = solids(code)[1]
            for a, b in pairs:
                self.assertTrue(failed(code, built(code, {a: numbers[b], b: numbers[a]})), (code, a, b))

    def test_exchanged_legs_of_a_thin_bracket_fail(self):
        for code in ('HBLSS8', 'HBLSD8', 'HBLSS8-45', 'HBLSD8-45'):
            self.assertTrue(failed(code, moved(code, lambda p: [p[0], p[2], p[1]])), code)

    def test_a_block_turned_end_for_end_fails(self):
        for code, length, height in (('HBLBL6', 30, 25), ('HBLBL8', 35, 35)):
            for axis, size, words in ((0, length, 'horizontal bore opens'), (2, height, 'vertical bore opens')):
                measurement, faces = built(code)
                for f in faces:
                    for spot in [f['centroid']] + ([f['cylinder']['origin']] if 'cylinder' in f else []):
                        spot[axis] = size - spot[axis]
                self.assertTrue(any(n.startswith(words) for n in failed(code, (measurement, faces))), (code, axis))

    def test_a_plate_on_its_front_fails(self):
        for code, thick in (('HBLPL6-5050', 12), ('HBLPL8-8080', 16)):
            measurement, faces = built(code)
            for f in faces:
                f['centroid'][2] = thick - f['centroid'][2]
            names = failed(code, (measurement, faces))
            self.assertEqual(sum('counterbore in the' in n for n in names), 8, code)

    def test_every_bracket_is_its_own_mirror_image(self):
        for code in ALL:
            axis = 1 if code.startswith('HBLBL') else 0
            self.assertEqual(failed(code, moved(code, lambda p: [-v if i == axis else v for i, v in enumerate(p)])), [], code)

    def test_a_missing_or_extra_hole_fails(self):
        for code in (*ALL, 'HBLPL6-6060-DC20'):
            measurement, faces = built(code)
            for at in [i for i, f in enumerate(faces) if 'cylinder' in f]:
                self.assertTrue(failed(code, (measurement, faces[:at] + faces[at + 1:])), (code, at))
            extra = {'surface_type': 'cylinder', 'centroid': [3.3, 4.4, 5.5], 'cylinder': {'radius': 1.7, 'origin': [3.3, 4.4, 5.5], 'axis': [0, 0, 1]}}
            self.assertIn('no other round face', failed(code, (measurement, [*faces, extra])), code)

    def test_dc_is_compared(self):
        for one, two in (('HBLPL6-5050', 'HBLPL6-5050-DC12'), ('HBLPL6-5050-DC12', 'HBLPL6-5050-DC13')):
            self.assertTrue(failed(one, built(two)), one)
            self.assertTrue(failed(two, built(one)), two)

    def test_a_center_hole_that_cuts_the_counterbores_still_passes(self):
        """From DC15 on, the hole of HBLPL6-5050 cuts into the floors of the front counterbores and moves their centroids away from it."""
        measurement, faces = built('HBLPL6-5050-DC20')
        for f in faces:
            x, y, z = f['centroid']
            if f['surface_type'] == 'plane' and abs(z - 3) < 1e-9 and abs(abs(x) - 10) < 1e-9:
                f['centroid'] = [x * 1.25, y * 1.25, z]
        self.assertEqual(failed('HBLPL6-5050-DC20', (measurement, faces)), [])

    def test_sizes_that_are_not_printed_are_never_a_pass(self):
        for code in ALL:
            gaps = [r[1] for r in verdicts(code) if label(r[0]) == 'GAP']
            want = 1 + {'HBLSS8': 1, 'HBLSSB8': 1, 'HBLSD8': 1, 'HBLPL8-8080': 12}.get(code, 0)
            self.assertEqual(len(gaps), want, (code, gaps))

    def test_an_empty_measurement_fails(self):
        for code in ALL:
            self.assertTrue(failed(code, ({'bodies': []}, [])), code)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_printed_code(self):
        for typ in ALL:
            tails = [f'DC{n}' for n in range(10, 21)] if 'PL' in typ else cat.alterations(typ)
            for code in [typ] + [f'{typ}-{t}' for t in tails]:
                self.assertEqual(self.same(code), (code, None))
                self.assertEqual(self.same(code.lower()), (code, None))
                self.assertEqual(registry.find(code).id, ID)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreaterEqual(len(lines), 18)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message), code)

    def test_parts_that_are_not_made(self):
        for code, words in {'HBLSD8-P': 'not printed', 'HBLSD8-P-SET': 'not printed', 'HBLPL8-9090': '145 mm', 'HBLPL8-9090-DC20': '145 mm', 'HBLPL6': '5050 or 6060',
                            'HBLPL6-4040': '5050 or 6060', 'HBLPL8-DC12': 'HBLPL8-8080'}.items():
            got, message = self.same(code)
            self.assertIsNone(got, code)
            self.assertIn(words, message, code)

    def test_dc_outside_the_printed_range(self):
        for typ in ('HBLPL6-5050', 'HBLPL6-6060', 'HBLPL8-8080'):
            for n in (1, 9, 21, 9999):
                self.assertIn(f'DC {n} mm is outside', self.same(f'{typ}-DC{n}')[1])
            for tail in ('DC', 'DC0', 'DC012', 'DC10000', 'SET', 'DC12-SET'):
                self.assertIn(f'{tail} is not a printed alteration', self.same(f'{typ}-{tail}')[1])

    def test_a_hyphen_that_is_missing_or_moved_names_the_listed_code(self):
        for code, listed in {'HBLSS8SET': 'HBLSS8-SET', 'HBLSS845': 'HBLSS8-45', 'HBLSD8 45': 'HBLSD8-45', 'HBLSS845-SEP': 'HBLSS8-45-SEP', 'HBLSD8-45SET': 'HBLSD8-45-SET',
                             'HBLBL6SST': 'HBLBL6-SST', 'HBLPL8-8080DC12': 'HBLPL8-8080-DC12', 'HBLPL6-6060DC20': 'HBLPL6-6060-DC20'}.items():
            self.assertIn(f': did you mean {listed}?', self.same(code)[1], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2786)
        kinds = [*cat.TYPES, *cat.REFUSED, 'HBLSS9', 'HBL', 'hblss8', 'HBLSS8-4', 'HBLPL8-80', 'HBLBL']
        for _ in range(600):
            code = rng.choice(kinds) + rng.choice(['', '', '-', ' ', '.', '--', '_']) + rng.choice(['', 'SET', 'set', 'SEC', 'P', 'P-SET', '45', '45-SET', 'DC12', 'DC21', '8080', '5050-DC12', 'SET-', 'SETS' * 5, 'S+T'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-SD8 ') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not an ordering code', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('HBLSS8', 'HBLSD8-45-SSP', 'HBLBL8-SET', 'HBLPL6-5050', 'HBLPL6-5050-DC12'):
            values = READERS[rhai_reader.read(GEN.dir, code)[0]].parse(code)[0]['parameters']
            tail = values.get('set_code') or ('NONE' if values['alt_code'] == 'NONE' else f"DC{values['center_d']:g}")
            self.assertEqual(values['part_type'] + ('' if tail == 'NONE' else '-' + tail), code)


class Package(unittest.TestCase):
    def test_the_three_designs(self):
        self.assertEqual(sorted(p.name for p in (GEN.dir / 'parametric').iterdir()), sorted(DESIGNS))
        for design in DESIGNS:
            folder = GEN.dir / 'parametric' / design
            manifest = tomllib.loads((folder / 'generator.toml').read_text())
            self.assertEqual(manifest['id'], design)
            self.assertEqual(recipe_static.check(folder), [])
            names = [c['params']['name'] for c in commands(design) if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            bodies = {c['params'].get('body_name') for c in commands(design) if c['command'].startswith('solid.')} - {None}
            self.assertEqual(bodies, {'Main'})
            rows = {k for k, t in cat.TYPES.items() if 'hblss8-' + t['design'] == design}
            rows |= {k + '-DC' for k in rows} if design == 'hblss8-plate' else set()
            self.assertEqual({c['params']['name'] for c in commands(design) if c['command'] == 'config.row'}, rows)

    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)


if __name__ == '__main__':
    unittest.main()
