"""MISUMI post holders: the printed values, the check (exchanged letters, turned bore, screw from the other side), both recipes and their readers."""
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

ID = 'misumi.lcsa.post-holder'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = ['lcsa-along', 'lcsa-cross']
PLANES = {'XY': ([0, 0, 0], [1, 0, 0], [0, 1, 0]), 'YZ': ([0, 0, 0], [0, 1, 0], [0, 0, 1])}
# Typed from 2019 US p.2914: A, B, h, L, H, F, b, J, K, E, d, d1, Z, MA, W, Ra; LCSBN also b1 and Y.
LCSA = {'LCSA5-6': (33, 10, 10, 20.5, 6.5, 22, 5.5, 10, 5.8, 10, 3.5, 6.5, 3.5, 3, 1, 5), 'LCSA5-8': (36, 12, 12, 23, 7, 25, 5.5, 12, 5.8, 12, 3.5, 6.5, 3.5, 3, 1, 6),
        'LCSA5-10': (39, 16, 15, 28.5, 8.5, 28, 5.5, 12, 5.8, 16, 4.5, 8, 4.5, 4, 1.5, 8), 'LCSA6-8': (38, 12, 12, 23, 7, 25, 6.6, 8, 7.8, 12, 3.5, 6.5, 3.5, 3, 1, 6),
        'LCSA6-10': (42, 16, 15, 28.5, 8.5, 30, 6.6, 12, 7.8, 16, 4.5, 8, 4.5, 4, 1.5, 8), 'LCSA6-12': (44, 18, 15, 29, 9, 32, 6.6, 12, 7.8, 18, 4.5, 8, 4.5, 4, 1.5, 9)}
LCSBN = {'LCSBN5-6': (35, 10, 10, 20.5, 6.5, 22, 5.5, 10, 5.8, 10, 3.5, 6.5, 3.5, 3, 1, 6, 9, 3.5), 'LCSBN5-8': (37, 12, 12, 23, 7, 24, 5.5, 12, 5.8, 12, 3.5, 6.5, 3.5, 3, 1, 7, 9, 3.5),
         'LCSBN5-10': (41, 16, 15, 28.5, 8.5, 28, 5.5, 12, 5.8, 16, 4.5, 8, 4.5, 4, 1.5, 9, 9, 3.5), 'LCSBN6-8': (41, 12, 12, 23, 7, 26, 6.6, 8, 7.8, 12, 3.5, 6.5, 3.5, 3, 1, 7, 11, 4),
         'LCSBN6-10': (45, 16, 15, 28.5, 8.5, 30, 6.6, 12, 7.8, 16, 4.5, 8, 4.5, 4, 1.5, 9, 11, 4), 'LCSBN6-12': (47, 18, 15, 29, 9, 32, 6.6, 12, 7.8, 18, 4.5, 8, 4.5, 4, 1.5, 10, 11, 4)}
