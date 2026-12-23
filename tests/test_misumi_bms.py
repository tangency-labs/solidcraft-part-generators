"""MISUMI ball plungers (2019 US pp.1748-1749): the printed values, both code readers, and the check on the recipes' own shape.

The recipes are evaluated offline: coaxial cylinders, hexagons, the slot and the ball, with no CAD kernel and nothing from src/check.py.
"""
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
from runtime import recipe_static, recipe_units, registry
from runtime.check import CONFLICT
from tests import rhai_reader

ID = 'misumi.bms.ball-plunger'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
HEX, SLOT, NUTS = 'bms-hex-plunger', 'bms-slotted-plunger', 'bms-adjustable-plunger'

# Typed from the page a second time: M: (d, S, L, l, B).
METAL = {2: (1, .2, 5, 1, .9), 3: (1.5, .5, 7, 1, 1.5), 4: (2.5, .8, 9, 1.5, 2), 5: (3, .8, 12, 2, 2.5), 6: (3, .8, 13, 2.5, 3),
         8: (4, 1, 15, 2.5, 4), 10: (5, 1.2, 16, 3, 5), 12: (7.1, 1.8, 20, 3, 6), 16: (9.5, 2.5, 25, 3, 8)}
PLASTIC = {4: (2.4, .8), 5: (3.2, .8), 6: (3.2, .8), 8: (4, 1), 10: (4.8, 1.2), 12: (7.1, 1.8), 16: (9.5, 2.5)}
ROLLER = {5: (2.4, .7, 12, 2, 2.5, 1.2), 6: (3, .8, 13, 2.5, 3, 1.5), 8: (4, 1.3, 15, 2.5, 4, 2), 10: (5, 1.6, 16, 3, 5, 2.5),
          12: (7.1, 2.3, 20, 3, 6, 3), 16: (9.5, 3.1, 25, 3, 8, 4)}
FINE = {3: (1.5, .5, 7, 1, 1.5), 4: (2.5, .8, 9, 1.5, 2), 5: (3, .8, 12, 2, 2.5), 6: (3, .8, 13, 2.5, 3), 8: (4, 1, 15, 2.5, 4)}
PITCH = {3: '0.35', 4: '0.5', 5: '0.5', 6: '0.75', 8: '0.75'}
SHORT = {3: (2, .5, 5, 1, 1.5), 4: (2.5, .8, 6, 1.2, 2), 5: (3, .8, 8, 1.7, 2.5), 6: (4, 1, 9, 1.8, 3), 8: (5, 1.2, 10, 1.8, 4)}
RESIN = {6: (3.2, .8, 13, 1), 8: (4, 1, 15, 1.2), 10: (4.8, 1.2, 16, 1.5)}
ADJUSTABLE = {8: (4, 1, 16, 6.4, 5, 1), 10: (4.8, 1.2, 18, 6.5, 6, 1.3), 12: (7.1, 1.8, 22, 6.6, 8, 1.8)}
SOLD = {**dict.fromkeys(('BSM', 'BSZF'), list(METAL)), **dict.fromkeys(('BMS', 'BSX'), list(METAL)[1:]),
        **dict.fromkeys(('NBSS', 'NBSM', 'NBSZ', 'NBSX'), list(PLASTIC)), **dict.fromkeys(('BPRM', 'BPRJ'), list(ROLLER)),
        **dict.fromkeys(('BPCF', 'NPCF'), list(ADJUSTABLE)), **dict.fromkeys(('BSMN', 'BSZN', 'BNMN', 'BNZN'), list(RESIN)),
        **dict.fromkeys(('BMPJ', 'BMSJ'), list(FINE)), 'BPK': list(SHORT)}


def expected(typ, m):
    """The printed letters of a code, from the tables above."""
    if typ in ('BPRM', 'BPRJ'):
        return dict(zip(('d', 'S', 'L', 'l', 'B', 'h'), ROLLER[m]), M=m)
    if typ in ('BPCF', 'NPCF'):
        return dict(zip(('d', 'S', 'L', 'l', 'M2', 'C'), ADJUSTABLE[m]), M=m)
    if typ in ('BSMN', 'BSZN', 'BNMN', 'BNZN'):
        return dict(zip(('d', 'S', 'L', 'a'), RESIN[m]), M=m)
    table = FINE if typ in ('BMPJ', 'BMSJ') else SHORT if typ == 'BPK' else METAL
    out = dict(zip(('d', 'S', 'L', 'l', 'B'), table[m]), M=m)
    if typ.startswith('NBS'):
        out['d'], out['S'] = PLASTIC[m]
    return out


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
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


