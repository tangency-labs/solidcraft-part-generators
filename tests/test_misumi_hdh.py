"""MISUMI cast bearing units (HDH, HDF, HDHCP, HDMC, HDTKP): the printed values, the check, the recipes and the two code readers."""
import copy
import csv
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from runtime.check import GAP
from tests.shape_revision import number
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.hdh.bearing-unit')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
SIZES = [12, 15, 17, 20, 25, 30, 35, 40, 45, 50]
TYPES = {'HDH': SIZES, 'HDF': SIZES, 'HDHCP': SIZES[:6], 'HDMC': SIZES, 'HDTKP': SIZES}
DESIGN = {'HDH': 'diamond', 'HDHCP': 'diamond', 'HDF': 'square', 'HDMC': 'pilot', 'HDTKP': 'take-up'}

# Typed from 2019 US p.1052 and p.1053, one line per size, apart from data/.
PRINTED = {
    'HDH20': dict(flange_f=113, pitch_f1=90, width_w=60, flange_t=12, depth_a=33.3, depth_a1=25.5, center_z=15, hole_d=12, ring_b=31, ring_s=12.7),
    'HDH45': dict(flange_f=188, pitch_f1=148, width_w=108, flange_t=18, depth_a=52.2, depth_a1=38, center_z=22, hole_d=19, ring_b=49.2, ring_s=19),
    'HDF35': dict(side_l=117, pitch_l1=92, flange_t=16, depth_a=44.4, depth_a1=34, center_z=19, hole_d1=14, ring_b=42.9, ring_s=17.5),
    'HDHCP25': dict(flange_f=95, pitch_f1=76, width_w=69, flange_t=11, depth_a=30.5, depth_a1=20, center_z=11, hole_d=10, ring_b=27, ring_s=7.5),
    'HDMC40': dict(flange_f=145, pitch_p=84.8, pcd=120, flange_t=9, depth_a=41.2, depth_a1=26, center_z=11, pilot_j=10, pilot_e=100, hole_d=14, ring_b=49.2, ring_s=19),
    'HDTKP35': dict(height_h1=102, groove_h2=89, lug_h3=64, window_h4=37, length_l=129, length_l1=78, boss_a=37, depth_a1=30, groove_a2=12,
                    window_w1=16, wall_w2=13, guide_z=64, hole_d=22, ring_b=42.9, ring_s=17.5),
}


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


