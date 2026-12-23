"""MISUMI HBLBS5 family: the printed values, the evaluated recipes against the check, the two code readers. No CAD is built."""
import copy
import csv
import dataclasses
import functools
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.hblbs.bracket')
cat, checker = GEN.module('brackets'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
LINES = [l.split('#')[0].strip() for l in (GEN.dir / 'codes.txt').read_text().splitlines()]
CODES = [l for l in LINES if l and not l.startswith('!')]
REFUSED = [l[1:] for l in LINES if l.startswith('!')]
E = 1e-4


def value(text, names):
    return float(eval(str(text), {'__builtins__': {}}, names))


def arc_points(a, b, c, n=240):
    """Points of the arc from a over b to c."""
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    s, t, u = (p[0] ** 2 + p[1] ** 2 for p in (a, b, c))
    o = ((s * (b[1] - c[1]) + t * (c[1] - a[1]) + u * (a[1] - b[1])) / d, (s * (c[0] - b[0]) + t * (a[0] - c[0]) + u * (b[0] - a[0])) / d)
    r = math.dist(o, a)
    angle = lambda p: math.atan2(p[1] - o[1], p[0] - o[0])
    sweep = (angle(c) - angle(a)) % (2 * math.pi)
    if (angle(b) - angle(a)) % (2 * math.pi) > sweep:
        sweep -= 2 * math.pi
    points = [(o[0] + r * math.cos(angle(a) + sweep * i / n), o[1] + r * math.sin(angle(a) + sweep * i / n)) for i in range(n + 1)]
    return o, r, points


class Model:
    """The solids of one configuration of a recipe: point membership, then faces, threads and boxes like SolidCraft reports them."""

    def __init__(self, design, configuration, changes=None):
        steps = json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']
        row = next(c['params'] for c in steps if c['command'] == 'config.row' and c['params']['name'] == configuration)
        names = {}
        for c in steps:
            p = c['params']
            if c['command'] == 'parameters.add' and p['unit'] == 'mm':
                names[p['name']] = value(row['values'].get('param:' + p['name'], p['expression']), names)
        names.update(changes or {})
        off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
        self.bodies, self.threads, self.rounds, self.stations, sketches = {}, [], [], [set(), set(), set()], {}
        sketch = None
        for c in steps:
            kind, p = c['command'], c['params']
            at = lambda v: [value(x, names) for x in v]
            if p.get('name') in off and kind.startswith('solid.'):
                continue
            if kind == 'sketch.create':
                sketch = sketches[p['name']] = {'plane': {k: at(v) for k, v in p['plane'].items()}, 'points': [], 'corners': [], 'named': {}, 'arcs': [],
                                                'lines': 0}
            elif kind.startswith('sketch.') and kind != 'sketch.finish':
                self._draw(sketch, kind, p, at)
            elif kind == 'solid.extrude':
                self._apply(p, self._prism(sketches[p['sketch']], value(p['distance'], names)))
            elif kind == 'solid.box':
                low = at(p['corner'])
                high = [a + value(p[k], names) for a, k in zip(low, ('length', 'width', 'height'))]
                for i in range(3):
                    self.stations[i] |= {low[i], high[i]}
                self._apply(p, lambda q, low=low, high=high: all(a < x < b for a, x, b in zip(low, q, high)))
            elif kind in ('solid.cylinder', 'solid.cone'):
                axis, base, height = 'XYZ'.index(p['axis']), at(p['base']), value(p['height'], names)
                r = value(p['diameter'], names) / 2
                top = value(p.get('top_diameter', p['diameter']), names) / 2
                others = [i for i in range(3) if i != axis]
                self.stations[axis] |= {base[axis], base[axis] + height}
                if kind == 'solid.cylinder':
                    self.rounds.append((axis, base[others[0]], base[others[1]], r))
                    for i in others:
                        self.stations[i] |= {base[i] - r, base[i] + r}

                def inside(q, axis=axis, base=base, height=height, r=r, top=top, others=others):
                    along = q[axis] - base[axis]
                    return 0 < along < height and math.hypot(*(q[i] - base[i] for i in others)) < r + (top - r) * along / height
                self._apply(p, inside)
            elif kind == 'solid.thread':
                source = at(p['from'])
                point = at(p['faces'][0]['point'])
                axis = max(range(3), key=lambda i: abs(source[i]))
                body = p['faces'][0]['body']
                drill = next(r for r in self.rounds if r[0] == axis and abs(math.dist(
                    [point[i] for i in range(3) if i != axis], r[1:3]) - r[3]) < 1e-6)
                line = list(point)
                for i, v in zip([i for i in range(3) if i != axis], drill[1:3]):
                    line[i] = v
                # The bore starts where the material of the body begins, seen from `from`.
                line[axis] = point[axis]
                probe = list(point)
                probe[[i for i in range(3) if i != axis][0]] += E
                xs = [source[axis] + .001 * k for k in range(int((point[axis] - source[axis]) / .001) - 6000, int((point[axis] - source[axis]) / .001) + 1)
                      if source[axis] + .001 * k > point[axis] - 6]
                start = point[axis]
                for x in reversed(xs):
                    probe[axis] = x
                    if not self.inside(body, probe):
                        break
                    start = x
                start = round(start - .0005, 3)
                line[axis] = start
                direction = [0, 0, 0]
                direction[axis] = 1
                self.threads.append({'designation': p['designation'], 'axis_point': line, 'axis': direction, 'start': 0.0,
                                     'end': value(p['length'], names)})

    def _draw(self, sketch, kind, p, at):
        where = lambda v: sketch['named'][v] if isinstance(v, str) else tuple(at(v))
        if kind == 'sketch.line':
            points = [where(v) for v in p['points']]
            for a, b in zip(points, points[1:]):
                sketch['lines'] += 1
                sketch['named'].update({f"l{sketch['lines']}.start": a, f"l{sketch['lines']}.end": b})
            sketch['points'] += points
            sketch['corners'] += points
        else:
            a, m, b = (where(p[k]) for k in ('start', 'through', 'end'))
            o, r, points = arc_points(a, m, b)
            sketch['arcs'].append((o, r))
            sketch['named'].update({f"a{len(sketch['arcs'])}.start": a, f"a{len(sketch['arcs'])}.end": b})
            sketch['points'] += points

    def _prism(self, sketch, distance):
        origin, x, y = (sketch['plane'][k] for k in ('origin', 'x_dir', 'y_dir'))
        n = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]]
        points = [p for i, p in enumerate(sketch['points']) if i == 0 or math.dist(p, sketch['points'][i - 1]) > 1e-9]
        to3 = lambda u, v, w: [o + a * u + b * v + c * w for o, a, b, c in zip(origin, x, y, n)]
        for u, v in sketch['corners']:
            for q in (to3(u, v, 0), to3(u, v, distance)):
                for i in range(3):
                    self.stations[i].add(round(q[i], 6))
        axis = max(range(3), key=lambda i: abs(n[i]))
        for o, r in sketch['arcs']:
            c = to3(o[0], o[1], 0)
            others = [i for i in range(3) if i != axis]
            self.rounds.append((axis, c[others[0]], c[others[1]], r))

        def inside(q):
            d = [a - o for a, o in zip(q, origin)]
            u, v, w = (sum(a * b for a, b in zip(d, e)) for e in (x, y, n))
            if not 0 < w < distance:
                return False
            hit = False
            for (u0, v0), (u1, v1) in zip(points, points[1:] + points[:1]):
                if (v0 > v) != (v1 > v) and u < u0 + (v - v0) * (u1 - u0) / (v1 - v0):
                    hit = not hit
            return hit
        return inside

    def _apply(self, p, solid):
        if p.get('operation') == 'new':
            self.bodies[p['body_name']] = [(False, solid)]
            return
        for name in p['targets']:
            self.bodies[name].append((p['operation'] == 'cut', solid))

    def inside(self, body, q):
        state = False
        for cut, solid in self.bodies[body]:
            if solid(q):
                state = not cut
        return state

    def across(self, name, axis, at, a, b):
        i, j = [k for k in range(3) if k != axis]
        q = [0, 0, 0]
        q[i], q[j] = a, b
        out = []
        for step in (-E, E):
            q[axis] = at + step
            out.append(self.inside(name, q))
        return out

    def measure(self):
        faces, bodies = {}, []
        for name in self.bodies:
            stations = [sorted({round(v, 6) for v in s}) for s in self.stations]
            samples = [[(a + b) / 2 + 1.7e-3 for a, b in zip(s, s[1:])] for s in stations]
            out, spans = [], [[], [], []]
            for axis in range(3):
                i, j = [k for k in range(3) if k != axis]
                for at in stations[axis]:
                    patch = []
                    for a in samples[i]:
                        for b in samples[j]:
                            low, high = self.across(name, axis, at, a, b)
                            if low or high:
                                spans[axis].append(at)
                            # A flat face holds over a patch; a round wall only touches the plane along a line.
                            if low != high and all(len(set(self.across(name, axis, at, a + da, b + db))) == 2
                                                   for da, db in ((.05, 0), (0, .05), (-.05, -.05))):
                                patch.append((a, b))
                    # One face on each side of x = 0 (the sides of a part), with a centroid from the sampled points.
                    for part in ([q for q in patch if q[0] < 0], [q for q in patch if q[0] >= 0]) if axis else (patch,):
                        if part:
                            center = [0, 0, 0]
                            center[axis] = at
                            center[i], center[j] = (sum(q[k] for q in part) / len(part) for k in (0, 1))
                            out.append({'plane_normal': [int(k == axis) for k in range(3)], 'centroid': center})
            for axis, first, second, r in self.rounds:
                i, j = [k for k in range(3) if k != axis]
                s = stations[axis]

                def differs(at, angle):
                    q = [0, 0, 0]
                    q[axis] = at
                    seen = []
                    for radius in (r - E, r + E):
                        q[i], q[j] = first + radius * math.cos(angle), second + radius * math.sin(angle)
                        seen.append(self.inside(name, q))
                    return seen[0] != seen[1]
                if any(all(differs((a + b) / 2, math.radians(k + turn) + .013) for turn in (0, 10, 20)) for a, b in zip(s, s[1:]) for k in range(0, 360, 5)):
                    origin = [0, 0, 0]
                    origin[i], origin[j] = first, second
                    out.append({'cylinder': {'axis': [int(k == axis) for k in range(3)], 'origin': origin, 'radius': r}})
            faces[name] = out
            bodies.append({'name': name, 'closed': True, 'bbox': {'min': [min(s) for s in spans], 'max': [max(s) for s in spans]}})
        return {'bodies': bodies}, faces


