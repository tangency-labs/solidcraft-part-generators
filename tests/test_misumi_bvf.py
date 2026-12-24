"""MISUMI bearing cover plates (p.1058, p.1059): printed values, both code readers, the recipes, the check and the codes.

The recipes are evaluated offline: round solids along X, boxes and points on their surfaces, with no CAD kernel and nothing from src/check.py.
"""
import copy
import itertools
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_units, registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.bvf.bearing-cover')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGN = {family: 'bvf-' + family.replace('_', '-') for family in cat.FAMILIES}
E = 1e-3
ANGLES = [math.radians(a) for a in (10, 75, 134, 190, 250, 316)]        # two of them reach the round corners of the square flanges
AROUND = [math.radians(11.25 + 22.5 * k) for k in range(16)]


def codes(valid=True):
    return [c.code for c in GEN.codes() if c.valid == valid]


def python(code):
    try:
        return GEN.parse(code), None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return ((design, READERS[design].parse(code)[0]), None) if design else (None, message)


def steps_of(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def number(text, values):
    return float(eval(str(text).replace(' mm', ''), {'__builtins__': {}}, {**values, 'sqrt': math.sqrt}))


class Turned:
    """A closed profile of (x, r) points turned around a line parallel to X; `fillet` rounds the corner (x, r, radius) of a blind hole."""

    def __init__(self, center, points, fillet=None):
        self.center, self.fillet = center, fillet
        self.sides = list(zip(points, points[1:] + points[:1]))

    def inside(self, p):
        x, r = p[0], math.hypot(p[1] - self.center[0], p[2] - self.center[1])
        if self.fillet:
            low, wall, radius = self.fillet
            if low < x < low + radius and wall - radius < r < wall:
                return math.hypot(x - low - radius, r - wall + radius) < radius
        here = False
        for (x1, r1), (x2, r2) in self.sides:
            if (r1 > r) != (r2 > r) and x < (x2 - x1) * (r - r1) / (r2 - r1) + x1:
                here = not here
        return here

    def at(self, x, r, t):
        return x, self.center[0] + r * math.cos(t), self.center[1] + r * math.sin(t)

    def patches(self):
        """(kind, extra, [(point, normal)]) of every side."""
        parts = [(k + .5) / 40 for k in range(40)]
        for side, ((x1, r1), (x2, r2)) in enumerate(self.sides):
            if max(r1, r2) < 1e-9:
                continue
            if abs(x1 - x2) < 1e-9:
                yield 'plane', None, [(self.at(x1, r1 + q * (r2 - r1), t), (1.0, 0.0, 0.0)) for q in parts for t in ANGLES]
                continue
            size = math.hypot(x2 - x1, r2 - r1)
            nx, nr = (r1 - r2) / size, (x2 - x1) / size
            kind = 'cylinder' if abs(r1 - r2) < 1e-9 else 'torus' if self.fillet and side == len(self.sides) - 1 else 'cone'
            if kind == 'torus':
                low, wall, radius = self.fillet
                s = math.sqrt(.5)
                points = [(self.at(low + radius * (1 - s), wall - radius * (1 - s), t), (-s, s * math.cos(t), s * math.sin(t))) for t in ANGLES]
            else:
                points = [(self.at(x1 + q * (x2 - x1), r1 + q * (r2 - r1), t), (nx, nr * math.cos(t), nr * math.sin(t))) for q in parts[::4] for t in ANGLES]
            yield kind, {'radius': r1, 'axis': [1.0, 0.0, 0.0], 'origin': [x1, *self.center]} if kind == 'cylinder' else None, points

    def rings(self, stations):
        """(x, r, tangent) of every circle that may be an edge."""
        out = {(x, r, False) for side in self.sides for x, r in side if r > 1e-9}
        for (x1, r1), (x2, r2) in self.sides:
            if abs(r1 - r2) < 1e-9 and r1 > 1e-9:
                out |= {(x, r1, False) for x in stations if min(x1, x2) - 1e-9 <= x <= max(x1, x2) + 1e-9}
        if self.fillet:
            low, wall, radius = self.fillet
            out |= {(low, wall - radius, True), (low + radius, wall, True)}
        return sorted(out)


class Box:
    def __init__(self, low, high):
        self.low, self.high = low, high

    def inside(self, p):
        return all(a < c < b for a, c, b in zip(self.low, p, self.high))

    def patches(self):
        grid = [(k + .5) / 9 for k in range(9)]
        for axis in range(3):
            others = [k for k in range(3) if k != axis]
            normal = tuple(float(k == axis) for k in range(3))
            for value in (self.low[axis], self.high[axis]):
                points = []
                for i, j in itertools.product(grid, grid):
                    p = [value] * 3
                    for k, q in zip(others, (i, j)):
                        p[k] = self.low[k] + q * (self.high[k] - self.low[k])
                    points.append((tuple(p), normal))
                yield 'plane', None, points

    def rings(self, _):
        return []


class Model:
    """The solids a recipe makes for one configuration row and the reader's parameters: {body: [(cut, shape)]}."""

    def __init__(self, design, row, given=None, steps=None):
        steps = steps or steps_of(design)
        v = {c['params']['name']: c['params']['expression'] for c in steps if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
        v.update({k.removeprefix('param:'): x for k, x in
                  next(c['params'] for c in steps if c['command'] == 'config.row' and c['params']['name'] == row)['values'].items()})
        v.update({k: x for k, x in (given or {}).items() if k != 'part_type'})
        self.values = v = {k: float(x) for k, x in v.items()}
        off = {}
        for rule in next((c['params']['rules'] for c in steps if c['command'] == 'config.rule'), []):
            condition, negated = rule['condition'], rule['condition']['type'] == 'not'
            condition = condition['condition'] if negated else condition
            if (v[condition['parameter']] == float(condition['expression'])) != negated:
                off[rule['effect']['feature']] = rule['effect']['value']
        self.bodies, sketch, n = {}, None, lambda t: number(t, v)
        for command in steps:
            kind, p = command['command'], command['params']
            if kind == 'sketch.create':
                assert p['plane'] == 'XY'
                sketch = {'points': [], 'arc': None}
            elif kind == 'sketch.line':
                sketch['points'] = [tuple(n(c) for c in q) for q in p['points']]
            elif kind == 'sketch.arc.three_point':
                sketch['arc'] = tuple(n(c) for c in p['through'])
            if not kind.startswith('solid.') or off.get(p['name']):
                continue
            if kind == 'solid.cylinder':
                h, r, (x, y, z) = n(p['height']), n(p['diameter']) / 2, (n(c) for c in p['base'])
                assert h > 0 and r > 0 and p['axis'] == 'X', p['name']
                shape = Turned((y, z), [(x, 0), (x + h, 0), (x + h, r), (x, r)])
            elif kind == 'solid.box':
                low, size = [n(c) for c in p['corner']], [n(p[k]) for k in ('length', 'width', 'height')]
                assert min(size) > 0, p['name']
                shape = Box(low, [a + b for a, b in zip(low, size)])
            else:
                assert kind == 'solid.revolve' and p['axis'] == 'X', kind
                shape = Turned((0, 0), sketch['points'], self.fillet(sketch))
            body = p['body_name'] if p['operation'] == 'new' else p['targets'][0]
            self.bodies.setdefault(body, []).append((p['operation'] == 'cut', shape))

    @staticmethod
    def fillet(sketch):
        if not sketch['arc']:
            return None
        (x1, wall), (low, foot) = sketch['points'][0], sketch['points'][-1]
        radius = x1 - low
        assert math.isclose(radius, wall - foot) and math.isclose(math.dist(sketch['arc'], (x1, foot)), radius), 'the arc is not a quarter circle'
        return low, wall, radius

    def inside(self, body, p):
        here = False
        for cut, shape in self.bodies[body]:
            if here == cut and shape.inside(p):
                here = not cut
        return here

    def surface(self, body, p, n):
        """1 when the body ends at p looking along n, -1 when it begins there, 0 when p is not on its surface."""
        ahead, behind = (self.inside(body, tuple(a + s * E / 10 * b for a, b in zip(p, n))) for s in (1, -1))
        return behind - ahead

    def is_edge(self, body, shape, x, r, tangent):
        for t in ANGLES:
            seen = [self.inside(body, shape.at(x + E * math.cos(a), r + E * math.sin(a), t)) for a in AROUND]
            turns = sum(a != b for a, b in zip(seen, seen[1:] + seen[:1]))
            if turns and (tangent or sum(seen) != 8 or turns > 2):
                return True
        return False

    def reply(self):
        """(measurement, faces, edges) as SolidCraft would answer, for what the check reads."""
        measured, faces, edges = [], {}, {}
        for body, steps in self.bodies.items():
            faces[body], edges[body], along = [], [], []
            stations = {x for _, shape in steps if isinstance(shape, Turned) for side in shape.sides for x, _ in side}
            for _, shape in steps:
                for kind, cylinder, points in shape.patches():
                    found = [(p, n, self.surface(body, p, n)) for p, n in points]
                    for side in (1, -1):
                        on = [p for p, _, s in found if s == side]
                        if not on or kind != 'plane' and side == 1 and any(s == -1 for *_, s in found):
                            continue
                        face = {'surface_type': kind, 'centroid': [sum(c) / len(on) for c in zip(*on)]}
                        if kind == 'plane':
                            face['plane_normal'] = [side * c for c in points[0][1]]
                            along += [p[0] for p in on if abs(points[0][1][0]) == 1]
                        if cylinder:
                            face['cylinder'] = cylinder
                        faces[body].append(face)
                for x, r, tangent in shape.rings(stations):
                    if self.is_edge(body, shape, x, r, tangent):
                        p, q = shape.at(x, r, .35), shape.at(x, r, .35 + math.pi)
                        edges[body].append({'start': list(p), 'mid': list(q), 'end': list(p)})
            measured.append({'name': body, 'closed': True, 'bbox': {'min': [min(along), 0, 0], 'max': [max(along), 0, 0]}})
        return {'bodies': measured}, faces, edges


def failures(part, reply):
    return [r[1] for r in checker.evaluate(part, *reply).rows if r[0] is False]


REPLIES = {}


def reply_of(code):
    (design, reply), _ = solidcraft(code)
    given = {k: x for k, x in reply['parameters'].items() if k != 'part_type'}      # types that differ only in material share a solid
    key = design, reply['configuration'], tuple(sorted(given.items()))
    if key not in REPLIES:
        REPLIES[key] = Model(design, reply['configuration'], given).reply()
    return REPLIES[key]


ONE_EACH = ('BVFCC10', 'BVFPC15', 'BVFPC30', 'BVFCM10', 'BVFCM10-FC3-NC', 'BVFCS64-FC7-MXC', 'BVFS21', 'BVICM4-MXC-NC', 'BVICA40', 'BVISA56-FC5')


class Printed(unittest.TestCase):
    def test_values_typed_again_from_the_page(self):
        names = 'pilot_d flange_d recess_d flange_t pitch_d bore_d cbore_d hole_d cbore_t seat_d lip_d seat_t groove_in groove_out gasket_out'.split()
        for key, want in {'10': [26, 41, 23, 6, 33, 16, 6.5, 3.5, 3.1, 25, 17, 4, 26, 38.5, 38], '15': [32, 48, 28, 6, 40, 21, 6.5, 3.5, 3.1, 32, 22, 5, 34, 45.5, 45],
                          '20': [42, 58, 36, 7, 48, 26, 8, 4.5, 4.1, 35, 27, 6, 42, 54.5, 54], '30': [55, 78, 48, 8, 64, 41, 9.5, 5.5, 5.1, 50, 42, 6.5, 55, 74.5, 74]}.items():
            self.assertEqual([cat.COVER[key][n] for n in names], want, key)
        names = 'flange_d pitch_d flat_w flange_t hole_d cbore_d pilot_d pilot_h'.split()
        for key, want in {'6': [26, 16, 21, 5, 3.5, 6.5, 8, 1.5], '8': [29, 19, 23, 5, 3.5, 6.5, 10, 2], '10': [35, 24, 28, 6, 4.5, 8, 13, 2], '21': [46, 35, 36, 6, 4.5, 8, 26, 2],
                          '23': [51, 38, 41, 7, 5.5, 9.5, 28, 2], '32': [63, 50, 48, 7, 5.5, 9.5, 37, 2], '40': [70, 57, 54, 7, 5.5, 9.5, 47, 2],
                          '46': [89, 75, 68, 8, 6.5, 11, 52, 2], '64': [107, 93, 81, 8, 6.5, 11, 68, 2]}.items():
            self.assertEqual([cat.PLATE[key][n] for n in names], want, key)

    def test_what_is_drawn_fits_in_the_plate(self):
        for v in cat.STANDARD_ROWS + cat.SEALED_ROWS:
            with self.subTest(row=v['row_name']):
                self.assertLess(v['pitch_d'] + v['cbore_d'], v['flange_d'])
                self.assertGreater(v['pitch_d'] - v['cbore_d'], v['seat_d'])
                self.assertLess(v['groove_out'], v['flange_d'])
                self.assertGreaterEqual(v['groove_in'], v['pilot_d'])
                self.assertGreater(v['flange_t'] + v['pilot_h'] - v['recess_t'], v['seat_t'])
                self.assertGreater(v['flange_t'] - v['groove_t'], v['cbore_t'])
        for v in cat.FLAT_SQUARE_ROWS:
            with self.subTest(row=v['row_name']):
                c = v['chamfer_c']
                self.assertLess(v['pitch_d'] + v['cbore_d'], v['flange_d'] - 2 * c)
                self.assertLess(v['pitch_d'] / math.sqrt(2) + v['cbore_d'], v['flat_w'])
                self.assertGreater(v['pitch_d'] - v['hole_d'], v['pilot_d'])
                self.assertGreater(v['pilot_d'] - 2 * c, v['bore_high'])
                self.assertGreater(v['pitch_d'] / 2, v['cbore_d'], 'six counterbores stand side by side')

    def test_v_is_drawn_at_the_middle_of_its_limits(self):
        self.assertEqual([cat.ROWS['flat_round'][k]['bore_d'] for k in ('4', '25', '64')], [4.2, 25.2, 64.2])

    def test_the_depths_fc_follow_from_t(self):
        self.assertEqual({k: cat.fc_values(cat.PLATE[k]) for k in ('8', '21', '40', '64')},
                         {'8': ['3', '4'], '21': ['3', '4', '5'], '40': ['3', '4', '5', '6'], '64': ['3', '4', '5', '6', '7']})

    def test_what_is_not_modeled_is_declared(self):
        text = ' '.join(GEN.manifest['guarantee']['not_guaranteed'])
        for word in ('oil seal', 'screws', 'gasket', 'max R0.5', 'flats', 'V + 0.2', 'h7'):
            self.assertIn(word, text)


class Readers(unittest.TestCase):
    def offered(self):
        for typ, t in cat.TYPES.items():
            for size, row in cat.sizes(t['design']).items():
                depths = [''] if t['design'] in cat.COVERS else [''] + ['-FC' + n for n in cat.fc_values(row)]
                for depth, six, plain in itertools.product(depths, ('', '-MXC'), ('', '-NC')):
                    if t['design'] in cat.COVERS and (six or plain) or six and t['square']:
                        continue
                    yield typ + size + depth + six + plain

    def test_every_code_of_the_page_is_accepted_by_both_readers(self):
        offered = list(self.offered())
        self.assertEqual(len([c for c in offered if '-' not in c]), 42 + 9 * 23)
        for code in offered:
            part, got = python(code)[0], solidcraft(code)[0]
            self.assertEqual((got[0], got[1]['configuration'], got[1]['properties']['part_number'], part.code), (DESIGN[part.family], part.row, code, code))
            given = got[1]['parameters']
            if part.page == '1059':
                self.assertEqual((given['blind'], given['bores'], given.get('six', 0)), (int(bool(part.fc)), 0 if part.plain else part.holes, int(part.holes == 6)))
                self.assertEqual(given['fc'], part.fc or 3)
        self.assertLessEqual(set(codes()), set(offered))

    def test_every_row_type_and_alteration_has_a_code_in_codes_txt(self):
        parts = [python(c)[0] for c in codes()]
        self.assertEqual({(p.family, p.row) for p in parts}, {(f, k) for f, rows in cat.ROWS.items() for k in rows})
        self.assertEqual({p.part_type for p in parts}, set(cat.TYPES))
        for family in ('flat_round', 'pilot_round', 'flat_square', 'pilot_square'):
            mine = [p for p in parts if p.family == family]
            self.assertTrue(any(p.fc for p in mine) and any(p.plain for p in mine) and (any(p.holes == 6 for p in mine) or 'square' in family), family)

    def test_both_readers_give_the_same_verdict_and_message(self):
        accepted = set()
        ends = ('', '-FC2', '-FC3', '-FC03', '-FC5', '-FC6', '-FC8', '-FC10', '-MXC', '-NC', '-FC3-MXC', '-FC3-NC', '-MXC-NC', '-FC3-MXC-NC', '-FC9-MXC', '-NC-FC3', '-MXC-FC3',
                'NC', 'FC3', 'FC3NC', '-NC-NC', '-FC', '-KC', '-FC3-FC4', '-FC123', '-4')
        for typ in cat.TYPES:
            for code in [typ + s + e for s in ('7', '10', '010', '30', '64', '1000') for e in ends]:
                part, message = python(code)
                got, other = solidcraft(code)
                self.assertNotEqual(other, 'no template', code)
                self.assertEqual(message, other, code)
                if part:
                    self.assertEqual((got[0], got[1]['configuration']), (DESIGN[part.family], part.row))
                    accepted.add(code)
        offered = set(self.offered())
        self.assertLessEqual(accepted, offered)
        self.assertTrue({'BVFCM10-FC3-NC', 'BVICA64-MXC-NC', 'BVFPCS30', 'BVFS30-FC6'} <= accepted)

    def test_a_refusal_says_why_and_names_the_right_code(self):
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                code, reason = line[1:].split('  # ')
                self.assertEqual((python(code), solidcraft(code)), ((None, reason), (None, reason)))
        for code, words in (('BVFSM10-MXC', 'did you mean BVFCM10-MXC?'), ('BVISA10-FC3-MXC', 'did you mean BVICA10-FC3-MXC?'), ('BVFS10-MXC', 'round flange types only'),
                            ('BVFCM10-FC6', 'offered: 3, 4, 5'), ('BVFCM10-FC2', 'offered: 3, 4, 5'), ('BVFCM7', 'V 7 is not offered'), ('BVFCC8', 'offered: 10, 12, 15'),
                            ('BVFCC10-NC', 'types of p.1059 only'), ('BVFCM10-NC-FC3', 'did you mean BVFCM10-FC3-NC?'), ('BVFCM10FC3', 'did you mean BVFCM10-FC3?')):
            for read in (python, solidcraft):
                self.assertIn(words, read(code)[1])

    def test_spelling_as_solidcraft_reads_it(self):
        for loose, code in (('bvfcc10', 'BVFCC10'), ('BVFPC-20', 'BVFPC20'), ('bvfcm10-fc3-nc', 'BVFCM10-FC3-NC'), ('bvica 64-mxc', 'BVICA64-MXC')):
            self.assertEqual(python(loose)[0].code, code)
            self.assertEqual(solidcraft(loose)[0][1]['properties']['part_number'], code)

    def test_types_the_page_prints_as_a_dash_are_no_codes(self):
        for code in ('BVFC10', 'BVFCA10', 'BVIC10', 'BVICS10', 'BVFSA10', 'BVFSS10', 'BVISS10', 'BVFCCA10', 'BVF10', 'BVFCM'):
            self.assertIsNone(python(code)[0], code)
            self.assertIsNone(solidcraft(code)[0], code)

    def test_a_held_part_gives_its_fields_back(self):
        for code in codes():
            design, reply = solidcraft(code)[0]
            f = READERS[design].call('fields', reply['configuration'], {**reply['parameters']})
            back = f['part_type'] + f['size'] + (f'-FC{f["fc"]}' if f.get('fc') else '') + ('-MXC' if f.get('mxc') else '') + ('-NC' if f.get('nc') else '')
            self.assertEqual(back, code)


class Geometry(unittest.TestCase):
    def test_every_code_builds_and_passes_the_check(self):
        for code in codes():
            self.assertEqual(failures(python(code)[0], reply_of(code)), [], code)

    def test_the_check_fails_for_the_mirror_image(self):
        for code in ONE_EACH:
            part = python(code)[0]
            measured, faces, edges = copy.deepcopy(reply_of(code))
            turn = lambda p: [part.overall - p[0], *p[1:]]
            for f in itertools.chain(*faces.values()):
                f['centroid'] = turn(f['centroid'])
                if 'plane_normal' in f:
                    f['plane_normal'] = [-f['plane_normal'][0], *f['plane_normal'][1:]]
                if 'cylinder' in f:
                    f['cylinder'] = {**f['cylinder'], 'origin': turn(f['cylinder']['origin'])}
            for e in itertools.chain(*edges.values()):
                e.update({k: turn(p) for k, p in e.items()})
            if part.plain and not part.fc and not part.pilot:
                continue                            # a flat cover with plain through holes is its own mirror image
            self.assertNotEqual(failures(part, (measured, faces, edges)), [], code)

    def test_counterbores_and_pilot_stand_on_opposite_sides(self):
        model = Model('bvf-pilot-round', '10')
        c = 24 * math.sqrt(2) / 4
        self.assertFalse(model.inside('Main', (1, c + 3, c)), 'counterbore at the outer face')
        self.assertTrue(model.inside('Main', (5, c + 3, c)))
        self.assertTrue(model.inside('Main', (7, 6, 0)), 'pilot toward the bearing')
        self.assertFalse(model.inside('Main', (7, 7, 0)))

    def test_the_blind_hole_opens_toward_the_bearing(self):
        for design, end in (('bvf-flat-square', 6), ('bvf-pilot-square', 8)):
            model = Model(design, '10', {'blind': 1, 'fc': 3, 'bores': 4})
            self.assertTrue(model.inside('Main', (.5, 0, 0)))
            self.assertTrue(model.inside('Main', (end - 3.1, 0, 0)))
            self.assertFalse(model.inside('Main', (end - 2.9, 0, 0)))
            self.assertTrue(model.inside('Main', (end - 2.9, 5.05, 0)), 'R0.5')
            self.assertFalse(model.inside('Main', (end - 2.4, 5.05, 0)))

    def test_mounting_holes_of_each_drawing(self):
        for code, angles in (('BVFCC10', (0, 90, 180, 270)), ('BVFCM10', (45, 135, 225, 315)), ('BVFCM10-MXC', (30, 90, 150, 210, 270, 330)), ('BVFS10', (45, 135, 225, 315))):
            part = python(code)[0]
            got = sorted(round(math.degrees(math.atan2(c['origin'][2], c['origin'][1])) % 360, 6) for f in reply_of(code)[1]['Main'] if (c := f.get('cylinder'))
                         and abs(2 * c['radius'] - part.values['hole_d']) < 1e-9)
            self.assertEqual(got, list(angles), code)

    def test_the_gasket_lies_in_its_groove(self):
        model = Model('bvf-sealed', '15')
        self.assertFalse(model.inside('Main', (5.5, 18, 0)))
        self.assertTrue(model.inside('Gasket', (5.5, 22.2 * math.cos(.8), 22.2 * math.sin(.8))))
        self.assertTrue(model.inside('Main', (5.5, 16.5, 0)), 'the rim between pilot and groove')
        self.assertEqual({b['name'] for b in reply_of('BVFPC15')[0]['bodies']}, {'Main', 'Gasket'})
        for code in codes():
            self.assertEqual({b['name'] for b in reply_of(code)[0]['bodies']}, set(python(code)[0].bodies), code)

    def test_the_check_fails_for_swapped_letters(self):
        pairs = {'BVFCC10': 'flange_d pilot_d,recess_d bore_d,cbore_d hole_d,web_t cbore_t,pilot_h web_t,flange_t web_t,pitch_d pilot_d',
                 'BVFPC30': 'seat_d lip_d,seat_d recess_d,groove_in groove_out,groove_out gasket_out,recess_t groove_t,seat_t cbore_t,groove_t gasket_t,pilot_h recess_t,flange_t seat_t,cbore_d hole_d',
                 'BVFCM10': 'hole_d cbore_d,flange_d pitch_d,flange_t hole_d', 'BVFS21': 'flange_d flat_w,flat_w pitch_d,hole_d cbore_d',
                 'BVICA40': 'pilot_d pitch_d,pilot_h flange_t,hole_d cbore_d,flange_d pitch_d', 'BVISA56-FC5': 'flat_w flange_d,flat_w pilot_d,pilot_h flange_t,hole_d cbore_d'}
        for code, listed in pairs.items():
            for a, b in (p.split() for p in listed.split(',')):
                part = python(code)[0]
                self.assertNotEqual(part.values[a], part.values[b], (code, a, b))
                part.values = {**part.values, a: part.values[b], b: part.values[a]}
                self.assertNotEqual(failures(part, reply_of(code)), [], (code, a, b))

    def test_the_check_fails_when_a_recipe_value_is_off(self):
        # every printed size moved by 0.12 mm in the recipe; the V hole has limits 0.2 mm apart, so that takes it out of them too
        for code in ONE_EACH:
            (design, reply), part = solidcraft(code)[0], python(code)[0]
            steps = steps_of(design)
            at = next(i for i, c in enumerate(steps) if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
            for name in steps[at]['params']['values']:
                key = name.removeprefix('param:')
                if key == 'corner_r' and not part.fc or key in ('cbore_d', 'cbore_t') and part.plain:
                    continue
                changed = copy.deepcopy(steps)
                values = changed[at]['params']['values']
                values[name] = str(float(values[name]) - .12)
                self.assertNotEqual(failures(part, Model(design, reply['configuration'], reply['parameters'], changed).reply()), [], (code, key))

    def test_the_check_tells_the_alterations_apart(self):
        for a, b in itertools.permutations(('BVFCM10', 'BVFCM10-FC3', 'BVFCM10-FC4', 'BVFCM10-MXC', 'BVFCM10-NC', 'BVFCM10-FC3-NC'), 2):
            self.assertNotEqual(failures(python(a)[0], reply_of(b)), [], (a, b))
        for a, b in (('BVFCM10', 'BVFS10'), ('BVFS10', 'BVFSM11'), ('BVFCM10', 'BVICM10'), ('BVICM10', 'BVICM11'), ('BVFCC10', 'BVFPC10'), ('BVICM10', 'BVISM10')):
            for one, other in ((a, b), (b, a)):
                self.assertNotEqual(failures(python(one)[0], reply_of(other)), [], (one, other))

    def test_recipes_pass_the_static_checks(self):
        for design in DESIGN.values():
            steps = steps_of(design)
            self.assertEqual(recipe_units.check(steps)[0], [], design)
            names = [c['params']['name'] for c in steps if c['command'] == 'parameters.add']
            self.assertLessEqual(len(names), 64)
            self.assertNotIn('g', names)
            rows = {c['params']['name']: c['params']['values'] for c in steps if c['command'] == 'config.row'}
            self.assertEqual(steps[-1], {'command': 'config.activate', 'params': {'row': '10'}})
            start = {c['params']['name']: c['params']['expression'] for c in steps if c['command'] == 'parameters.add'}
            self.assertEqual({k: start[k.removeprefix('param:')] for k in rows['10']}, rows['10'], 'the recipe is built on the row it ends on')


if __name__ == '__main__':
    unittest.main()