RECIPES = {d: recipe(d) for d in (HEX, SLOT, NUTS)}
VALID = [t + str(m) for t, ms in SOLD.items() for m in ms]


def number(text, values):
    return float(eval(text, {'__builtins__': {}}, {**values, 'sqrt': math.sqrt})) if isinstance(text, str) else float(text)


def row_of(code):
    design = GEN.parse(code).design
    name = READERS[design].parse(code)[0]['configuration']
    cells = next(c['params'] for c in RECIPES[design] if c['command'] == 'config.row' and c['params']['name'] == name)['values']
    values = {k.removeprefix('param:'): float(v) for k, v in cells.items() if k.startswith('param:')}
    return design, values, {k.removeprefix('suppress:') for k, v in cells.items() if k.startswith('suppress:') and v}


class Shape:
    """What SolidCraft answers for a recipe with these parameter values: bodies, faces, edges and threads."""

    def __init__(self, design, values, off):
        self.box, self.faces, self.edges, self.threads, self.reach = {}, {}, {}, [], {}
        flat = {}
        for command in RECIPES[design]:
            kind, p = command['command'], command['params']
            at = lambda v: number(v, values)
            if p.get('name') in off:
                continue
            if kind == 'sketch.create':
                flat = {'x': at(p['offset'])}
                assert p['plane'] == 'YZ'
            elif kind == 'sketch.line':
                flat['points'] = [(at(y), at(z)) for y, z in p['points']]
            elif kind == 'solid.cylinder':
                assert p['axis'] == 'X' and p['base'][1:] == [0, 0]
                self.cylinder(p, at(p['base'][0]), at(p['height']), at(p['diameter']) / 2)
            elif kind == 'solid.extrude':
                self.hexagon(p['targets'][0], flat, at(p['distance']))
            elif kind == 'solid.sphere':
                self.sphere(p, at(p['center'][0]), at(p['radius']))
            elif kind == 'solid.box':
                self.slot([at(v) for v in p['corner']], at(p['length']), at(p['width']), at(p['height']))
            elif kind == 'solid.thread':
                x, y, _ = p['faces'][0]['point']
                low, high = self.reach['bore'] if p['name'].startswith('Inner') else self.reach['Plunger'][:2]
                self.threads.append({'designation': p['designation'], 'axis': [-1, 0, 0], 'axis_point': [high, 0, 0], 'start': 0, 'end': high - low})

    def plane(self, body, normal, centroid):
        self.faces[body].append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': centroid})

    def ring(self, body, x, r):
        self.edges[body].append({'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]})

    def cylinder(self, p, x, height, r):
        assert height > 0 and r > 0, p['name']
        if p['operation'] == 'new':
            body = p['body_name']
            self.box[body] = {'name': body, 'closed': True, 'bbox': {'min': [x, -r, -r], 'max': [x + height, r, r]}}
            self.reach[body] = (x, x + height, r)
            self.faces[body], self.edges[body] = [], []
            self.plane(body, [-1, 0, 0], [x, 0, 0])
            self.plane(body, [1, 0, 0], [x + height, 0, 0])
            self.ring(body, x, r)
            self.ring(body, x + height, r)
            return
        body = p['targets'][0]
        end = min(x + height, self.reach[body][1])
        assert 0 < x < end and r < self.reach[body][2]
        self.plane(body, [1, 0, 0], [x, 0, 0])
        self.ring(body, x, r)
        self.ring(body, end, r)
        self.reach['bore'] = (x, end)

    def hexagon(self, body, flat, distance):
        low, high, r = self.reach[body]
        a, b = max(flat['x'], low), min(flat['x'] + distance, high)
        points = flat['points']
        assert a < b and all(math.hypot(*q) < r for q in points) and len(points) == 6
        for (y1, z1), (y2, z2) in zip(points, points[1:] + points[:1]):
            y, z = (y1 + y2) / 2, (z1 + z2) / 2
            size = math.hypot(y, z)
            assert abs(y * (y2 - y1) + z * (z2 - z1)) < 1e-9, 'not a regular hexagon'
            self.plane(body, [0, -y / size, -z / size], [(a + b) / 2, y, z])
        if a > low:
            self.plane(body, [1, 0, 0], [a, 0, 0])

    def sphere(self, p, x, r):
        if p['operation'] == 'new':
            self.box[p['body_name']] = {'name': p['body_name'], 'closed': True, 'bbox': {'min': [x - r, -r, -r], 'max': [x + r, r, r]}}
            self.faces[p['body_name']], self.edges[p['body_name']] = [], []
        else:
            self.ring(p['targets'][0], 0, math.sqrt(r * r - x * x))

    def slot(self, corner, length, width, height):
        low, high, r = self.reach['Plunger']
        end = min(corner[0] + length, high)
        assert corner[1] < -r and corner[1] + width > r and low < corner[0] < end
        middle = (corner[0] + end) / 2
        self.plane('Plunger', [0, 0, 1], [middle, 0, corner[2]])
        self.plane('Plunger', [0, 0, -1], [middle, 0, corner[2] + height])
        self.plane('Plunger', [1, 0, 0], [corner[0], 0, 0])
        self.ring('Plunger', corner[0], r)

    def mirrored(self, about):
        """The same part turned end for end: x becomes about - x."""
        turn = lambda q: [about - q[0], *q[1:]]
        for body in self.box.values():
            low, high = body['bbox']['min'], body['bbox']['max']
            body['bbox'] = {'min': [about - high[0], *low[1:]], 'max': [about - low[0], *high[1:]]}
        self.edges = {b: [{k: turn(q) for k, q in e.items()} for e in es] for b, es in self.edges.items()}
        self.faces = {b: [dict(f, centroid=turn(f['centroid']), plane_normal=[-f['plane_normal'][0], *f['plane_normal'][1:]]) for f in fs]
                      for b, fs in self.faces.items()}
        self.threads = [dict(t, axis=[-t['axis'][0], 0, 0], axis_point=turn(t['axis_point'])) for t in self.threads]
        return self


def built(code, change=None, off=()):
    design, values, suppressed = row_of(code)
    return Shape(design, {**values, **(change(values) if change else {})}, suppressed | set(off))


def failures(code, shape):
    rows = checker.evaluate(GEN.parse(code), {'bodies': list(shape.box.values())}, shape.faces, shape.edges, shape.threads).rows
    return [r[1] for r in rows if r[0] is False or r[0] == CONFLICT]


class Printed(unittest.TestCase):
    def test_every_letter_as_typed_from_the_page(self):
        for typ, ms in SOLD.items():
            self.assertEqual([int(s) for s in cat.sizes(typ)], ms, typ)
            for m in ms:
                self.assertEqual(GEN.parse(f'{typ}{m}').letters, expected(typ, m), (typ, m))

    def test_threads(self):
        self.assertEqual({m: GEN.parse(f'BMPJ{m}').thread for m in FINE}, {m: f'M{m}x{p}' for m, p in PITCH.items()})
        self.assertEqual({GEN.parse(c).thread for c in ('BSX8', 'BPK8', 'BPCF8', 'BNMN8')}, {'M8'})

    def test_loads_as_printed(self):
        for code, load in (('BMS3', '0.3 to 0.64 N'), ('BSM2', '0.7 to 1.4 N'), ('NBSM5', '2.9 to 9.8 N'), ('BSM5', '3.3 to 9.8 N'), ('NBSZ16', '29.4 to 98 N'),
                           ('NBSX12', '24.1 to 63.7 N'), ('NBSS8', '2.4 to 6.36 N'), ('BPRJ16', '26.1 to 88.2 N'), ('BNZN8', '15 to 30 N'), ('BSMN6', '0.2 to 5 N'),
                           ('BMSJ8', '12.7 to 39.2 N'), ('BPK4', '(1.1) to (3.7) N, printed in parentheses'),
                           ('NPCF10', '7 to 21 N at X = 0, 38 to 52 N at X = 2.7 mm; reference values')):
            self.assertEqual(GEN.parse(code).load, load)
            design = GEN.parse(code).design
            self.assertEqual(READERS[design].parse(code)[0]['properties']['load'], load)

    def test_short_type_loads(self):
        got = {int(r['M']): (float(r['load_min']), float(r['load_max'])) for r in cat.TABLES['short.csv'].values()}
        self.assertEqual(got, {3: (1.0, 2.0), 4: (1.1, 3.7), 5: (2.2, 5.9), 6: (4.6, 8.7), 8: (7.5, 11.9)})

    def test_drawing_labels(self):
        self.assertEqual(cat.DRAWING, {'nut_t': 1.9, 'front_nut_b': 2, 'rear_nut_b': 2.5, 'nut_pitch': .5})

    def test_type_tables(self):
        steel, plastic = '440C stainless steel', 'polyacetal'
        got = {k: (t['material'], t['ball'], t['spring'], t['surface'], t['temperature'], t['page']) for k, t in cat.TYPES.items()}
        body, spring = '304 stainless steel or equivalent', '631J1 stainless steel'
        want = {k: (body, steel, spring, 'none printed', '-30 to 260 C', '1748') for k in ('BMS', 'BSM', 'BSZF', 'BSX')}
        want.update({k: (body, plastic, spring, 'none printed', '-30 to 80 C', '1748') for k in ('NBSS', 'NBSM', 'NBSZ', 'NBSX')})
        want['BPRM'] = ('302HQ stainless steel', steel, spring, 'none printed', '-30 to 100 C', '1748')
        want['BPRJ'] = ('302HQ stainless steel', plastic, spring, 'none printed', '-30 to 80 C', '1748')
        for k, ball in (('BPCF', steel), ('NPCF', plastic)):
            want[k] = ('303 stainless steel', ball, '304 stainless steel', 'none printed', '-30 to 80 C', '1748')
        for k, ball in (('BS', steel), ('BN', 'polyacetal (white)')):
            want[k + 'MN'] = ('polyacetal (black)', ball, '304 stainless steel', 'none printed', '-30 to 80 C', '1749')
            want[k + 'ZN'] = ('nylon 66 (white)', ball, spring, 'none printed', '-30 to 80 C', '1749')
        for k in ('BMPJ', 'BMSJ'):
            want[k] = ('1045 carbon steel or equivalent', '52100 bearing steel', 'JIS SWP-B', 'black oxide', '-30 to 80 C', '1749')
        want['BPK'] = ('302HQ stainless steel', steel, '304 stainless steel WPB', 'none printed', '-30 to 240 C', '1749')
        self.assertEqual(got, want)

    def test_adjusting_range_follows_from_the_two_nuts(self):
        # the page: Xmax = l - 3.8, two nuts of 1.9
        for row in cat.TABLES['adjustable.csv'].values():
            self.assertAlmostEqual(float(row['x_max']), float(row['l']) - 2 * cat.DRAWING['nut_t'])

    def test_scaled_values_are_the_smallest_result_rounded_down(self):
        figure = {r['key']: float(r['value']) for r in csv.DictReader((GEN.dir / 'data/figure.csv').open())}
        down = lambda drawn, printed: math.floor(10 * min(figure[drawn] / figure[f'{drawn}_{k}'] * v for k, v in printed.items()) + 1e-9) / 10
        for m, (_, s, length, _) in RESIN.items():
            self.assertEqual(cat.SCALED[f'N{m}'], down('slot', {'S': s, 'L': length}), m)
        for m, (_, s, length, socket, _, _) in ROLLER.items():
            self.assertEqual(cat.SCALED[f'R{m}'], down('pilot', {'S': s, 'L': length, 'l': socket}), m)


class Geometry(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for code in VALID:
            self.assertEqual(failures(code, built(code)), [], code)

    def test_mirrored_parts_fail(self):
        for code in VALID:
            v = GEN.parse(code).letters
            for about in (v['L'], v['L'] - v['S'], 0):
                self.assertNotEqual(failures(code, built(code).mirrored(about)), [], (code, about))

    def test_swapped_letters_fail(self):
        pairs = {HEX: (('ball_d', 'ball_s'), ('socket_l', 'socket_b'), ('ball_s', 'socket_l'), ('ball_d', 'socket_b'), ('body_l', 'thread_d')),
                 SLOT: (('slot_w', 'ball_s'), ('body_l', 'thread_d'), ('ball_d', 'ball_s')),
                 NUTS: (('front_b', 'rear_b'), ('nut_c', 'nut_t'), ('ball_s', 'nut_c'), ('thread_l', 'nut_bore_d'), ('ball_d', 'nut_bore_d'))}
        tried = 0
        for code in ('BSX12', 'NBSM5', 'BPRM10', 'BMPJ5', 'BPK4', 'BSZN10', 'BPCF10', 'NPCF12'):
            design, values, _ = row_of(code)
            for a, b in pairs[design]:
                if values[a] == values[b]:
                    continue
                tried += 1
                try:
                    shape = built(code, lambda v: {a: v[b], b: v[a]})
                except (AssertionError, ValueError):
                    continue                             # the swapped solid cannot be made at all
                self.assertNotEqual(failures(code, shape), [], (code, a, b))
        self.assertGreater(tried, 25)

    def test_every_printed_size_is_measured(self):
        """Each catalog parameter moved by 0.05 mm makes the check fail; the scaled and calculated ones are declared gaps."""
        free = {'pilot_l', 'slot_t', 'nut_bore_d'}
        for code in ('BSM2', 'NBSX16', 'BPRJ5', 'BMSJ8', 'BPK3', 'BNZN6', 'BPCF8'):
            _, values, off = row_of(code)
            for name in values:
                if name in free or 'PilotHole' in off and name == 'pilot_d':
                    continue
                self.assertNotEqual(failures(code, built(code, lambda v: {name: v[name] + .05})), [], (code, name))

    def test_missing_features_fail(self):
        for code, feature in (('BPRM8', 'PilotHole'), ('BSX8', 'HexSocket'), ('BPCF8', 'RearNutHex'), ('BSZN6', 'Slot'), ('BSX8', 'ThreadM8'),
                              ('BPCF12', 'InnerM8'), ('BMPJ8', 'FineM8'), ('BPCF8', 'NutBore')):
            shape = None
            try:
                shape = built(code, off=[feature])
            except KeyError:
                continue                                 # the bore's thread has no wall
            self.assertNotEqual(failures(code, shape), [], (code, feature))

    def test_a_turned_slot_or_socket_fails(self):
        shape = built('BSZN8')
        for f in shape.faces['Plunger']:
            f['plane_normal'] = [f['plane_normal'][0], f['plane_normal'][2], f['plane_normal'][1]]
            f['centroid'] = [f['centroid'][0], f['centroid'][2], f['centroid'][1]]
        self.assertIn('slot walls at the end away from the ball', failures('BSZN8', shape))
        shape = built('BSX8')
        for f in shape.faces['Plunger']:
            f['plane_normal'] = [f['plane_normal'][0], f['plane_normal'][2], f['plane_normal'][1]]
            f['centroid'] = [f['centroid'][0], f['centroid'][2], f['centroid'][1]]
        self.assertIn('B, hex socket at the end away from the ball: walls 60 degrees apart, two of them left and right', failures('BSX8', shape))

    def test_curved_faces_are_not_flats(self):
        shape = built('BSX8')
        shape.faces['Plunger'].append({'surface_type': 'cylinder', 'plane_normal': [1, 0, 0], 'centroid': [7, 0, 0]})
        self.assertEqual(failures('BSX8', shape), [])

    def test_unprinted_sizes_are_gaps_never_passes(self):
        for code, names in (('BPRM10', {'length of the h hole'}), ('BSZN6', {'slot depth'}),
                            ('BPCF8', {'drill of the M2 thread, outside of the nuts', 'screwdriver slits'})):
            shape = built(code)
            rows = checker.evaluate(GEN.parse(code), {'bodies': list(shape.box.values())}, shape.faces, shape.edges, shape.threads).rows
            self.assertLessEqual(names, {r[1] for r in rows if r[0] == 'GAP'}, code)

    def test_every_drawn_part_left_out_is_named(self):
        # The roller figure draws a cup around the sub balls, with a small hole through its floor; the adjustable slits are on the
        # tip by the page's note.
        text = ' '.join(tomllib.loads((GEN.dir / 'generator.toml').read_text())['guarantee']['not_guaranteed'])
        self.assertIn('cup that holds the sub balls', text)
        self.assertIn('note puts them on the tip', text)


class Recipes(unittest.TestCase):
    def test_threads_are_picked_on_a_wall_that_exists(self):
        """Each thread is added with all sizes of a row of its own M; its point lies on the wall, `from` beyond the part, all plain numbers."""
        for design, steps in RECIPES.items():
            names = [c['params']['name'] for c in steps if c['command'] == 'parameters.add' and c['params']['unit'] == 'mm']
            current, seen = {}, 0
            for c in steps:
                p = c['params']
                if c['command'] == 'parameters.change':
                    self.assertEqual(sorted(p['changes']), sorted(names), design)
                    current = {k: float(v) for k, v in p['changes'].items()}
                if c['command'] != 'solid.thread':
                    continue
                seen += 1
                point, start = p['faces'][0]['point'], p['from']
                self.assertTrue(all(isinstance(v, (int, float)) for v in point + start), p['name'])
                m = float(re.match(r'M(\d+)', p['designation'])[1])
                inner = p['name'].startswith('Inner')
                wall = current['nut_bore_d'] if inner else current['thread_d']
                low = current['body_l'] - (current['nut_c'] if inner else current['body_l'])
                self.assertEqual((2 * point[1], point[2]), (wall, 0), p['name'])
                self.assertTrue(low < point[0] < current['body_l'], p['name'])
                self.assertEqual(wall, m - .5 if inner else m)
                self.assertEqual(start, [1000 if inner else -1000, point[1], 0])
            self.assertEqual(seen, {HEX: 14, SLOT: 3, NUTS: 6}[design])
            last = [c for c in steps if c['command'] == 'parameters.change'][-1]['params']['changes']
            defaults = {c['params']['name']: c['params']['expression'] for c in steps if c['command'] == 'parameters.add'}
            self.assertEqual(last, {k: defaults[k] for k in names}, 'the defaults are set back')
            self.assertEqual(steps[-1]['command'], 'config.activate')

    def test_one_outside_thread_per_row(self):
        for code in VALID:
            part = GEN.parse(code)
            got = [t['designation'] for t in built(code).threads]
            inner = [f"M{part.letters['M2']:g}x0.5"] if part.design == NUTS else []
            self.assertEqual(got, [part.thread] + inner, code)

    def test_static(self):
        for design, steps in RECIPES.items():
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)
            self.assertEqual(recipe_units.check(steps)[0], [], design)
            names = [c['params']['name'] for c in steps if c['command'] == 'parameters.add']
            self.assertLessEqual(len(names), 64)
            self.assertNotIn('g', names)
            self.assertNotIn('Body', [c['params'].get('name') for c in steps] + [c['params'].get('body_name') for c in steps])

    def test_tables_follow_the_data(self):
        for design in RECIPES:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('NBSX16', 'BNMN10', 'NPCF12'):
            got = READERS[GEN.parse(code).design].parse(code)[0]['parameters']
            self.assertEqual(got['part_type'] + str(got['size_code']), code)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_codes_txt_is_every_offered_code(self):
        self.assertEqual([c.code for c in GEN.codes() if c.valid], [t + s for t in cat.TYPES for s in cat.sizes(t)])
        self.assertEqual(sorted(c.code for c in GEN.codes() if c.valid), sorted(VALID))
        self.assertEqual(len(VALID), 107)

    def test_every_size_of_every_type(self):
        for typ in SOLD:
            for m in range(0, 26):
                got, message = self.same(f'{typ}{m}')
                self.assertEqual(got is not None, m in SOLD[typ], (typ, m))
                if message:
                    self.assertIn(f'M{m} is not offered for {typ} (2019 US catalog p.174', message)

    def test_refusals_name_the_right_code(self):
        for code, words in (('NBSS3', 'did you mean BMS3?'), ('NBSM2', 'did you mean BSM2?'), ('NBSZ3', 'did you mean BSZF3?'),
                            ('NBSX3', 'did you mean BSX3?'), ('BMS2', 'did you mean BSM2?'), ('BSX2', 'did you mean BSZF2?'),
                            ('BSM7', 'did you mean BSM6?'), ('BPRM4', 'did you mean BPRM5?'), ('BPCF14', 'did you mean BPCF12?'),
                            ('BSM08', 'did you mean BSM8?'), ('NBSS3', 'prints a dash for the d and S of its plastic ball')):
            self.assertIn(words, self.same(code)[1])
            instead = re.search(r'did you mean (\w+)\?', self.same(code)[1])[1]
            self.assertEqual(self.same(instead), (instead, None))
        self.assertNotIn('did you mean', self.same('BPK20')[1])

    def test_codes_txt_states_the_reasons(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 25)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            theirs, ours = solidcraft(code), python(code)
            self.assertEqual(ours, (None, message), code)
            self.assertIn(theirs, [(None, message), (None, 'no template')], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1748)
        for _ in range(1500):
            code = rng.choice(list(SOLD)) + rng.choice(['', '', '', '-', ' ', '--']) + rng.choice(['2', '3', '08', '8', '10', '16', '160', '12345', '', '00'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code.lower(), code[:at] + code[at + 1:], code[:at] + rng.choice('-SNJ0.3') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs[1] == 'no template' or (theirs[1] or '').endswith(' ordering code'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a MISUMI ball plungers ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('BSX8', 'BPRM10', 'BPCF8', 'BSZN6', 'BMPJ5', 'BPK4'):
            self.assertEqual(registry.find(code).id, ID)


if __name__ == '__main__':
    unittest.main()