@functools.lru_cache(None)
def _built(code, changes):
    part = cat.parse(code)
    model = Model(part.design, part.config, dict(changes))
    measurement, faces = model.measure()
    edges = []
    if part.design == 'hblbs-pivot':
        for axis, y, z, r in model.rounds:
            if axis != 0:
                continue
            for x in sorted(model.stations[0]):
                def corner(angle):
                    a, b, c, d = (model.inside('Main', [x + dx, y + (r + dr) * math.cos(angle), z + (r + dr) * math.sin(angle)])
                                  for dr in (-E, E) for dx in (-E, E))
                    return not (a == b == c == d or a == b and c == d or a == c and b == d)
                if all(corner(angle) for angle in (1.2, 1.9, 4.7)):
                    edges.append({k: [x, y + r * math.cos(a), z + r * math.sin(a)] for k, a in (('start', 1.2), ('mid', 1.9), ('end', 4.7))})
        v = part.values
        d = dict(changes).get('sink_d', v['sink_d'])
        z = v['plate_h']
        if model.inside('Main', [v['pivot'] + d / 2 + .01, 0, z - .001]) and not model.inside('Main', [v['pivot'] + d / 2 - .01, 0, z - .001]):
            edges += [{'start': [v['pivot'] + d / 2, 0, z], 'mid': [v['pivot'], d / 2, z], 'end': [v['pivot'] - d / 2, 0, z]}]
    return measurement, faces, model.threads, edges


