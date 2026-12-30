"""MISUMI spring pins and plungers (p.1760-1761): printed values, both code readers, the recipes, the check and the codes.

The recipes are evaluated offline: coaxial cylinders, the flat cuts, the hexagon prism and socket and the ball nose, with no CAD kernel
and nothing from src/check.py.
"""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_units, registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.pjl.spring-plunger')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGN = {'jjppn': 'jjppn-pin', 'pjtp': 'pjtp-plunger', 'pjlh': 'pjlh-plunger', 'pjr': 'pjr-plunger'}
E = 1e-3
ANGLES = [math.radians(7 + 15 * k) for k in range(24)]


def steps_of(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def codes():
    for line in (GEN.dir / 'codes.txt').read_text().splitlines():
        if line and not line.startswith('#'):
            yield line.split()[0]


def python(code):
    try:
        return GEN.parse(code), None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return (design, READERS[design].parse(code)[0]), None


def number(text, values):
    return float(eval(str(text), {'__builtins__': {}}, {**values, 'sqrt': math.sqrt}))


class Model:
    """The solid a recipe makes for one configuration row."""

    def __init__(self, design, row):
        steps = steps_of(design)
        values = {c['params']['name']: c['params']['expression'] for c in steps if c['command'] == 'parameters.add'}
        values.update({k.removeprefix('param:'): v for k, v in
                       next(c['params'] for c in steps if c['command'] == 'config.row' and c['params']['name'] == row)['values'].items()})
        self.values = v = {k: float(x) for k, x in values.items()}
        off = {}
        for rule in next((c['params']['rules'] for c in steps if c['command'] == 'config.rule'), []):
            condition, negated = rule['condition'], rule['condition']['type'] == 'not'
            condition = condition['condition'] if negated else condition
            if (v[condition['parameter']] == float(condition['expression'])) != negated:
                off[rule['effect']['feature']] = rule['effect']['value']
        self.steps, self.threads, self.nose, sketches = [], [], None, {}
        for command in steps:
            kind, p = command['command'], command['params']
            if off.get(p.get('name')) and kind.startswith('solid.'):
                continue
            if kind == 'sketch.create':
                sketch = sketches[p['name']] = {'offset': number(p.get('offset', 0), v)}
            elif kind in ('sketch.line', 'sketch.arc.three_point'):
                sketch[kind] = p
            elif kind == 'solid.cylinder':
                assert p['axis'] == 'X'
                x, r = number(p['base'][0], v), number(p['diameter'], v) / 2
                h = number(p['height'], v)
                assert h > 0 and r > 0, p['name']
                self.steps.append((p['operation'] == 'cut', 'cylinder', (x, x + h, r)))
            elif kind == 'solid.box':
                lo = [number(c, v) for c in p['corner']]
                hi = [a + number(p[k], v) for a, k in zip(lo, ('length', 'width', 'height'))]
                self.steps.append((True, 'box', (lo, hi)))
            elif kind == 'solid.extrude':
                sketch = sketches['SocketSection' if p['name'] == 'HexSocket' else 'PinHex']
                corner = number(sketch['sketch.line']['points'][0][0], v)
                x = sketch['offset']
                self.steps.append((p['operation'] == 'cut', 'hex', (x, x + number(p['distance'], v), corner * math.sqrt(3) / 2)))
            elif kind == 'solid.revolve':
                arc = sketches['NoseCut']['sketch.arc.three_point']
                radius = number(sketches['NoseCut']['sketch.line']['points'][0][0], v)
                a, b = (number(c, v) for c in arc['through'])
                assert math.isclose(math.hypot(a - radius, b), radius), 'the nose arc is not a ball end'
                self.nose = radius
                self.steps.append((True, 'nose', radius))
            elif kind == 'solid.thread':
                x, y, z = (number(c, v) for c in p['faces'][0]['point'])
                hole = [d for _, k, d in self.steps if k == 'cylinder' and d[0] < x < d[1] and math.isclose(d[2], y)][-1]
                self.threads.append((p['designation'], max(0, hole[0]), number(p['length'], v)))        # from the end toward -X, inside the part

    def inside(self, x, y, z):
        r, here = math.hypot(y, z), False
        for cut, kind, data in self.steps:
            if kind == 'cylinder':
                hit = data[0] < x < data[1] and r < data[2]
            elif kind == 'box':
                hit = all(a < c < b for a, c, b in zip(data[0], (x, y, z), data[1]))
            elif kind == 'hex':
                hit = data[0] < x < data[1] and all(abs(y * math.cos(a) + z * math.sin(a)) < data[2]
                                                     for a in (math.radians(30), math.radians(90), math.radians(150)))
            else:
                hit = x < data and r ** 2 > data ** 2 - (data - x) ** 2
            if hit:
                here = not cut
        return here

    def stations(self):
        xs, rs = set(), set()
        for _, kind, data in self.steps:
            if kind == 'cylinder':
                xs.update(data[:2]); rs.add(data[2])
            elif kind == 'box':
                xs.update((data[0][0], data[1][0]))
            elif kind == 'hex':
                xs.update(data[:2]); rs.update((data[2], data[2] * 2 / math.sqrt(3)))
            else:
                xs.update((0, data))
        return sorted({round(v, 6) for v in xs}), sorted({0} | {round(v, 6) for v in rs})

    def area(self, r, start, stop, xs):
        """The area of a cylinder wall: a flat takes part of the way round, its edges found by halving."""
        total = 0
        for a, b in zip(xs, xs[1:]):
            if a < start or b > stop:
                continue
            x = (a + b) / 2

            def on(t):              # the surface itself: just inside is metal and just outside is not, at the radius r
                return self.inside(x, (r - 1e-9) * math.cos(t), (r - 1e-9) * math.sin(t)) and not self.inside(x, (r + E) * math.cos(t), (r + E) * math.sin(t))

            turns = [2 * math.pi * (k + .5) / 720 for k in range(721)]
            share = 0
            for u, v in zip(turns, turns[1:]):
                here, there = on(u), on(v)
                if here and there:
                    share += v - u
                elif here or there:
                    lo, hi = u, v
                    for _ in range(30):
                        mid = (lo + hi) / 2
                        lo, hi = (mid, hi) if on(mid) == here else (lo, mid)
                    share += lo - u if here else v - lo
            total += r * share * (b - a)
        return total

    def reply(self):
        """(measurement, faces, edges, threads) as SolidCraft would answer, for the faces the check reads."""
        xs, rs = self.stations()
        faces = []
        for r in sorted({d[2] for _, k, d in self.steps if k == 'cylinder'}):
            runs = []
            for a, b in zip(xs, xs[1:]):
                x = (a + b) / 2
                differs = any(self.inside(x, (r - E) * math.cos(t), (r - E) * math.sin(t)) != self.inside(x, (r + E) * math.cos(t), (r + E) * math.sin(t))
                              for t in ANGLES)
                if differs and runs and runs[-1][1] == a:
                    runs[-1][1] = b
                elif differs:
                    runs.append([a, b])
            faces += [{'cylinder': {'axis': [1, 0, 0], 'radius': r}, 'centroid': [(a + b) / 2, 0, 0], 'area': self.area(r, a, b, xs)} for a, b in runs]
        radii = [(a + b) / 2 for a, b in zip(rs, rs[1:])] + [r - 5 * E for r in rs[1:]]    # none on the axis: a ball tip is no face
        for x in xs:
            for side in (-1, 1):
                if any(self.inside(x - side * E / 2, r * math.cos(t), r * math.sin(t)) and not self.inside(x + side * E / 2, r * math.cos(t), r * math.sin(t))
                       for r in radii for t in ANGLES):
                    faces.append({'plane_normal': [side, 0, 0], 'centroid': [x, 0, 0]})
        flat = set()
        for _, kind, data in self.steps:
            if kind == 'box':
                y = data[1][1] if abs(data[1][1]) < abs(data[0][1]) else data[0][1]
                flat.add((abs(y), math.copysign(1, y), 0.0, data[0][0], data[1][0]))
            elif kind == 'hex':
                for k in range(6):
                    t = math.radians(30 + 60 * k)
                    flat.add((data[2], math.cos(t), math.sin(t), data[0], data[1]))
        for distance, ny, nz, x0, x1 in flat:
            cuts = [x for x in xs if x0 - 1e-9 <= x <= x1 + 1e-9]
            for side in (1, -1):        # the face looks away from the axis (1) or at it (-1)
                spans = [(a, b) for a, b in zip(cuts, cuts[1:])
                         if self.inside((a + b) / 2, ny * (distance - side * E), nz * (distance - side * E))
                         and not self.inside((a + b) / 2, ny * (distance + side * E), nz * (distance + side * E))]
                if spans:
                    x = (spans[0][0] + spans[-1][1]) / 2
                    faces.append({'plane_normal': [0, side * ny, side * nz], 'centroid': [x, ny * distance, nz * distance]})
        edges = []
        if self.nose:
            half = self.values['hex_h'] / 2
            at = self.nose - math.sqrt(self.nose ** 2 - half ** 2)
            edges = [{'start': [self.nose, 0, half], 'mid': [at, 0, half], 'end': [self.nose, 0, half]}]
        used = [(a, b, r) for a, b in zip(xs, xs[1:]) for r in rs[1:]
                if any(self.inside((a + b) / 2, (r - E) * math.cos(t), (r - E) * math.sin(t)) for t in ANGLES)]
        lo, hi, top = min(u[0] for u in used), max(u[1] for u in used), max(u[2] for u in used)
        if self.nose:
            lo = 0
        return {'bodies': [{'closed': True, 'bbox': {'min': [lo, -top, -top], 'max': [hi, top, top]}}]}, faces, edges, [
            {'designation': name, 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': x, 'end': x + length} for name, x, length in self.threads]


def built(code):
    (design, reply), message = solidcraft(code)
    return Model(design, reply['configuration'])


def failures(part, reply):
    return [r[1] for r in checker.evaluate(part, *reply).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_values_typed_again_from_the_page(self):
        jj = cat.TABLES['jjppn']['4']
        self.assertEqual([jj[k] for k in ('tip_d', 'h', 'm', 'b', 'l1', 't', 'l', 'st', 'boss_d', 'pin_d', 'l2')], [3.5, 4.5, 2.5, 6, 19, 1, 15, 1, 3, 2.45, 7])
        tp = cat.TABLES['pjtp']['16-30']
        self.assertEqual([tp[k] for k in ('pin_d', 'l', 'l1', 'l2', 'w', 't', 'b')], [8, 125, 35, 8, 7, 5, 5])
        lh = cat.TABLES['pjlh']['10-10']
        self.assertEqual([lh[k] for k in ('pin_d', 'l1', 'l', 'b1', 'b2')], [4, 30, 38, 3, 4])
        hr = cat.TABLES['pjr']
        self.assertEqual({k: (r['h'], r['r'], r['l1'], r['l'], r['b']) for k, r in hr.items()},
                         {'10-5': (4, 2.2, 30, 30, 3), '10-10': (4, 2.2, 30, 43, 3), '12-5': (5, 2.9, 30, 30, 4), '12-10': (5, 2.9, 35, 43, 4),
                          '12-15': (5, 2.9, 35, 51, 4), '16-10': (7, 4.1, 35, 60, 5), '16-15': (7, 4.1, 35, 60, 5), '16-20': (7, 4.1, 35, 85, 5)})

    def test_the_rod_under_the_spring_is_scaled_not_taken_from_d1(self):
        self.assertEqual([cat.TABLES['jjppn'][k]['rod_d'] for k in ('2', '3', '4', '5')], [1.0, 1.7, 2.4, 2.9])
        part = python('JJPPN5-4.5')[0]
        rod = [data for _, kind, data in built('JJPPN5-4.5').steps if kind == 'cylinder' and math.isclose(2 * data[2], 2.9)]
        self.assertEqual([(a, b) for a, b, _ in rod], [(0, part.overall - 7)])

    def test_scaled_sizes_are_the_smallest_result_rounded_down(self):
        self.assertEqual([cat.TABLES['pjtp'][k]['end_d'] for k in ('12-15', '16-15', '20-15')], [9.0, 13.1, 16.4])
        self.assertEqual([cat.TABLES['pjlh'][k]['end_d'] for k in ('8-3', '10-5', '12-5')], [6.4, 8.4, 10.1])
        self.assertEqual([cat.TABLES['pjr'][k]['socket_h'] for k in ('10-5', '10-10', '12-10')], [1.4, 2.5, 2.9])


class Readers(unittest.TestCase):
    def sweep(self):
        for kind in ('PJLTP', 'PJHTP', 'PJLH', 'PJLR', 'PJHR'):
            for size in (6, 8, 10, 12, 16, 20):
                for stroke in (0, 3, 4, 5, 10, 12, 15, 20, 25, 30):
                    yield f'{kind}{size}-{stroke}'
        for size in (1, 2, 3, 4, 5, 6, 10):
            for d in ('1.5', '2.5', '3.5', '4.5', '5.5'):
                yield f'JJPPN{size}-{d}'
                yield f'JJPPN{size}-{d}-NT1'

    def test_both_readers_give_the_same_verdict_and_message(self):
        accepted = set()
        for code in self.sweep():
            part, message = python(code)
            got, other = solidcraft(code)
            self.assertEqual(message, other, code)
            if part:
                self.assertEqual(got[1]['properties']['part_number'], part.code)
                self.assertEqual(got[0], DESIGN[part.family], code)
                accepted.add(code)
        self.assertEqual(accepted, {c for c in codes() if not c.startswith('!')})

    def test_refusals_say_why_and_name_the_right_code(self):
        for code, words in (('JJPPN4-4.5', 'did you mean JJPPN4-3.5?'), ('JJPPN6-4.5', 'did you mean JJPPN5-4.5?'),
                            ('JJPPN2-1.5-NT1', 'NT1 is not modeled'), ('PJLTP10-15', 'M10 is not offered for PJLTP'),
                            ('PJLTP12-30', 'did you mean PJLTP12-20?'), ('PJLH8-10', 'did you mean PJLH8-5?'), ('PJLR12-20', 'did you mean PJLR12-15?'),
                            ('PJHR20-10', 'M20 is not offered')):
            for reader in (python, solidcraft):
                part, message = reader(code)
                self.assertIsNone(part, code)
                self.assertIn(words, message, code)


class Geometry(unittest.TestCase):
    def test_every_code_builds_and_passes_the_check(self):
        for code in codes():
            if code.startswith('!'):
                self.assertIsNone(python(code[1:])[0], code)
                continue
            self.assertEqual(failures(python(code)[0], built(code).reply()), [], code)

    def test_the_check_fails_for_the_mirror_image(self):
        for code in (c for c in codes() if not c.startswith('!')):
            part = python(code)[0]
            measurement, faces, edges, threads = built(code).reply()
            turn = lambda p: [part.overall - p[0], *p[1:]]
            faces = [dict(f, centroid=turn(f['centroid']), **({'plane_normal': [-f['plane_normal'][0], *f['plane_normal'][1:]]} if 'plane_normal' in f else {}))
                     for f in faces]
            edges = [{k: turn(p) for k, p in e.items()} for e in edges]
            threads = [dict(t, axis=[-1, 0, 0], axis_point=[part.overall, 0, 0]) for t in threads]
            self.assertNotEqual(failures(part, (measurement, faces, edges, threads)), [], code)

    def test_a_ball_nose_has_no_face_and_the_pin_wall_is_measured_by_area(self):
        # both as SolidCraft measured them: a round tip is no plane face, and a face's centroid is that of its area
        part = built('PJLR10-5').reply()
        self.assertNotIn(0, [f['centroid'][0] for f in part[1] if f.get('plane_normal', [0])[0] == -1])
        self.assertEqual(failures(GEN.parse('PJLR10-5'), part), [])
        flat_ended = (part[0], part[1] + [{'plane_normal': [-1, 0, 0], 'centroid': [0, 0, 0]}], *part[2:])
        self.assertIn('flat faces across the pin nose (it is a ball end)', failures(GEN.parse('PJLR10-5'), flat_ended))
        for code, area in (('PJLTP16-30', 713.5534),):       # SolidCraft's exact area of that face
            family = GEN.parse(code)
            self.assertAlmostEqual(checker.pin_wall_area(family, 0, family.values['stroke']), area, delta=.001)

    def test_the_nose_arc_joins_the_two_ends_of_the_cutter_outline(self):
        # naming the arc's own ends from the outline once closed it with a straight line from the tip: a cone, not the ball
        steps = steps_of('pjr-plunger')
        at = next(i for i, c in enumerate(steps) if c['command'] == 'sketch.arc.three_point')
        line, arc = steps[at - 1], steps[at]['params']
        self.assertEqual(line['command'], 'sketch.line')
        points = line['params']['points']
        self.assertEqual((points[0], points[-1]), (['nose_r', 'nose_r'], [0, 0]))
        self.assertEqual((arc['start'], arc['end']), (f'l{len(points) - 1}.end', 'l1.start'))

    def test_the_check_fails_for_swapped_letters(self):
        for code, a, b in (('JJPPN4-3.5', 'm', 'l2'), ('JJPPN4-3.5', 'l1', 'l'), ('JJPPN4-3.5', 'tip_d', 'boss_d'), ('PJLTP16-20', 'l', 'l1'),
                           ('PJLTP16-20', 'l2', 't'), ('PJLTP16-20', 'w', 'pin_d'), ('PJLH10-10', 'l', 'l1'), ('PJLH10-10', 'stroke', 'pin_d'),
                           ('PJLR16-20', 'h', 'b'), ('PJLR16-20', 'r', 'b'), ('PJLR16-20', 'l', 'l1')):
            part = python(code)[0]
            swapped = copy.deepcopy(part)
            swapped.values[a], swapped.values[b] = part.values[b], part.values[a]
            self.assertNotEqual(failures(swapped, built(code).reply()), [], (code, a, b))

    def test_one_thread_where_the_page_prints_coarse(self):
        for code in (c for c in codes() if not c.startswith('!')):
            part = python(code)[0]
            got = sorted(t[0] for t in built(code).threads)
            size = '%g' % part.values['size']
            want = {'pjtp': ['M%s' % size, part.values.get('tap')], 'pjr': ['M' + size], 'pjlh': [],
                    'jjppn': [] if size == '2' else ['M' + size]}[part.family]
            self.assertEqual(got, sorted(want), code)

    def test_a_thread_that_is_too_short_fails(self):
        """L1 of the body and L2 of the pin end are printed, PASS rows; the reach on the JJPPN sleeve is our drawing, a GAP row."""
        for code, name, start, stop, kind in (('PJLTP16-20', 'body thread, L1 long from the body face: M16 ', 20, 55, True),
                                              ('PJLTP16-20', 'thread in the pin end, L2 deep: M4 ', 0, 8, True),
                                              ('PJLR16-20', 'body thread, L1 long from the body face: M16 ', 20, 55, True),
                                              ('JJPPN4-3.5', 'thread over the M sleeve: M4 ', 28.5, 43.5, 'GAP')):
            part = python(code)[0]
            *rest, threads = built(code).reply()
            verdict = {r[1]: r[0] for r in checker.evaluate(part, *rest, threads).rows}
            low, high = [name + 'from x to x'] * 2 if kind == 'GAP' else (name + 'starts at x', name + 'ends at x')
            self.assertEqual((verdict[low], verdict[high]), (kind, kind), code)
            at = next(i for i, t in enumerate(threads) if (t['start'], t['end']) == (start, stop))
            for ends, bad in (((start, start + .1), {high}), ((start, stop - 1), {high}), ((start + 1, stop), {low}), ((start, stop + 1), {high})):
                cut = [dict(t, start=ends[0], end=ends[1]) if i == at else t for i, t in enumerate(threads)]
                self.assertEqual(set(failures(part, (*rest, cut))), bad, (code, ends))
            self.assertTrue(failures(part, (*rest, threads[:at] + threads[at + 1:])), code)

    def test_recipes_pass_the_static_checks(self):
        for design in DESIGN.values():
            steps = steps_of(design)
            self.assertEqual(recipe_units.check(steps)[0], [], design)
            self.assertLessEqual(sum(c['command'] == 'parameters.add' for c in steps), 64)


if __name__ == '__main__':
    unittest.main()