LETTERS = ('base_a', 'block_b', 'bore_h', 'length', 'screw_h', 'hole_f', 'hole_b', 'key_j', 'key_k', 'block_e', 'screw_d', 'screw_d1', 'screw_z', 'tap_m', 'slit_w', 'end_ra')
ALL = [*LCSA, *LCSBN]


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
    """The sketches and solids of the recipe with the row the reader gives for `code`, every number worked out."""
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    recipe, reply = commands(design), READERS[design].parse(code)[0]
    numbers = {c['params']['name']: float(c['params']['expression']) for c in recipe if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    row = next(c['params']['values'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    numbers.update({k[6:]: float(v) for k, v in row.items()})
    numbers.update(change or {})

    def at(v):
        if isinstance(v, list):
            return [at(x) for x in v]
        return float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)

    sketches, out = {}, {}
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
            current['pieces'] += [('line', a, b) for a, b in zip(points, points[1:])]
        elif name == 'sketch.arc.three_point':
            current['pieces'].append(('arc', at(p['start']), at(p['end']), at(p['through'])))
        elif name == 'solid.extrude':
            out[p['name']] = {'sketch': sketches[p['sketch']], 'length': at(p['distance']), 'cut': p['operation'] == 'cut'}
        elif name == 'solid.box':
            corner = at(p['corner'])
            out[p['name']] = {'low': corner, 'high': [a + at(p[k]) for a, k in zip(corner, ('length', 'width', 'height'))], 'cut': p['operation'] == 'cut'}
        elif name == 'solid.cylinder':
            out[p['name']] = {'base': at(p['base']), 'radius': at(p['diameter']) / 2, 'length': at(p['height']), 'axis': 'XYZ'.index(p['axis']), 'cut': True}
    return out, numbers


def plane(normal, centroid):
    return {'surface_type': 'plane', 'plane_normal': list(normal), 'centroid': list(centroid)}


def wall(radius, origin, axis, centroid):
    return {'surface_type': 'cylinder', 'centroid': list(centroid), 'cylinder': {'radius': radius, 'origin': list(origin), 'axis': list(axis)}}


def built(code, change=None):
    """inspect.measure and model.faces of that recipe: the flat and round walls of every solid, the floors of the counterbores."""
    parts, _ = solids(code, change)
    faces, points = [], []
    for name, p in parts.items():
        if 'sketch' in p:
            s, length = p['sketch'], p['length']
            space = lambda q, d: [s['origin'][i] + q[0] * s['u'][i] + q[1] * s['v'][i] + d * s['normal'][i] for i in range(3)]
            for kind, a, b, *through in s['pieces']:
                if kind == 'arc':
                    center, radius = circle(a, through[0], b)
                    faces.append(wall(radius, space(center, 0), s['normal'], space(through[0], length / 2)))
                    if not p['cut']:
                        points += [space(q, d) for q in (a, b, through[0]) for d in (0, length)]
                elif not p['cut']:
                    middle = space([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], length / 2)
                    faces.append(plane(cross([y - x for x, y in zip(space(a, 0), space(b, 0))], s['normal']), middle))
                    points += [space(q, d) for q in (a, b) for d in (0, length)]
            if not p['cut']:
                faces += [plane(s['normal'], space((0, 0), d)) for d in (0, length)]
        elif 'low' in p:
            middle = [(a + b) / 2 for a, b in zip(p['low'], p['high'])]
            for axis in (0, 1):
                if not p['cut'] or p['high'][axis] - p['low'][axis] < 2:                  # the slit has walls on its narrow sides only
                    faces += [plane([int(i == axis) for i in range(3)], [p[end][axis] if i == axis else v for i, v in enumerate(middle)]) for end in ('low', 'high')]
            if not p['cut']:
                points += [p['low'], p['high']]
                faces.append(plane((0, 0, 1), (0, 0, p['high'][2])))
        else:
            axis = p['axis']
            along = lambda d: [v + d if i == axis else v for i, v in enumerate(p['base'])]
            normal = [int(i == axis) for i in range(3)]
            faces.append(wall(p['radius'], p['base'], normal, along(p['length'] / 2)))
            if 'Counterbore' in name:
                faces.append(plane(normal, along(0)))
    faces.append(plane((0, 0, -1), (0, 0, 0)))                                            # the mounting face around the key
    low, high = [min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]
    return {'bodies': [{'closed': True, 'bbox': {'min': low, 'max': high}}]}, faces


def failed(code, measured=None):
    return [r[1] for r in checker.evaluate(GEN.parse(code), *(measured or built(code))).rows if label(r[0]) == 'FAIL']


def moved(code, where):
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
    def test_tables(self):
        self.assertEqual({k: tuple(h[n] for n in LETTERS) for k, h in cat.HOLDERS.items()}, {**LCSA, **{k: v[:16] for k, v in LCSBN.items()}})
        for key, h in cat.HOLDERS.items():
            self.assertEqual((h['cb_b1'], h['cb_y']), LCSBN[key][16:] if key in LCSBN else (None, None), key)
            self.assertEqual((h['base_t'], h['key_h'], h['edge_rb']), (6 if key in LCSBN else 5, 1, 1), key)
            self.assertEqual(f"{h['type']}-{h['bore_d']:g}", key)
            self.assertTrue(h['screw'].startswith(f"SCB{h['tap_m']:g}-"), key)

    def test_ends_of_the_base(self):
        """Ra is half of B + 2 on LCSBN and 1 mm less on LCSA."""
        for key, h in cat.HOLDERS.items():
            self.assertEqual(h['block_b'] / 2 + 1 - h['end_ra'], 0 if key in LCSBN else 1, key)
            self.assertEqual(h['block_b'], h['block_e'], key)

    def test_room_for_every_hole(self):
        for key, h in cat.HOLDERS.items():
            self.assertGreater(h['bore_h'] - h['bore_d'] / 2, h['base_t'], key)
            self.assertGreater(h['screw_h'], h['bore_d'] / 2 + h['screw_d'] / 2, key)
            floor = h['block_e'] / 2 - h['screw_z']                                     # the counterbore stays clear of the post bore
            self.assertGreater(h['screw_h'] - h['screw_d1'] / 2, math.sqrt((h['bore_d'] / 2) ** 2 - floor ** 2), key)
            self.assertGreater(h['hole_f'] / 2 - (h['cb_b1'] or h['hole_b']) / 2, h['block_e'] / 2, key)
            self.assertLess(h['screw_z'], h['block_e'] / 2 - h['slit_w'] / 2, key)


class Recipe(unittest.TestCase):
    def test_every_outline_is_closed(self):
        for code in ALL:
            for name, p in solids(code)[0].items():
                if 'sketch' in p:
                    pieces = p['sketch']['pieces']
                    for one, two in zip(pieces, pieces[1:] + pieces[:1]):
                        self.assertLess(math.dist(one[2], two[1]), 1e-9, (code, name))

    def test_cuts_end_outside(self):
        for code in ALL:
            parts, n = solids(code)
            for name, p in parts.items():
                if name.endswith(('MountHole', 'PostBore')):
                    size = n['base_t'] if 'Mount' in name else n['block_x' if code in LCSBN else 'block_y']
                    self.assertAlmostEqual(p['length'], size + 2, 9, (code, name))
            self.assertAlmostEqual(parts['Slit']['high'][2], n['length'] + 1, 9, code)
            self.assertAlmostEqual(parts['Slit']['low'][2], n['bore_h'], 9, code)

    def test_edge_rounds_are_tangent(self):
        for code in ALL:
            parts, n = solids(code)
            for name in ('RightEdgeRound', 'LeftEdgeRound', 'BackEdgeRound', 'FrontEdgeRound'):
                _, a, b, through = next(q for q in parts[name]['sketch']['pieces'] if q[0] == 'arc')
                center, radius = circle(a, through, b)
                self.assertAlmostEqual(radius, n['edge_rb'], 5, (code, name))
                self.assertTrue(any(abs(v - (n['length'] - n['edge_rb'])) < 1e-5 for v in center), (code, name))


class Check(unittest.TestCase):
    def test_every_code_passes(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(failed(line.code), [], line.code)

    def test_every_size_is_checked(self):
        for code in ('LCSA6-10', 'LCSBN5-8'):
            for name, value in solids(code)[1].items():
                self.assertTrue(failed(code, built(code, {name: value + .1})), (code, name))

    def test_every_other_holder_fails(self):
        for code in ALL:
            for other in ALL:
                self.assertEqual(bool(failed(code, built(other))), code != other, (code, other))

    def test_exchanged_letters_fail(self):
        for code in ALL:
            n = solids(code)[1]
            for a, b in (('key_j', 'key_k'), ('bore_h', 'screw_at'), ('screw_d', 'tap_d'), ('screw_d', 'screw_d1'), ('base_a', 'base_w')):
                self.assertTrue(failed(code, built(code, {a: n[b], b: n[a]})), (code, a, b))

    def test_a_screw_from_the_other_side_fails(self):
        for code in ALL:
            axis = 1 if code in LCSBN else 0
            names = failed(code, moved(code, lambda p: [-v if i == axis else v for i, v in enumerate(p)]))
            self.assertEqual([n for n in names if n.startswith('side of')], ['side of the screw hole', 'side of the counterbore', 'side of the tapped hole'], code)

    def test_a_turned_holder_fails(self):
        for code in ALL:
            self.assertTrue(failed(code, moved(code, lambda p: [p[1], p[0], p[2]])), code)

    def test_a_holder_is_its_own_mirror_image(self):
        for code in ALL:
            axis = 0 if code in LCSBN else 1
            self.assertEqual(failed(code, moved(code, lambda p: [-v if i == axis else v for i, v in enumerate(p)])), [], code)

    def test_a_missing_or_extra_round_face_fails(self):
        for code in ('LCSA5-6', 'LCSBN6-12'):
            measurement, faces = built(code)
            for at in [i for i, f in enumerate(faces) if 'cylinder' in f]:
                self.assertTrue(failed(code, (measurement, faces[:at] + faces[at + 1:])), (code, at))
            self.assertIn('no other round face', failed(code, (measurement, [*faces, wall(1.7, (3, 4, 5), (0, 0, 1), (3, 4, 5))])), code)

    def test_what_is_left_out_is_never_a_pass(self):
        for code in ALL:
            rows = checker.evaluate(GEN.parse(code), *built(code)).rows
            self.assertEqual([r[1] for r in rows if label(r[0]) == 'GAP'], ['thread', 'R1 along the front edge of the base'], code)

    def test_an_empty_measurement_fails(self):
        for code in ALL:
            self.assertTrue(failed(code, ({'bodies': []}, [])), code)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_printed_code(self):
        for code in ALL:
            self.assertEqual(self.same(code), (code, None))
            self.assertEqual(self.same(code.lower()), (code, None))
            self.assertEqual(registry.find(code).id, ID)

    def test_sizes_that_are_not_printed(self):
        for typ in ('LCSA5', 'LCSA6', 'LCSBN5', 'LCSBN6'):
            for post in range(1, 21):
                code = f'{typ}-{post}'
                got, message = self.same(code)
                self.assertEqual(got is not None, code in ALL, code)
                self.assertTrue(code in ALL or f'D {post} is not printed for {typ}' in message, code)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertEqual(len(lines), 14)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message), code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2914)
        for _ in range(500):
            code = rng.choice([*cat.TYPES, *cat.REFUSED, 'LCS', 'LCSA', 'LCSA8', 'LCAH6']) + rng.choice(['', '-', ' ', '_', '--']) + rng.choice(['', '6', '8', '10', '12', '08', '10-SET', '10-', 'X' * 21, '6+'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0N ') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not an ordering code', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in ALL:
            values = READERS[rhai_reader.read(GEN.dir, code)[0]].parse(code)[0]['parameters']
            self.assertEqual(f"{values['part_type']}-{values['post_code']}", code)


class Package(unittest.TestCase):
    def test_the_two_designs(self):
        self.assertEqual(sorted(p.name for p in (GEN.dir / 'parametric').iterdir()), DESIGNS)
        for design, rows in zip(DESIGNS, (LCSBN, LCSA)):
            folder = GEN.dir / 'parametric' / design
            self.assertEqual(tomllib.loads((folder / 'generator.toml').read_text())['id'], design)
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual([c['params']['name'] for c in commands(design) if c['command'] == 'config.row'], list(rows))

    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)


if __name__ == '__main__':
    unittest.main()