def built(code, **changes):
    return copy.deepcopy(_built(code, tuple(sorted(changes.items()))))


def failures(code, reply):
    return [r[1] for r in checker.evaluate(cat.parse(code), *reply).rows if not r[0]]


class Printed(unittest.TestCase):
    def test_values_typed_from_the_page(self):
        short, long = (cat.parse(c).values for c in ('HBLBS5', 'HBLBSL5'))
        self.assertEqual([short[k] for k in ('leg', 'width', 'tongue_w', 'thick', 'hole1')], [23, 10, 5.9, 5.5, 15])
        self.assertEqual([long[k] for k in ('leg', 'width', 'tongue_w', 'hole1', 'pitch')], [33, 10, 5.9, 15, 10])
        sheet = cat.parse('HBLPBS5').values
        self.assertEqual([sheet[k] for k in ('leg', 'width', 'neck_w', 'neck_len', 'thick', 'hole1')], [23, 9, 5.5, 6, 2.3, 15])
        post = cat.parse('HABLBS5').values
        self.assertEqual([post[k] for k in ('leg', 'width', 'end_t', 'end_len', 'mid_t', 'back', 'round_in', 'round_out')],
                         [27, 6, 2, 15, 5.8, 5.8, 1, 1])
        self.assertEqual([post[k] for k in ('nut_w', 'nut_top_w', 'nut_len', 'nut_h', 'nut_step')], [7.8, 5.8, 15, 3, 1.6])
        pivot = cat.parse('HBLTBA20').values
        self.assertEqual([pivot[k] for k in ('plate_w', 'plate_h', 'plate_t', 'reach', 'pivot', 'end_r', 'top_t', 'gap', 'low_t')],
                         [20, 20, 6, 23, 17, 10, 2.4, 7.8, 7.3])
        self.assertEqual([pivot[k] for k in ('gap_r', 'end_low_r', 'bore_d', 'cbore_d', 'cbore_from', 'rib_h', 'rib_len', 'rib_span',
                                             'rib_gap')], [4, 3, 5.5, 8.7, 2.2, 0.8, 3, 5.8, 2])

    def test_scaled_tongue_takes_the_smallest_scale_of_its_drawing(self):
        # HBLBS5 draws the tongue 2.70 pt and the printed 23 37.8 pt: 1.64 mm. HBLBSL5 draws 2.14 pt and 10 as 12.34 pt: 1.73 mm.
        self.assertEqual([cat.parse(c).values['tongue'] for c in ('HBLBS5', 'HBLBSL5')], [1.6, 1.7])
        # The inner radius of HBLBS5 sets back 3.60 pt at 37.8 pt for 23: 2.19 mm.
        self.assertEqual(cat.parse('HBLBS5').values['fillet'], 2.1)
        # HBLPBS5, 31.94 pt for 23: the bend sets back 1.33 to 1.39 pt outside and 0.70 pt inside.
        self.assertEqual([cat.parse('HBLPBS5').values[k] for k in ('bend_out', 'bend_in')], [0.9, 0.5])

    def test_mass_and_load(self):
        rows = {r['key']: r for r in csv.DictReader((GEN.dir / 'data/types.csv').open())}
        self.assertEqual({k: (r['mass_g'], r['load_n']) for k, r in rows.items()},
                         {'HBLBS5': ('11', '196'), 'SHBLBS5': ('11', '196'), 'HBLBSL5': ('17', '274'), 'SHBLBSL5': ('17', '274'),
                          'HBLPBS5': ('6', '190'), 'HABLBS5': ('11', '190'), 'HBLTBA20': ('10.8', ''), 'HBLTBBN20': ('10.8', '')})


