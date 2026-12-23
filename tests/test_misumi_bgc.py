"""MISUMI bearings with housings (p.970 thrust, p.971 short double): the refusals, the two readers, the recipes and the checker.

No SolidCraft: `Model` follows a design's recipe (cylinders, boxes and the four corner prisms, with the configuration row, the reader's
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

GEN = next(g for g in registry.generators() if g.id == 'misumi.bgc.bearing-housing')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
EPS = 1e-4


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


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
            else:                                     # the set screw bores open on the two flats
                for face in self.stations(body, 1):
                    if any(wall(face - side * .01, 0.3) for side in (-1, 1)) and abs(abs(face) - self.numbers['width_w'] / 2) < EPS:
                        ring(face)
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
            screw = p['name'].startswith('SetScrew')
            s = self.features['SetScrewBores' if screw else 'TapBore' + p['name'][-1]]
            threads.append({'designation': p['designation'], 'axis': [0, 1, 0] if screw else [1, 0, 0], 'axis_point': s[2]})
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
    out = []
    for typ, kind in cat.TYPES.items():
        for key in kind['sizes'].split('|'):
            if kind['design'] == 'thrust':
                out.append(typ + key)
            else:
                out += [typ + key + s + na for s in cat.SEALS if key not in cat.SEALS[s]['not_for'].split('|') for na in ('', '-NA')]
    return out


class Refusals(unittest.TestCase):
    def both(self, code, message):
        with self.assertRaises(ValueError) as caught:
            GEN.parse(code)
        self.assertEqual(str(caught.exception), message)
        self.assertEqual(rhai_reader.read(GEN.dir, code), (None, message))

    def test_thrust(self):
        p = ' (2019 US catalog p.970)'
        self.both('BGCSB8', 'BGCSB8: d must be one of 7, 9, 12, 14, 17, 20, 25 or 30 mm' + p)
        self.both('BGCSB07', 'BGCSB07: did you mean BGCSB7?')
        self.both('SBGCS17', 'SBGCS17: the Available Types table has a dash for SBGCS at d 17; did you mean BGCSB17 or BGCS17?' + p)
        self.both('BGCT20-NA', 'BGCT20-NA: the page prints no alteration for the thrust types; did you mean BGCT20?' + p)
        self.both('BGCSBX', 'BGCSBX: expected a code like BGCSB12: the type, then the shaft bore d in mm' + p)

    def test_short_double(self):
        p = ' (2019 US catalog p.971)'
        self.both('BGRE6000', 'BGRE6000: the seal is missing: did you mean BGRE6000ZZ, BGRE6000VV or BGRE6000DD?' + p)
        self.both('BGRE606', 'BGRE606: the seal is missing: did you mean BGRE606ZZ or BGRE606DD?' + p)
        self.both('BGCE606VV', 'BGCE606VV: bearing 606 is not available with the seal VV; did you mean BGCE606ZZ or BGCE606DD?' + p)
        self.both('SBGRE6005ZZ', 'SBGRE6005ZZ: the Available Types table has a dash for SBGRE at bearing 6005; did you mean BGREB6005ZZ or '
                  'BGRE6005ZZ?' + p)
        self.both('BGSE6000-VV', 'BGSE6000-VV: did you mean BGSE6000VV?')
        self.both('BGSE6000VVNA', 'BGSE6000VVNA: did you mean BGSE6000VV-NA?')
        self.both('BGSE6000VV-KC', 'BGSE6000VV-KC: the only alteration the page prints is NA: BGSE6000VV-NA' + p)
        with self.assertRaisesRegex(ValueError, 'no bearing 605; the bearings are 606, 608'):
            GEN.parse('BGRE605ZZ')

    def test_every_offered_code_and_the_refused_lines(self):
        codes = every_code()
        self.assertEqual(sum(GEN.parse(c).design == 'thrust' for c in codes), 36)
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

    def test_availability_seals_and_materials(self):
        small = '7|9|12|14'
        self.assertEqual({t: k['sizes'] for t, k in cat.TYPES.items() if k['design'] == 'thrust'},
                         dict.fromkeys(['BGCSB', 'BGCS', 'BGCTB', 'BGCT'], small + '|17|20|25|30') | {'SBGCS': small})
        for typ, kind in cat.TYPES.items():
            if kind['design'] != 'thrust':
                self.assertEqual(len(kind['sizes'].split('|')), 12 if typ[0] == 'S' else 14, typ)
                self.assertEqual(kind['bearing_material'], 'stainless steel' if typ[0] == 'S' else 'steel', typ)
        self.assertEqual({k: s['not_for'] for k, s in cat.SEALS.items()}, {'ZZ': '', 'VV': '606', 'DD': ''})
        self.assertEqual(GEN.parse('SBGRE6000ZZ').bearing_material, 'stainless steel')
        self.assertEqual(GEN.parse('SBGRE6000DD').bearing_material, 'steel')
        self.assertEqual(cat.DRAWING, {'pilot-thrust': 2, 'lip-short': 2})


class Shape(unittest.TestCase):
    def test_a_round_corner_is_no_side(self):
        side = {'surface_type': 'plane', 'plane_normal': [0, .7071, .7071], 'centroid': [5, 20, 20]}
        corner = {'surface_type': 'cylinder', 'plane_normal': [0, 1, 0], 'centroid': [5, 28, 0]}
        self.assertEqual(len(checker.side_planes([side, corner])), 1)
        self.assertEqual(len(checker.side_planes([side, dict(corner, surface_type='plane')])), 2)

    def test_every_size_and_shape_passes(self):
        """Every size row in every flange shape, both thrust shapes, and NA."""
        codes = [f'{t}{k}' for t in ('BGCSB', 'BGCTB') for k in cat.SIZES['thrust']]
        codes += [f'{t}{k}ZZ' for t in ('BGRE', 'BGSE', 'BGCE') for k in cat.SIZES['short-double']]
        codes += ['BGRE6000VV-NA', 'SBGSE606DD-NA', 'BGCE6904ZZ-NA']
        for code in codes:
            with self.subTest(code=code):
                self.assertEqual(failed(GEN.parse(code), Model(code).measured()), [])

    def test_no_value_the_page_does_not_print_is_a_pass(self):
        for code in ('BGCSB20', 'BGRE6000ZZ'):
            rows = checker.evaluate(GEN.parse(code), *Model(code).measured()).rows
            self.assertTrue([r for r in rows if r[0] == checker.GAP and 'never checked' in r[6]], code)
            for r in rows:
                if r[0] is True:
                    self.assertNotIn('appearance', r[1] + r[6])

    def test_mirrored_parts_fail(self):
        for code in ('BGCSB20', 'BGCTB12', 'BGRE6000ZZ', 'BGCE6005DD'):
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
        for a, b in (('A', 'F'), ('B', 'B1'), ('D1', 'D2'), ('D2', 'D3'), ('T', 'B'), ('T1', 'B1'), ('D', 'dz'), ('dz', 'D1'), ('H', 'W'),
                     ('d1', 'd2'), ('H1', 'd2')):
            self.swapped('BGCTB30', a, b)
        for a, b in (('T', 'T1'), ('dh', 'D'), ('D', 'D1'), ('PCD', 'H'), ('B', 'T1'), ('d', 'dh'), ('d1', 'd2'), ('H1', 'd2')):
            self.swapped('BGRE6904ZZ', a, b)
        self.swapped('BGSE6904ZZ', 'K', 'PCD')
        for a, b in (('A', 'PCD'), ('A', 'F'), ('W', 'H')):
            self.swapped('BGCE6006ZZ', a, b)

    def test_counterbore_on_the_other_face_fails(self):
        for code in ('BGCSB7', 'BGRE6000ZZ'):
            model = Model(code)
            moved = []
            for operation, s in model.bodies['Housing']:
                if s[0] == 'cylinder' and s in [v for k, v in model.features.items() if k.startswith('Counterbore')]:
                    start = model.numbers.get('flange_t') and model.numbers['thick_t'] - model.numbers['flange_t'] or 0
                    s = ('cylinder', 0, [start - 1, s[2][1], s[2][2]], s[3], s[4])
                moved.append((operation, s))
            model.bodies['Housing'] = moved
            self.assertTrue([n for n in failed(GEN.parse(code), model.measured()) if 'counterbore' in n], code)


class Recipes(unittest.TestCase):
    def test_static_and_parameter_count(self):
        for design in ('thrust', 'short-double'):
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)
            names = [c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add']
            self.assertLessEqual(len(names), 64)
            self.assertNotIn('g', names)

    def test_thread_picks_lie_on_the_seed_walls_and_start_beyond_the_part(self):
        for design in ('thrust', 'short-double'):
            threads = [c['params'] for c in recipe(design) if c['command'] == 'solid.thread']
            self.assertTrue(threads)
            for p in threads:
                point, start = p['faces'][0]['point'], p['from']
                if p['name'].startswith('SetScrew'):
                    self.assertGreater(abs(start[1]), 100)
                    self.assertEqual(start[1] > 0, point[1] > 0)
                else:
                    self.assertLess(start[0], -50, p['name'])       # the thread starts at the mounting face end of its bore

    def test_every_thread_is_made_on_a_clean_hole(self):
        """The seeds have their own values while the threads are made: every counterbore there still cuts, every hole stays clear."""
        drills = {'M5': 4.3, 'M6': 5.2, 'M8': 6.8, 'M10': 8.5}
        for design, inner in (('thrust', 'pocket_d'), ('short-double', 'spigot_d')):
            values = {}
            for command in recipe(design):
                kind, p = command['command'], command['params']
                if kind in ('parameters.add', 'parameters.change'):
                    values[p['name']] = p['expression']
                if kind != 'solid.thread' or p['name'].startswith('SetScrew'):
                    continue
                v = {k: float(x) for k, x in values.items() if x.replace('.', '', 1).isdigit()}
                with self.subTest(design=design, thread=p['name']):
                    self.assertEqual(v['tap_d2'], drills[p['designation']])
                    self.assertGreater(v['cbore_d'], v['tap_d2'])
                    reach = v['pcd'] / 2 if design == 'short-double' else math.hypot(v['pitch_a'], v['pitch_f']) / 2
                    self.assertGreater(reach - v['tap_d2'] / 2, v[inner] / 2)
                    self.assertLess(reach + v['cbore_d'] / 2, v['outer_h'] / 2)

    def test_each_hole_has_one_thread_of_its_size(self):
        for code in every_code():
            part = GEN.parse(code)
            model = Model(code)
            names = [p['designation'] for p in model.threads if not p['name'].startswith('SetScrew')]
            self.assertEqual(names, [part.row['M']] * len(checker.hole_places(part)), code)


if __name__ == '__main__':
    unittest.main()