def commands(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def largest(typ, d):
    """The part with the largest bore of all sizes of the type with the same printed housing and bearing."""
    housing = lambda part: {k: v for k, v in vars(part).items() if k not in ('key', 'd', 'code') and not k.startswith(('jis', 'mass'))}
    return max((p for p in (GEN.parse(f'{typ}{size}') for size in TYPES[typ]) if housing(p) == housing(GEN.parse(f'{typ}{d}'))), key=lambda p: p.d)


def row_of(typ, d):
    cmds = commands(DESIGN[typ])
    return cmds, next(c['params']['values'] for c in cmds if c['command'] == 'config.row' and c['params']['name'] == f'{typ}{d}')


def numbers(cmds, given=()):
    """Every parameter as a number: the values given (a configuration row), the rest from their own expressions, in the newest shape."""
    env = {k[6:]: float(v) for k, v in dict(given).items() if k.startswith('param:')}
    env['shape_revision'] = 2.0
    for c in cmds:
        if c['command'] == 'parameters.add' and c['params']['unit'] != 'text' and c['params']['name'] not in env:
            env[c['params']['name']] = number(c['params']['expression'], env)
    return env


def evaluated(typ, d):
    """The recipe's solid commands of one row in the newest shape, expressions worked out, suppressed features left out."""
    cmds, row = row_of(typ, d)
    env = numbers(cmds, row)

    def value(x):
        if isinstance(x, list):
            return [value(v) for v in x]
        if isinstance(x, str):
            return eval(x.replace(' mm', ''), {'__builtins__': {}, 'sqrt': math.sqrt}, env)
        return x
    out = {}
    for c in cmds:
        if c['command'] in ('solid.cylinder', 'solid.box', 'sketch.line') and not row.get('suppress:' + c['params'].get('name', ''), False):
            name = c['params'].get('name', 'FlangeOutline')
            out[name] = {k: value(v) if k in ('diameter', 'height', 'base', 'corner', 'length', 'width', 'points') else v
                         for k, v in c['params'].items()}
    return out


class Model:
    """What model.faces, model.edges and inspect.measure answer for a part with exactly the given printed values."""

    def __init__(self, typ, d, v):
        self.faces = {'Housing': [], 'Bearing': []}
        self.edges = []
        takeup = typ == 'HDTKP'
        center = 0 if takeup else v['center_z']
        m = GEN.parse(f'{typ}{d}').m
        low, high = center - v['ring_s'], center - v['ring_s'] + v['ring_b']
        self.cyl('Bearing', d / 2, (0, 0, 1), (0, 0, 0))
        self.cyl('Bearing', d, (0, 0, 1), (0, 0, 0))                       # the outside of the bearing, any diameter
        for radius, z in ((d / 2, low), (d / 2, high), (d, center - 5), (d, center + 5)):
            self.ring(radius, z)
        for axis in ((0, 1, 0), (.7071, .7071, 0)):
            self.cyl('Bearing', .42 * m, axis, (0, 0, high - 4))
        if takeup:
            back = v['length_l'] - v['length_l1']
            self.box = [(-back, v['length_l1']), (-v['height_h1'] / 2, v['height_h1'] / 2), (-v['boss_a'] / 2, v['boss_a'] / 2)]
            far = v['length_l1'] - v['wall_w2']
            window_x, groove_y = far - v['window_w1'] / 2, (v['height_h1'] + v['groove_h2']) / 4
            for s in (-1, 1):
                self.plane(1, s * v['groove_h2'] / 2, (0, 0, 0))                       # groove bottom
                self.plane(1, s * v['height_h1'] / 2, (0, 0, 8))                       # the guide beside the groove
                self.plane(1, s * v['lug_h3'] / 2, (v['guide_z'] / 2 + 5, 0, 0))
                self.plane(1, s * v['window_h4'] / 2, (window_x, 0, 0))
                self.plane(0, s * v['guide_z'] / 2, (0, s * (v['height_h1'] / 2 - 3), 0))
                self.plane(2, s * v['depth_a1'] / 2, (3, 3, 0))
                self.plane(2, s * v['groove_a2'] / 2, (0, groove_y, 0))
            self.plane(0, far, (0, 0, 0))
            self.plane(0, far - v['window_w1'], (0, 0, 0))
            self.cyl('Housing', v['boss_a'] / 2, (1, 0, 0), (0, 0, 0))
            self.cyl('Housing', v['hole_d'] / 2, (1, 0, 0), (0, 0, 0))
            return
        self.plane(2, v['flange_t'])
        self.plane(2, 0)
        if typ == 'HDF':
            half, p, hole = v['side_l'] / 2, v['pitch_l1'] / 2, v['hole_d1']
            self.box = [(-half, half), (-half, half), (0, v['depth_a1'])]
            places = [(x, y) for x in (-p, p) for y in (-p, p)]
        elif typ == 'HDMC':
            half, p, hole = v['flange_f'] / 2, v['pitch_p'] / 2, v['hole_d']
            self.box = [(-half, half), (-half, half), (-v['pilot_j'], v['depth_a1'])]
            places = [(x, y) for x in (-p, p) for y in (-p, p)]
            self.cyl('Housing', v['pilot_e'] / 2, (0, 0, 1), (0, 0, 0))
        else:
            half, p, hole = v['flange_f'] / 2, v['pitch_f1'] / 2, v['hole_d']
            self.box = [(-half, half), (-v['width_w'] / 2, v['width_w'] / 2), (0, v['depth_a1'])]
            places = [(-p, 0), (p, 0)]
        for x, y in places:
            self.cyl('Housing', hole / 2, (0, 0, 1), (x, y, 0))

    def cyl(self, body, radius, axis, origin):
        self.faces[body].append({'cylinder': {'radius': radius, 'axis': list(axis), 'origin': list(origin)}})

    def plane(self, axis, at, centroid=(1.0, 1.0, 1.0)):
        normal, centroid = [0, 0, 0], list(centroid)
        normal[axis], centroid[axis] = 1, at
        self.faces['Housing'].append({'plane_normal': normal, 'centroid': centroid})

    def ring(self, radius, z):
        self.edges.append({'start': [radius, 0, z], 'mid': [0, radius, z], 'end': [-radius, 0, z]})

    def mirrored(self, axis):
        other = copy.deepcopy(self)
        for faces in other.faces.values():
            for f in faces:
                for point in (f.get('centroid'), f.get('cylinder', {}).get('origin')):
                    if point:
                        point[axis] = -point[axis]
        for e in other.edges:
            for p in e.values():
                p[axis] = -p[axis]
        low, high = other.box[axis]
        other.box[axis] = (-high, -low)
        return other

    def failed(self, part):
        box = {'min': [s[0] for s in self.box], 'max': [s[1] for s in self.box]}
        measurement = {'bodies': [{'name': 'Housing', 'closed': True, 'bbox': box}, {'name': 'Bearing', 'closed': True, 'bbox': box}]}
        rows = checker.evaluate(part, measurement, self.faces, self.edges)
        return [r[1] for r in rows.rows if r[0] is not GAP and r[0] != GAP and not r[0]]


class Data(unittest.TestCase):
    def test_printed_rows(self):
        for code, values in PRINTED.items():
            part = GEN.parse(code)
            for name, value in values.items():
                with self.subTest(code=code, name=name):
                    self.assertEqual(getattr(part, name), value)

    def test_every_flanged_row_satisfies_a_equals_a2_plus_b_minus_s(self):
        for typ in ('HDH', 'HDF', 'HDHCP', 'HDMC'):
            for d in TYPES[typ]:
                p = GEN.parse(f'{typ}{d}')
                with self.subTest(code=p.code):
                    self.assertAlmostEqual(p.center_z + p.ring_b - p.ring_s, p.depth_a, 6)

    def test_scaled_values_are_the_smallest_scaling_rounded_down(self):
        data = GEN.dir / 'data'
        drawing = list(csv.DictReader(open(data / 'drawing.csv')))
        for row in csv.DictReader(open(data / 'scaled.csv')):
            typ, d = row['key'].rstrip('0123456789'), row['key'][-2:]
            # sizes with the same printed housing and bearing share the values of the largest bore (shape revision 2)
            part = largest(typ, int(d))
            d = part.d
            figure = [r for r in drawing if r['figure'] == typ]
            drawn = {r['name']: float(r['pixels']) for r in figure if r['kind'] == 'drawn'}

            def scaled(name, axis):
                return drawn[name] * min(float(d if r['name'] == 'D' else getattr(part, r['name'])) / float(r['pixels'])
                                         for r in figure if r['kind'] == 'printed' and axis in r['direction'])
            down = lambda v: math.floor(v * 10 + 1e-9) / 10
            with self.subTest(code=row['key']):
                self.assertEqual(float(row['insert_d']), down(scaled('insert_d', 'y')))
                self.assertAlmostEqual(float(row['collar_d']), int(d) + 2 * down(scaled('wall', 'y')), 6)
                self.assertEqual(float(row['screw_pos']), down(scaled('screw_pos', 'x')))
                self.assertEqual(float(row['insert_w']), min(down(scaled('insert_w', 'x')), round(2 * part.ring_s - .2, 1)))
                for name in ('boss_d', 'relief_d'):
                    if name in drawn:
                        self.assertEqual(float(row[name]), down(scaled(name, 'y')))


    def test_shaft_diameter_lengths_are_the_distance_between_their_extension_lines(self):
        # Read from the page's vector lines at 12 px per point (HDHCP: 11.9 pt, HDH: 13.8 pt, HDF: 12.4 pt).
        drawing = {r['key']: float(r['pixels']) for r in csv.DictReader(open(GEN.dir / 'data/drawing.csv'))}
        self.assertEqual([drawing[f'{t}-D'] for t in ('HDH', 'HDF', 'HDHCP')], [166, 149, 143])


class Readers(unittest.TestCase):
    def test_every_size_of_every_type_reads(self):
        for typ, sizes in TYPES.items():
            for d in sizes:
                code = f'{typ}{d}'
                with self.subTest(code=code):
                    self.assertEqual(python(code), (code, None))
                    self.assertEqual(solidcraft(code), (code, None))
                    self.assertEqual(READERS[DESIGN[typ]].parse(code)[0]['configuration'], code)

    def test_one_separator_and_any_case(self):
        for code in ('hdh20', 'HDH-20', 'HDH 20'):
            self.assertEqual(python(code), ('HDH20', None))
            self.assertEqual(solidcraft(code), ('HDH20', None))

    def test_refusals_name_the_reason_and_the_near_code(self):
        for code, words in (('HDH22', 'did you mean HDH20 or HDH25?'), ('HDH020', 'did you mean HDH20?'), ('HDF60', 'did you mean HDF50?'),
                            ('HDHCP35', 'did you mean HDHCP30?'), ('HDMC10', 'did you mean HDMC12?'), ('HDTKP55', 'did you mean HDTKP50?'),
                            ('HDH20-LTP', 'no alteration or suffix is printed for HDH (2019 US catalog p.1052); did you mean HDH20?'),
                            ('HDMC20X', 'did you mean HDMC20?'), ('HDHC20', 'is not a MISUMI cast bearing unit ordering code')):
            with self.subTest(code=code):
                accepted, message = python(code)
                self.assertIsNone(accepted)
                self.assertIn(words, message)
                self.assertEqual(solidcraft(code), (None, message))


class Recipes(unittest.TestCase):
    def test_each_design_has_one_row_per_size(self):
        for design in set(DESIGN.values()):
            names = [c['params']['name'] for c in commands(design) if c['command'] == 'config.row']
            self.assertEqual(names, [f'{t}{d}' for t in ('HDH', 'HDF', 'HDHCP', 'HDMC', 'HDTKP') if DESIGN[t] == design for d in TYPES[t]])
            self.assertLessEqual(sum(c['command'] == 'parameters.add' for c in commands(design)), 64)

    def test_two_set_screws_of_the_printed_size_on_the_collar_side(self):
        for typ, sizes in TYPES.items():
            for d in sizes:
                part, got = GEN.parse(f'{typ}{d}'), evaluated(typ, d)
                holes = [c for n, c in got.items() if n.startswith('ScrewHole')]
                center = 0 if typ == 'HDTKP' else part.center_z
                with self.subTest(code=part.code):
                    self.assertEqual(sorted(n for n in got if n.startswith('ScrewHole')),
                                     [f'ScrewHole{i}M{part.m:g}' for i in (1, 2)])
                    for hole in holes:
                        self.assertGreater(hole['base'][2] - part.m / 2, center)
                        self.assertLess(hole['base'][2] + part.m / 2, center - part.ring_s + part.ring_b)

    def test_the_rows_put_the_printed_features_where_the_letters_end(self):
        for code, v in PRINTED.items():
            typ, d = code.rstrip('0123456789'), int(code[-2:])
            got = evaluated(typ, d)
            ring = got['InnerRing']
            center = v.get('center_z', 0)
            with self.subTest(code=code):
                self.assertAlmostEqual(ring['base'][2], center - v['ring_s'])
                self.assertAlmostEqual(ring['height'], v['ring_b'])
                if typ in ('HDH', 'HDHCP'):
                    self.assertAlmostEqual(got['HoleRight']['base'][0], v['pitch_f1'] / 2)
                    self.assertAlmostEqual(got['EarRight']['base'][0] + got['EarRight']['diameter'] / 2, v['flange_f'] / 2)
                    self.assertAlmostEqual(got['HousingDrum']['diameter'], v['width_w'])
                    self.assertAlmostEqual(got['HousingDrum']['height'], v['depth_a1'])
                elif typ == 'HDF':
                    self.assertAlmostEqual(got['PlateAcross']['length'], v['side_l'])
                    self.assertAlmostEqual(got['HoleRightHigh']['base'][0], v['pitch_l1'] / 2)
                    self.assertAlmostEqual(got['HoleRightHigh']['diameter'], v['hole_d1'])
                elif typ == 'HDMC':
                    self.assertAlmostEqual(got['Pilot']['base'][2], -v['pilot_j'])
                    self.assertAlmostEqual(got['Pilot']['diameter'], v['pilot_e'])
                    self.assertAlmostEqual(got['HoleRightHigh']['base'][1], v['pitch_p'] / 2)
                else:
                    window = got['Window']
                    self.assertAlmostEqual(window['corner'][0] + window['length'], v['length_l1'] - v['wall_w2'])
                    self.assertAlmostEqual(window['length'], v['window_w1'])
                    self.assertAlmostEqual(got['Lug']['length'], v['length_l1'])
                    self.assertAlmostEqual(got['BodyRound']['diameter'], 2 * (v['length_l'] - v['length_l1']))
                    self.assertAlmostEqual(got['GrooveTop']['corner'][1], v['groove_h2'] / 2)

    def test_the_round_body_never_touches_the_guide_top_in_a_line(self):
        # HDTKP35 prints L - L1 = H1/2 = 51: the round back is trimmed 0.5 below the guide top, then the guides are joined.
        for d in SIZES:
            got, part = evaluated('HDTKP', d), GEN.parse(f'HDTKP{d}')
            reach = got['BodyRound']['diameter'] / 2
            if 'TrimTop' in got:
                reach = min(reach, got['TrimTop']['corner'][1])
                self.assertAlmostEqual(got['TrimBottom']['corner'][1] + got['TrimBottom']['width'], -got['TrimTop']['corner'][1])
            with self.subTest(code=part.code):
                self.assertGreaterEqual(abs(part.height_h1 / 2 - reach), .4)
                self.assertEqual('TrimTop' in got, d in (35, 50))

    def test_the_flange_outline_crosses_the_round_faces_it_joins(self):
        for typ in ('HDH', 'HDHCP'):
            for d in TYPES[typ]:
                got = evaluated(typ, d)
                (x1, y1), (x2, y2) = got['FlangeOutline']['points'][:2]
                length = math.hypot(x2 - x1, y2 - y1)
                for name, cx in (('HousingDrum', 0), ('EarRight', got['EarRight']['base'][0])):
                    distance = abs((x2 - x1) * -y1 - (cx - x1) * (y2 - y1)) / length
                    with self.subTest(code=f'{typ}{d}', face=name):
                        self.assertLess(distance, got[name]['diameter'] / 2 - .3)

    def test_the_square_corners_are_not_tangent_at_a_box_edge(self):
        for d in SIZES:
            got = evaluated('HDF', d)
            corner = got['CornerRightHigh']
            with self.subTest(code=f'HDF{d}'):
                for box, axis, side in (('PlateAcross', 1, 'width'), ('PlateUp', 0, 'length')):
                    self.assertGreaterEqual(corner['base'][axis] - (got[box]['corner'][axis] + got[box][side]), .9)

    def test_every_thread_keeps_the_wall_it_was_picked_on(self):
        # One hole per printed M1 at the same place: each smaller one is suppressed before the next is cut over it.
        for design in set(DESIGN.values()):
            cmds = commands(design)
            env = numbers(cmds)
            value = lambda x: eval(x.replace(' mm', ''), {'__builtins__': {}}, env) if isinstance(x, str) else x
            off, holes, threads = set(), {}, {}
            for c in cmds:
                p = c['params']
                if c['command'] == 'timeline.suppress' and p['suppressed']:
                    off.add(p['feature'])
                if c['command'] == 'solid.cylinder' and p['name'].startswith('ScrewHole'):
                    holes[p['name']] = p
                if c['command'] != 'solid.thread':
                    continue
                threads[p['name']] = hole = p['name'].replace('Thread', 'Hole')
                axis, base = holes[hole]['axis'], [value(v) for v in holes[hole]['base']]
                delta = [a - b for a, b in zip(p['faces'][0]['point'], base)]
                along = sum(a * b for a, b in zip(delta, axis))
                with self.subTest(design=design, thread=p['name']):
                    self.assertAlmostEqual(math.dist(delta, [along * a for a in axis]), holes[hole]['diameter'] / 2, 4)
                    over = [n for n, h in holes.items() if n not in off and h['axis'] == axis and h['diameter'] > holes[hole]['diameter']]
                    self.assertEqual(over, [])
            for thread, hole in threads.items():
                if thread in off:
                    continue
                with self.subTest(design=design, active=thread):
                    self.assertNotIn(hole, off)
                    self.assertEqual([n for n, h in holes.items() if n not in off and h['axis'] == holes[hole]['axis'] and n != hole], [])

    def test_the_hdhcp_cutouts_remove_material_at_the_defaults_and_in_every_row(self):
        cmds = commands('diamond')
        defaults = {c['params']['name']: c['params']['expression'] for c in cmds if c['command'] == 'parameters.add'}
        for code in [defaults['part_type'] + defaults['d_code']] + [f'HDHCP{d}' for d in SIZES[:6]]:
            got = evaluated('HDHCP', int(code[5:])) if code.startswith('HDHCP') else None
            with self.subTest(code=code):
                self.assertIsNotNone(got, 'the cutout cuts nothing at an HDH size: the design must rest at an HDHCP row')
                self.assertLess(abs(got['ReliefRight']['base'][0]) - got['ReliefRight']['diameter'] / 2,
                                got['HousingDrum']['diameter'] / 2 - .5)


class Check(unittest.TestCase):
    def test_the_printed_part_passes(self):
        for code, v in PRINTED.items():
            typ, d = code.rstrip('0123456789'), int(code[-2:])
            with self.subTest(code=code):
                self.assertEqual(Model(typ, d, v).failed(GEN.parse(code)), [])

    def test_swapped_letters_fail(self):
        swaps = {'HDH20': [('flange_f', 'pitch_f1'), ('depth_a1', 'flange_t'), ('center_z', 'ring_s'), ('ring_b', 'depth_a'), ('center_z', 'flange_t')],
                 'HDF35': [('side_l', 'pitch_l1'), ('depth_a1', 'center_z'), ('flange_t', 'hole_d1')],
                 'HDHCP25': [('width_w', 'pitch_f1'), ('depth_a1', 'flange_t'), ('ring_s', 'hole_d')],
                 'HDMC40': [('pilot_e', 'flange_f'), ('pilot_j', 'flange_t'), ('pitch_p', 'pcd'), ('depth_a1', 'depth_a')],
                 'HDTKP35': [('height_h1', 'groove_h2'), ('lug_h3', 'window_h4'), ('window_w1', 'wall_w2'), ('depth_a1', 'groove_a2'),
                             ('length_l1', 'guide_z'), ('boss_a', 'depth_a1')]}
        for code, pairs in swaps.items():
            typ, d = code.rstrip('0123456789'), int(code[-2:])
            for a, b in pairs:
                v = dict(PRINTED[code])
                v[a], v[b] = v[b], v[a]
                with self.subTest(code=code, swap=(a, b)):
                    self.assertTrue(Model(typ, d, v).failed(GEN.parse(code)))

    def test_the_mirror_image_fails(self):
        # Across the shaft axis direction every unit has a side (the collar); the take-up unit also has one along X (the lug).
        for code, v in PRINTED.items():
            typ, d = code.rstrip('0123456789'), int(code[-2:])
            for axis in (2, 0) if typ == 'HDTKP' else (2,):
                with self.subTest(code=code, axis=axis):
                    self.assertTrue(Model(typ, d, v).mirrored(axis).failed(GEN.parse(code)))

    def test_the_hole_circle_is_measured_on_the_part(self):
        model = Model('HDMC', 40, PRINTED['HDMC40'])
        for f in model.faces['Housing']:
            origin = f.get('cylinder', {}).get('origin')
            if origin and origin[0] and origin[1]:
                origin[0], origin[1] = 1.1 * origin[0], 1.1 * origin[1]
        self.assertIn('P.C.D. of the holes (printed to 1 mm)', model.failed(GEN.parse('HDMC40')))

    def test_set_screws_on_the_wrong_side_fail(self):
        model = Model('HDH', 20, PRINTED['HDH20'])
        for f in model.faces['Bearing'][-2:]:
            f['cylinder']['origin'][2] = 5
        self.assertIn('set screws on the collar side (+Z of the bearing center)', model.failed(GEN.parse('HDH20')))

    def test_appearance_is_never_counted(self):
        source = (GEN.dir / 'src/check.py').read_text()
        for name in ('scaled.csv', 'collar_d', 'insert_d', 'boss_d', 'relief_d', 'screw_pos'):
            self.assertNotIn(name, source)


if __name__ == '__main__':
    unittest.main()