class Check(unittest.TestCase):
    def test_every_code_passes(self):
        for code in CODES:
            with self.subTest(code=code):
                self.assertEqual(failures(code, built(code)), [])

    def test_swapped_or_wrong_values_fail(self):
        cases = [('HBLBS5', dict(tongue=2.1)), ('HBLBS5', dict(tongue_w=5.5)), ('HBLBS5', dict(thick=4.9)),
                 ('HBLBS5', dict(flange_len=15)), ('HBLBSL5', dict(pitch=12)), ('HBLBSL5', dict(fillet=2.2)),
                 ('HBLPBS5', dict(neck_w=4.5)), ('HBLPBS5', dict(neck_len=4.5)), ('HBLPBS5', dict(bend_in=1.0, bend_out=0.4)),
                 ('HABLBS5', dict(end_t=1.6)), ('HABLBS5', dict(mid_t=6, back=5.8)), ('HABLBS5', dict(nut_w=5.8, nut_top_w=7.8)),
                 ('HABLBS5', dict(nut_step=1.4)), ('HBLTBA20', dict(top_t=7.3, low_t=2.4)), ('HBLTBA20', dict(rib_span=8.7)),
                 ('HBLTBA20', dict(bore_d=8.7, cbore_d=5.5)), ('HBLTBA20', dict(pivot=15)), ('HBLTBA20', dict(sink_d=7))]
        for code, changes in cases:
            with self.subTest(code=code, changes=changes):
                self.assertTrue(failures(code, built(code, **changes)))

    def test_a_mirrored_free_angle_bracket_fails(self):
        measurement, faces, threads, edges = built('HBLTBA20')
        for axis in (0, 2):
            with self.subTest(axis=axis):
                m, f, t = copy.deepcopy((measurement, faces, threads))
                top = 20 if axis == 2 else 0
                for body in m['bodies']:
                    low, high = body['bbox']['min'][axis], body['bbox']['max'][axis]
                    body['bbox']['min'][axis], body['bbox']['max'][axis] = top - high, top - low
                for face in f['Main']:
                    for key in ('centroid',):
                        if key in face:
                            face[key][axis] = top - face[key][axis]
                    if 'cylinder' in face:
                        face['cylinder']['origin'][axis] = top - face['cylinder']['origin'][axis]
                for thread in t:
                    thread['axis_point'][axis] = top - thread['axis_point'][axis]
                    thread['axis'][axis] = -thread['axis'][axis]
                self.assertTrue(failures('HBLTBA20', (m, f, t, edges)))

    def test_missing_thread_and_extra_face_fail(self):
        measurement, faces, threads, edges = built('HBLBS5')
        self.assertTrue(failures('HBLBS5', (measurement, faces, threads[1:], edges)))
        faces['Main'].append({'plane_normal': [1, 0, 0], 'centroid': [1.0, 0, 0]})
        self.assertIn('Main: no other flat face across an axis', failures('HBLBS5', (measurement, faces, threads, edges)))

    def test_nothing_that_rests_on_a_scaled_value_passes(self):
        for code, part_of_name in (('HBLBS5', 'back face of the side flanges'), ('HBLBSL5', 'inner face (Y)'), ('HBLPBS5', 'inner bend radius'),
                                   ('HBLTBA20', 'top of the threaded wall'), ('HBLTBA20', 'opening side'), ('HBLTBA20', 'countersink mouth'),
                                   ('HBLTBA20', 'pivot hole'), ('HBLTBA20', 'thread pivot M4, to')):
            with self.subTest(code=code, row=part_of_name):
                found = [r[0] for r in checker.evaluate(cat.parse(code), *built(code)).rows if part_of_name in r[1]]
                self.assertTrue(found)
                self.assertEqual(set(found), {'GAP'})
        printed = {r[1]: r[0] for r in checker.evaluate(cat.parse('HBLBS5'), *built('HBLBS5')).rows}
        self.assertIs(printed['Main: inner face (Y) at Y = 5.5'], True)

    def test_scaled_values_are_gaps(self):
        for code in CODES:
            part = cat.parse(code)
            rows = checker.evaluate(part, *built(code)).rows
            gaps = {r[1] for r in rows if r[0] == 'GAP'}
            self.assertTrue(set(checker.SCALED[part.design]) <= gaps)


