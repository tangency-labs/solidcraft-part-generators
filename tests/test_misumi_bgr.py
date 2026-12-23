"""MISUMI bearings with housings, with pilot, retained (pp.966-967): the refusals, the reader, the recipe and the checker.

No SolidCraft: `Model` follows the recipe (cylinders, boxes and the four corner prisms, with the configuration row, the reader's
parameters and the suppression rules) as sets of points and gives the checker the circular edges, side faces, box and threads of that shape.
"""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.bgr.bearing-housing')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
EPS = 1e-4
RECIPE = json.loads((GEN.dir / 'parametric' / 'retained' / 'retained.recipe.json').read_text())['commands']


def recipe(design):
    return RECIPE


class Model:
    def __init__(self, code):
        part = GEN.parse(code)
        reply = READERS[part.design].parse(code)[0]
        commands = recipe(part.design)
        self.values = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
        row = next(c['params'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
        self.values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
        self.values.update(reply['parameters'])
        self.numbers = {}
        for name, value in self.values.items():
            try:
                self.numbers[name] = float(value)
            except ValueError:
                pass
        suppressed = {c['params']['feature'] for c in commands if c['command'] == 'timeline.suppress'}
        for command in commands:
            if command['command'] == 'config.rule':
                for rule in command['params']['rules']:
                    if self.holds(rule['condition']):
                        (suppressed.add if rule['effect']['value'] else suppressed.discard)(rule['effect']['feature'])
        self.bodies, self.features, self.threads, sketch = {}, {}, [], {}
        for command in commands:
            kind, p = command['command'], command['params']
            if kind == 'sketch.create':
                current = p['name']
                offset = float(p['offset'])
            elif kind == 'sketch.line':
                sketch[current] = (offset, [(self.at(y), self.at(z)) for y, z in p['points']])
            elif kind == 'solid.thread':
                if p['name'] not in suppressed:
                    self.threads.append(p)
            if kind not in ('solid.cylinder', 'solid.box', 'solid.extrude') or p['name'] in suppressed:
                continue
            body = p.get('body_name') or p['targets'][0]
            if kind == 'solid.cylinder':
                solid = ('cylinder', 'XYZ'.index(p['axis']), [self.at(v) for v in p['base']], self.at(p['diameter']) / 2, self.at(p['height']))
            elif kind == 'solid.box':
                solid = ('box', [self.at(v) for v in p['corner']], [self.at(p[k]) for k in ('length', 'width', 'height')])
            else:
                start, points = sketch[f"SquareCorner{p['name'][-1]}"]
                solid = ('prism', start, start + self.at(p['distance']), points)
            self.bodies.setdefault(body, []).append((p['operation'], solid))
            self.features[p['name']] = solid

    def at(self, value):
        return float(value) if not isinstance(value, str) else float(eval(value, {'__builtins__': {}}, self.numbers))

    def holds(self, condition):
        if condition['type'] == 'not':
            return not self.holds(condition['condition'])
        if condition['type'] == 'all':
            return all(self.holds(c) for c in condition['conditions'])
        return abs(self.numbers[condition['parameter']] - float(condition['expression'])) < 1e-9

    @staticmethod
    def inside(solid, p):
        if solid[0] == 'cylinder':
            _, axis, base, r, h = solid
            return 0 <= p[axis] - base[axis] <= h and math.dist([p[i] for i in range(3) if i != axis], [base[i] for i in range(3) if i != axis]) <= r
        if solid[0] == 'box':
            return all(c <= v <= c + s for v, c, s in zip(p, solid[1], solid[2]))
        _, x0, x1, points = solid
        signs = [(b[0] - a[0]) * (p[2] - a[1]) - (b[1] - a[1]) * (p[1] - a[0]) for a, b in zip(points, points[1:] + points[:1])]
        return x0 <= p[0] <= x1 and (all(s >= 0 for s in signs) or all(s <= 0 for s in signs))

    def material(self, body, p):
        out = False
        for operation, solid in self.bodies[body]:
            if self.inside(solid, p):
                out = operation != 'cut'
        return out

    def stations(self, body, axis):
        out = set()
        for _, s in self.bodies[body]:
            if s[0] == 'cylinder' and s[1] == axis:
                out |= {s[2][axis], s[2][axis] + s[4]}
            elif s[0] == 'box':
                out |= {s[1][axis], s[1][axis] + s[2][axis]}
            elif s[0] == 'prism' and axis == 0:
                out |= {s[1], s[2]}
        return sorted(out)

    def circles(self, body):
        edges, done = [], set()
        for _, s in self.bodies[body]:
            if s[0] != 'cylinder':
                continue
            _, axis, base, r, _ = s
            u, v = [i for i in range(3) if i != axis]
            key = (axis, round(base[u], 4), round(base[v], 4), round(r, 4))
            if key in done:
                continue
            done.add(key)

            def wall(x, angle):
                def point(radius):
                    p = [0, 0, 0]
                    p[axis], p[u], p[v] = x, base[u] + radius * math.cos(angle), base[v] + radius * math.sin(angle)
                    return p
                return self.material(body, point(r - EPS)) != self.material(body, point(r + EPS))

            def ring(x):
                p, q = list(base), list(base)
                p[axis] = q[axis] = x
                p[u] += r
                q[u] -= r
                edges.append({'start': p, 'mid': q, 'end': list(p)})
            if axis == 0:
                # Away from the shaft axis: a counterbore touches the spigot circle on its inner side.
                out = math.atan2(base[v], base[u]) if math.hypot(base[u], base[v]) > EPS else -math.pi / 2
                angles = (out + .4, out - .7) if math.hypot(base[u], base[v]) > EPS else (out + .02, math.pi + .02)
                xs = self.stations(body, 0)
                on = [any(wall((a + b) / 2, t) for t in angles) for a, b in zip(xs, xs[1:])]
                for i, x in enumerate(xs):
                    if (i > 0 and on[i - 1]) != (i < len(on) and on[i]):
                        ring(x)
        return edges

    def planes(self, body):
        candidates = []
        for operation, s in self.bodies[body]:
            if operation != 'cut':
                continue
            if s[0] == 'box' and s[2][1] > self.numbers['outer_h'] / 4:
                for y in (s[1][1], s[1][1] + s[2][1]):
                    candidates.append(((math.copysign(1, y), 0), abs(y)))
            if s[0] == 'prism':
                points = s[3]
                for a, b in zip(points, points[1:] + points[:1]):
                    if abs(a[0] - b[0]) > EPS and abs(a[1] - b[1]) > EPS:
                        n = (b[1] - a[1], a[0] - b[0])
                        size = math.hypot(*n)
                        d = (n[0] * a[0] + n[1] * a[1]) / size
                        sign = 1 if d > 0 else -1
                        candidates.append(((sign * n[0] / size, sign * n[1] / size), abs(d)))
        faces = []
        for (ny, nz), d in candidates:
            samples = [(x, t) for x in (self.numbers['thick_t'] - .3, self.numbers['thick_t'] / 2 + .3) for t in (-6.1, -3.3, 3.3, 6.1)]
            for x, t in samples:
                def point(r):
                    return [x, r * ny - t * nz, r * nz + t * ny]
                if self.material(body, point(d - EPS)) and not self.material(body, point(d + EPS)):
                    faces.append({'plane_normal': [0, ny, nz], 'centroid': point(d)})
                    break
        return faces

    def box(self, body):
        xs = self.stations(body, 0)
        h = self.numbers['outer_h']
        full = [(a, b) for a, b in zip(xs, xs[1:])
                if any(self.material(body, [(a + b) / 2, r * math.cos(i), r * math.sin(i)]) for r in [h / 2 * k / 23 for k in range(1, 23)]
                       for i in (0.3, 1.9, 3.5, 5.1))]
        extent = [0, 0]
        for i in range(720):
            angle = i * math.pi / 360
            r = h / 2 - EPS
            while r > 0 and not self.material(body, [xs and (full[-1][0] + full[-1][1]) / 2, r * math.cos(angle), r * math.sin(angle)]):
                r -= .25
            low, high = r, min(r + .25, h / 2)
            for _ in range(14):
                mid = (low + high) / 2
                point = [(full[-1][0] + full[-1][1]) / 2, mid * math.cos(angle), mid * math.sin(angle)]
                low, high = (mid, high) if self.material(body, point) else (low, mid)
            extent = [max(extent[0], abs(low * math.cos(angle))), max(extent[1], abs(low * math.sin(angle)))]
        y, z = (round(v, 3) for v in extent)
        return {'min': [full[0][0], -y, -z], 'max': [full[-1][1], y, z]}

    def measured(self):
        measurement = {'bodies': [{'name': n, 'closed': True, 'bbox': self.box(n) if n == 'Housing' else None} for n in self.bodies]}
        body = {n: {'edges': self.circles(n), 'faces': self.planes(n) if n == 'Housing' else []} for n in self.bodies}
        threads = []
        for p in self.threads:
            s = self.features['TapBore' + p['name'][-1]]
            threads.append({'designation': p['designation'], 'axis': [1, 0, 0], 'axis_point': s[2]})
        return measurement, body, threads


def failed(part, measured):
    return [r[1] for r in checker.evaluate(part, *measured).rows if not r[0]]


def mirrored(measured, length):
    """The same part mirrored along the shaft."""
    measurement, body, threads = json.loads(json.dumps(measured))
    for b in measurement['bodies']:
        if b['bbox']:
            b['bbox']['min'][0], b['bbox']['max'][0] = length - b['bbox']['max'][0], length - b['bbox']['min'][0]
    for entry in body.values():
        for point in [p for e in entry['edges'] for p in e.values()] + [f['centroid'] for f in entry['faces']]:
            point[0] = length - point[0]
    for t in threads:
        t['axis_point'][0] = length - t['axis_point'][0]
    return measurement, body, threads


def every_code():
    return [t + k + s + na for t, kind in cat.TYPES.items() for k in kind['sizes'].split('|') for s in cat.SEALS
            if cat.has_seal(k, s) for na in ('', '-NA')]


P = ' (2019 US catalog pp.966-967)'


class Refusals(unittest.TestCase):
    def both(self, code, message):
        with self.assertRaises(ValueError) as caught:
            GEN.parse(code)
        self.assertEqual(str(caught.exception), message)
        self.assertEqual(rhai_reader.read(GEN.dir, code), (None, message))

    def test_every_refused_line_of_codes_txt_says_why(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreaterEqual(len(lines), 12)
        for line in lines:
            code, message = line[1:].split('  # ', 1)
            with self.subTest(code=code):
                self.both(code, message)

    def test_seals(self):
        for brg in ('623', '624', '605', '606'):
            self.both(f'BGRR{brg}VV', f'BGRR{brg}VV: bearing {brg} is not available with the seal VV; did you mean BGRR{brg}ZZ or BGRR{brg}DD?' + P)
        for brg in ('6010', '6210'):
            for seal in ('VV', 'DD'):
                with self.assertRaisesRegex(ValueError, f'prints ZZ only for bearing {brg}.*did you mean BGCR{brg}ZZ'):
                    GEN.parse(f'BGCR{brg}{seal}')
        self.assertTrue(GEN.parse('BGRR625VV'))

    def test_a_suggested_type_keeps_a_seal_that_is_sold(self):
        with self.assertRaisesRegex(ValueError, 'did you mean BGRR6010ZZ or BGCR6010ZZ'):
            GEN.parse('BGSR6010DD')

    def test_unknown_bearing_and_form(self):
        with self.assertRaisesRegex(ValueError, 'no bearing 627; the bearings are 623, 624'):
            GEN.parse('BGRR627ZZ')
        self.both('BGCRX', 'BGCRX: expected a code like BGCR6000ZZ: the type, a bearing number, the seal ZZ, VV or DD, then -NA if wanted' + P)

    def test_every_offered_code(self):
        codes = every_code()
        for code in codes + [c.code for c in GEN.codes()]:
            try:
                python = (GEN.parse(code).code, None)
            except ValueError as error:
                python = (None, str(error))
            design, message = rhai_reader.read(GEN.dir, code)
            solidcraft = (READERS[design].parse(code)[0]['properties']['part_number'], None) if design else (None, message)
            self.assertEqual(python, solidcraft, code)
        for line in GEN.codes():
            self.assertEqual(line.code in codes, line.valid, line.code)

    def test_codes_txt_builds_every_size_and_type(self):
        parts = [GEN.parse(c.code) for c in GEN.codes() if c.valid]
        self.assertEqual({p.key for p in parts}, set(cat.SIZES))
        self.assertEqual({p.part_type for p in parts}, set(cat.TYPES))
        self.assertEqual({(p.shape, p.row['M']) for p in parts if p.row['M'] in ('M4', 'M12')} >= {('compact', 'M4'), ('compact', 'M12')}, True)


class Tables(unittest.TestCase):
    def test_availability_and_materials(self):
        keys = list(cat.SIZES)
        upto = lambda a, b: keys[keys.index(a):keys.index(b) + 1]
        self.assertEqual(len(keys), 42)
        for typ, kind in cat.TYPES.items():
            if typ.startswith('S'):
                want = upto('606', '6204')
            elif typ.startswith('BA'):
                want = upto('623', '6204')
            else:
                want = [k for k in keys if kind['shape'] != 'square' or k not in ('6010', '6210')]
            self.assertEqual(kind['sizes'].split('|'), want, typ)
        self.assertEqual(GEN.parse('SBACR6000ZZ').bearing_material, 'stainless steel')
        self.assertEqual(GEN.parse('SBACR6000DD').bearing_material, 'steel')
        self.assertEqual(GEN.parse('BARR6000ZZ').bearing_material, 'steel')
        plated = 'spring steel, electroless nickel plated'
        self.assertEqual(GEN.parse('BGRR6008ZZ').ring_material, plated)                  # D 68
        self.assertEqual(GEN.parse('BGCR6210ZZ').ring_material, plated)                  # D 90
        self.assertEqual(GEN.parse('BGRR6006ZZ').ring_material, '304 stainless steel or equivalent')
        self.assertEqual(GEN.parse('BGRRB6008ZZ').ring_material, 'spring steel')
        for code in ('BGRR6008ZZ', 'BGRR6006ZZ'):
            self.assertIn(GEN.parse(code).ring_material, READERS['retained'].parse(code)[0]['properties']['description'])

    def test_rows_agree_with_themselves(self):
        screws = {'M4': (3.3, 6.5, 3.4), 'M5': (4.3, 8, 4.4), 'M6': (5.2, 9.5, 5.4), 'M8': (6.8, 11, 6.5), 'M10': (8.5, 14, 8.6),
                  'M12': (10.5, 17.5, 11)}
        h7 = ((10, .015), (18, .018), (30, .021), (50, .025), (80, .030), (120, .035))
        for key, row in cat.SIZES.items():
            with self.subTest(key=key):
                v = lambda c: float(row[c] or 0)
                self.assertEqual((v('d2'), v('d1'), v('H1')), screws[row['M']])
                self.assertEqual(v('S'), v('T') - v('T1'))
                self.assertEqual(v('D_upper'), next(up for top, up in h7 if v('D') <= top))
                self.assertEqual(row['D1_limits'], f"{row['D1_upper']} {row['D1_lower']}")
                # the holes of the compact flange lie on the P.C.D. of the round one, to the printed whole millimeter
                reach = math.hypot(v('F') / 2, v('A') / 2)
                self.assertLess(abs(2 * reach - v('PCD')), 1.1)

    def test_scaled_values_are_the_smallest_scaling_rounded_down(self):
        drawn = {r['key']: (r['axis'], float(r['value'])) for r in cat.read_csv(cat.DATA / 'drawing.csv')}
        for key, row in cat.SIZES.items():
            scale = {axis: min(float(row[n[3:]]) / value for n, (a, value) in drawn.items() if a == axis and not n.startswith('pt_ring'))
                     for axis in 'xy'}
            for name in ('ring_t', 'ring_g', 'ring_i'):
                axis, value = drawn['pt_' + name]
                self.assertEqual(float(cat.SCALED[key][name]), math.floor(value * scale[axis] * 10) / 10, (key, name))
                self.assertGreater(float(cat.SCALED[key][name]), 0)


class Shape(unittest.TestCase):
    def test_a_round_corner_is_no_side(self):
        side = {'surface_type': 'plane', 'plane_normal': [0, .7071, .7071], 'centroid': [5, 20, 20]}
        corner = {'surface_type': 'cylinder', 'plane_normal': [0, 1, 0], 'centroid': [5, 28, 0]}
        self.assertEqual(len(checker.side_planes([side, corner])), 1)
        self.assertEqual(len(checker.side_planes([side, dict(corner, surface_type='plane')])), 2)

    def test_every_size_and_shape_passes(self):
        codes = [f'{t}{k}ZZ' for t in ('BGRR', 'BGSR', 'BGCR') for k in cat.SIZES if cat.sold(t, k)]
        codes += ['BGRR6000VV-NA', 'SBASR606DD-NA', 'BGCR6904ZZ-NA']
        for code in codes:
            with self.subTest(code=code):
                self.assertEqual(failed(GEN.parse(code), Model(code).measured()), [])

    def test_no_value_the_page_does_not_print_is_a_pass(self):
        rows = checker.evaluate(GEN.parse('BGRR6000ZZ'), *Model('BGRR6000ZZ').measured()).rows
        self.assertTrue([r for r in rows if r[0] == checker.GAP and 'never checked' in r[6]])
        for r in rows:
            if r[0] is True:
                self.assertNotIn('appearance', r[1] + r[6])
                self.assertNotIn('scaled', r[1] + r[6])

    def test_the_tap_drill_is_a_gap_never_a_pass(self):
        part = GEN.parse('BGRR6000ZZ')
        rows = checker.evaluate(part, *Model('BGRR6000ZZ').measured()).rows
        self.assertEqual([r[1] for r in rows if r[0] is True and ('tap drill' in r[1] or 'd2' in r[1])], [])
        self.assertTrue([r for r in rows if r[0] == checker.GAP and 'tap drill' in r[1]])
        part.row = dict(part.row, d2='4')                # another drill under the same thread is not judged
        self.assertEqual(failed(part, Model('BGRR6000ZZ').measured()), [])

    def test_a_further_hole_of_any_size_fails(self):
        measurement, body, threads = Model('BGRR6000ZZ').measured()
        body['Housing']['edges'].append({'start': [2, 16, 15], 'mid': [2, 14, 15], 'end': [2, 16, 15]})
        self.assertIn('no further mounting hole', failed(GEN.parse('BGRR6000ZZ'), (measurement, body, threads)))

    def test_mirrored_parts_fail(self):
        for code in ('BGRR6000ZZ', 'BGSR608ZZ', 'BGCR6005DD', 'BGCR6210ZZ'):
            part = GEN.parse(code)
            self.assertGreater(len(failed(part, mirrored(Model(code).measured(), part.v('T')))), 3, code)

    def swapped(self, code, a, b):
        measured = Model(code).measured()
        part = GEN.parse(code)
        row = dict(part.row)
        row[a], row[b] = row[b], row[a]
        part.row = row
        self.assertTrue(failed(part, measured), f'{code}: {a} and {b} exchanged')

    def test_exchanged_letters_fail(self):
        for a, b in (('T', 'T1'), ('dh', 'D'), ('D', 'D1'), ('PCD', 'H'), ('B', 'T1'), ('d', 'dh'), ('d1', 'd2'), ('H1', 'd2')):
            self.swapped('BGRR6904ZZ', a, b)
        self.swapped('BGRR6210ZZ', 'S', 'l1')
        self.swapped('BGRR6008ZZ', 'S', 'l1')
        self.swapped('BGSR6904ZZ', 'K', 'PCD')
        for a, b in (('A', 'PCD'), ('A', 'F'), ('W', 'H')):
            self.swapped('BGCR6006ZZ', a, b)

    def test_counterbore_on_the_pilot_side_fails(self):
        model = Model('BGRR6000ZZ')
        bores = [v for k, v in model.features.items() if k.startswith('Counterbore')]
        model.bodies['Housing'] = [(op, ('cylinder', 0, [model.numbers['thick_t'] - model.numbers['flange_t'] - 1, s[2][1], s[2][2]], s[3], s[4])
                                    if s in bores else s) for op, s in model.bodies['Housing']]
        self.assertTrue([n for n in failed(GEN.parse('BGRR6000ZZ'), model.measured()) if 'counterbore' in n])

    def test_compact_holes_two_to_17_four_above(self):
        for code, count in (('BGCR6203ZZ', 2), ('BGCR6804ZZ', 4)):
            self.assertEqual(len(Model(code).threads), count, code)


class Recipes(unittest.TestCase):
    def test_static_and_parameter_count(self):
        self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / 'retained'), [])
        names = [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add']
        self.assertLessEqual(len(names), 64)
        self.assertNotIn('g', names)

    def test_every_thread_is_made_on_a_clean_hole(self):
        """The seeds have their own values while the threads are made: the pick lies on the wall of a hole that stands clear."""
        drills = {'M4': 3.3, 'M5': 4.3, 'M6': 5.2, 'M8': 6.8, 'M10': 8.5, 'M12': 10.5}
        values = {}
        for command in RECIPE:
            kind, p = command['command'], command['params']
            if kind in ('parameters.add', 'parameters.change'):
                values[p['name']] = p['expression']
            if kind != 'solid.thread':
                continue
            v = {k: float(x) for k, x in values.items() if x.replace('.', '', 1).isdigit()}
            with self.subTest(thread=p['name']):
                drill = drills[p['designation']]
                self.assertEqual(v['tap_d2'], drill)
                self.assertGreater(v['cbore_d'], drill)
                reach = v['pcd'] / 2
                self.assertGreater(reach - v['cbore_d'] / 2, v['outer_d'] / 2 + v['ring_g'])
                self.assertGreater(reach - drill / 2, v['spigot_d'] / 2)
                self.assertLess(reach + v['cbore_d'] / 2, v['outer_h'] / 2)
                x, y, z = p['faces'][0]['point']
                self.assertTrue(all(isinstance(n, (int, float)) for n in (x, y, z)))
                number = int(p['name'][-1]) - 1
                center = [(0, reach), (0, -reach), (reach, 0), (-reach, 0)][number]
                self.assertAlmostEqual(math.hypot(y - center[0], z - center[1]), drill / 2)
                self.assertTrue(v['thick_t'] - v['flange_t'] + .5 < x < v['thick_t'] - v['cbore_h'])
                self.assertLess(p['from'][0], -50)

    def test_the_default_part_gets_its_own_sizes_back(self):
        """The drill size is changed for every thread size; SolidCraft rebuilds the default part from the last values."""
        first, last = {}, {}
        for command in RECIPE:
            params = command.get('params', {})
            if command['command'] == 'parameters.add':
                first[params['name']] = last[params['name']] = params['expression']
            elif command['command'] == 'parameters.change':
                last[params['name']] = params['expression']
        self.assertEqual(first, last)

    def test_each_hole_has_one_thread_of_its_size(self):
        for code in every_code():
            part = GEN.parse(code)
            model = Model(code)
            self.assertEqual([p['designation'] for p in model.threads], [part.row['M']] * len(checker.hole_places(part)), code)


if __name__ == '__main__':
    unittest.main()