def rhai(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return design, message


class Readers(unittest.TestCase):
    def message(self, code):
        with self.assertRaises(ValueError) as caught:
            cat.parse(code)
        design, text = rhai(code)
        if design is None:
            self.assertEqual(text, str(caught.exception))
        return str(caught.exception)

    def test_every_code_is_read_alike(self):
        for code in CODES:
            with self.subTest(code=code):
                part = cat.parse(code)
                self.assertEqual(part.code, code)
                design, _ = rhai(code)
                self.assertEqual(design, part.design)
                result = READERS[design].parse(code)[0]
                self.assertEqual(result['configuration'], part.config)
                self.assertEqual(result['properties']['part_number'], code)
                self.assertEqual(result['properties']['material'], part.material)

    def test_refusals_are_read_alike(self):
        for code in REFUSED:
            with self.subTest(code=code):
                design, _ = rhai(code)
                self.assertIsNone(design)
                with self.assertRaises(ValueError):
                    cat.parse(code)

    def test_reasons(self):
        self.assertIn('opposite sides', self.message('HBLTBBN20'))
        self.assertIn('opposite sides', self.message('HBLTBBN20-SET'))
        self.assertIn('did you mean HBLTBA20-SET1?', self.message('HBLTBA20-SET'))
        self.assertIn('did you mean HBLTBA20-SET2?', self.message('HBLTBA20-SET3'))
        self.assertIn('did you mean HBLTBA20-SET1?', self.message('HBLTBA20SET1'))
        self.assertIn('printed: SET1, SET2', self.message('HBLTBA20-SET4'))
        self.assertIn('no alteration is printed', self.message('HBLBS5-SET'))


if __name__ == '__main__':
    unittest.main()
