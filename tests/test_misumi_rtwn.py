"""MISUMI retaining rings, hair pins and cotter pins: the printed cells, both code readers, the recipe geometry and the checker."""
import copy
import dataclasses
import importlib
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/rtwn/ring-and-pin'
sys.path.insert(0, str(ROOT))
from runtime import registry                                  # noqa: E402
from runtime.check import GAP                                 # noqa: E402
from tests import rhai_reader                                 # noqa: E402

generator = [g for g in registry.generators() if g.id == 'misumi.rtwn.ring-and-pin'][0]
cat = generator.module('catalogue')
checker = generator.module('check')


def valid_codes():
    lines = (l.split('#')[0].strip() for l in (GEN / 'codes.txt').read_text().splitlines())
    return [l for l in lines if l and not l.startswith('!')]


def recipe(design):
    return json.loads((GEN / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def value(expression, names):
    if isinstance(expression, (int, float)):
        return float(expression)
    return float(eval(expression, {'__builtins__': {}, 'sqrt': math.sqrt}, names))


def row_names(part):
    commands = recipe(part.design)
    names = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
    row = [c for c in commands if c['command'] == 'config.row' and c['params']['name'] == part.size][0]
    names.update({k[6:]: v for k, v in row['params']['values'].items()})
    out = {k: float(v) for k, v in names.items() if k not in ('part_type', 'size_code')}
    if part.design == 'cotter-pin':
        out['L'] = part.length
    return out, commands


def cylinder(axis, origin, radius):
    return {'cylinder': {'axis': axis, 'origin': origin, 'radius': radius}}


def plane(normal, centroid):
    return {'plane_normal': normal, 'centroid': centroid}


def built(part, flip_y=False):
    """The faces and bounding box the recipe's commands stand for, worked out from the recipe alone."""
    names, commands = row_names(part)
    v = lambda e: value(e, names)
    faces = []
    if part.design == 'internal-ring':
        by = {c['params']['name']: c['params'] for c in commands if c['command'].startswith('solid.')}
        for key in ('RingDisc', 'RingBore', 'EarLeft', 'EarRight', 'HoleLeft', 'HoleRight'):
            p = by[key]
            faces.append(cylinder([0, 0, 1], [v(p['base'][0]), v(p['base'][1]), 0], v(p['diameter']) / 2))
        r, gap = v('d3/2'), v('gap')
        lo, hi = [-r, -math.sqrt(r * r - gap * gap / 4), 0], [r, r, v('t')]
    elif part.design == 'cotter-pin':
        points = {}
        for c in commands:
            p = c['params']
            if c['command'] == 'sketch.line' and p['ids'][0] in ('i1', 'i2'):
                a, b = [[v(x) for x in q] for q in p['points']]
                run, rise = b[0] - a[0], b[1] - a[1]
                size = math.hypot(run, rise)
                faces.append(plane([rise / size, -run / size, 0], [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0]))
        d, a, long, c, b = names['wire_d'], names['a'], names['L'], names['c'], names['b']
        faces.append(cylinder([1, 0, 0], [0, 0, 0], d / 2))
        faces.append(plane([1, 0, 0], [long, d / 5, 0]))
        faces.append(plane([1, 0, 0], [long + a, -d / 5, 0]))
        lo, hi = [-b, -c / 2, -d / 2], [long + a, c / 2, d / 2]
    else:
        wire = names['wire_d']
        low, high = [1e9, 1e9], [-1e9, -1e9]

        def grow(x, y):
            low[0], low[1] = min(low[0], x - wire / 2), min(low[1], y - wire / 2)
            high[0], high[1] = max(high[0], x + wire / 2), max(high[1], y + wire / 2)
        for c in commands:
            p = c['params']
            if c['command'] == 'sketch.line':
                (ax, ay), (bx, by_) = [[v(x) for x in q] for q in p['points']]
                run, rise = bx - ax, by_ - ay
                axis = [run / math.hypot(run, rise), rise / math.hypot(run, rise), 0]
                faces.append(cylinder(axis, [ax, ay, 0], wire / 2))
                if p['ids'] == ['leg']:
                    faces.append(plane([1, 0, 0], [ax, ay, 0]))
                    low[1], high[0] = min(low[1], ay - wire / 2), max(high[0], ax)
                if p['ids'] == ['tail']:
                    faces.append(plane(axis, [bx, by_, 0]))
                    grow_x = bx + wire / 2 * abs(axis[1])
                    high[0] = max(high[0], grow_x)
            elif c['command'] == 'sketch.arc.center_point':
                centre = [v(x) for x in p['center']]
                ends = [[v(x) for x in p[k]] for k in ('start', 'end')]
                radius = math.dist(centre, ends[0])
                faces.append({'torus': {'center': [*centre, 0], 'axis': [0, 0, 1], 'major': radius, 'minor': wire / 2}})
                if p.get('clockwise'):
                    ends.reverse()
                first, last = (math.atan2(e[1] - centre[1], e[0] - centre[0]) for e in ends)
                sweep = (last - first) % math.tau
                for i in range(721):
                    t = first + sweep * i / 720
                    x, y = centre[0] + radius * math.cos(t), centre[1] + radius * math.sin(t)
                    low[0], low[1], high[1] = min(low[0], x - wire / 2), min(low[1], y - wire / 2), max(high[1], y + wire / 2)
        lo, hi = [low[0], low[1], -wire / 2], [high[0], high[1], wire / 2]
    if flip_y:
        for f in faces:
            for key in ('cylinder', 'torus'):
                if key in f:
                    spot = 'origin' if key == 'cylinder' else 'center'
                    f[key][spot] = [f[key][spot][0], -f[key][spot][1], f[key][spot][2]]
            if 'plane_normal' in f:
                for spot in ('plane_normal', 'centroid'):
                    f[spot] = [f[spot][0], -f[spot][1], f[spot][2]]
        lo, hi = [lo[0], -hi[1], lo[2]], [hi[0], -lo[1], hi[2]]
    return {'bodies': [{'closed': True, 'bbox': {'min': lo, 'max': hi}}]}, faces


def failed(part, shape):
    rows = checker.evaluate(part, *shape)
    return [r[1] for r in rows.rows if r[0] is not GAP and r[0] != GAP and not r[0]]


class Tables(unittest.TestCase):
    def test_printed_cells_read_from_the_page(self):
        ring = cat.TABLES['internal-ring']
        self.assertEqual(len(ring), 31)
        for size, cells in {'10': (10.7, 1, 1.5, 2.8, 1.2, 10.4), '26': (27.9, 1.2, 3, 4.6, 2, 27.2),
                            '47': (50.5, 1.75, 4.5, 6.1, 2.5, 49.5), '72': (76.5, 2.5, 6.6, 7.4, 2.5, 75),
                            '80': (85.5, 2.5, 7, 8, 2.5, 83.5)}.items():
            self.assertEqual(tuple(ring[size][k] for k in ('d3', 't', 'b', 'a', 'd0', 'd2')), cells, size)
        self.assertEqual([cat.TABLES['cotter-pin'][k]['L_list'] for k in ('0.8', '2.5', '4', '5')], ['8|10|12', '15|20', '20|25', '35'])
        self.assertEqual(sum(len(r['L_list'].split('|')) for r in cat.TABLES['cotter-pin'].values()), 20)


class Readers(unittest.TestCase):
    def test_every_code_is_read_alike(self):
        codes = valid_codes()
        self.assertEqual(len(codes), 118)
        for code in codes:
            part = cat.parse(code)
            self.assertEqual(rhai_reader.read(GEN, code), (part.design, None), code)

    def test_refusals_say_the_same_and_name_the_near_code(self):
        wanted = {'RTWN18': 'did you mean RTWN17 or RTWN19?', 'RTWS90': 'did you mean RTWS80?', 'RTWN20.0': 'did you mean RTWN20?',
                  'RNPN4': 'did you mean RNPN6?', 'JNPN7': 'did you mean JNPN6 or JNPN8?', 'NPN2': 'NPN2-12 or NPN2-15',
                  'NPN2-20': 'did you mean NPN2-15?', 'NSPN3.220': 'did you mean NSPN3.2-20?', 'NPN6-35': 'did you mean NPN5?'}
        for code, text in wanted.items():
            with self.assertRaises(ValueError, msg=code) as refused:
                cat.parse(code)
            self.assertIn(text, str(refused.exception), code)
            self.assertEqual(rhai_reader.read(GEN, code), (None, str(refused.exception)), code)
        with self.assertRaises(ValueError):
            cat.parse('RTWN20-1')


class Recipes(unittest.TestCase):
    def test_every_code_built_from_the_recipe_passes_the_check(self):
        for code in valid_codes():
            part = cat.parse(code)
            self.assertEqual(failed(part, built(part)), [], code)

    def test_the_path_is_one_tangent_chain(self):
        for code in [c for c in valid_codes() if c.startswith(('RNPN', 'JNPN'))]:
            part = cat.parse(code)
            names, commands = row_names(part)
            curves = []
            for c in commands:
                p = c['params']
                if c['command'] == 'sketch.line':
                    a, b = [[value(x, names) for x in q] for q in p['points']]
                    u = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
                    curves.append((p['ids'][0], a, b, u, u))
                elif c['command'] == 'sketch.arc.center_point':
                    o, a, b = [[value(x, names) for x in p[k]] for k in ('center', 'start', 'end')]
                    self.assertAlmostEqual(math.dist(o, a), math.dist(o, b), 6, code)
                    self.assertGreater(math.dist(o, a), names['wire_d'] / 2, code)
                    turn = -1 if p.get('clockwise') else 1
                    head = lambda q: (-turn * (q[1] - o[1]) / math.dist(o, q), turn * (q[0] - o[0]) / math.dist(o, q))
                    curves.append((p['id'], a, b, head(a), head(b)))
            path = [c for c in commands if c['command'] == 'solid.pipe'][0]['params']['path']
            drawn = [c[0] for c in curves]
            self.assertIn(path, (drawn, drawn[::-1]), code)    # one chain, swept from either end
            for one, two in zip(curves, curves[1:]):
                self.assertLess(math.dist(one[2], two[1]), 1e-6, (code, one[0], two[0]))
                self.assertGreater(one[4][0] * two[3][0] + one[4][1] * two[3][1], 1 - 1e-6, (code, one[0], two[0]))

    def test_the_first_valley_nearly_touches_the_leg(self):
        # p.2460: the underside of the first valley is 32 px above the leg where h is 416 px (S, under the second valley, is 72 px).
        for part in [cat.parse(c) for c in valid_codes() if c.startswith('JNPN')]:
            names, commands = row_names(part)
            gap = max(0.1, math.floor(32 / 416 * part.dims['h'] * 10 + 1e-9) / 10)
            self.assertEqual(part.scaled['valley1_gap'], gap, part.code)
            self.assertLess(gap, part.dims['S'], part.code)
            valley = [c['params'] for c in commands if c['command'] == 'sketch.arc.center_point' and c['params']['id'] == 'valley1'][0]
            centre = [value(x, names) for x in valley['center']]
            radius = math.dist(centre, [value(x, names) for x in valley['start']])
            wire = names['wire_d']
            self.assertAlmostEqual(centre[1] - radius - wire / 2 - wire / 2, gap, 6, part.code)

    def test_ring_ears_and_holes_stay_clear(self):
        for part in [cat.parse(c) for c in valid_codes() if c.startswith('RTWN')]:
            names, _ = row_names(part)
            d, gap = part.dims, names['gap']
            self.assertEqual(gap, math.floor(d['d3'] * 68 / 292 * 10 + 1e-9) / 10, part.code)
            self.assertGreater(0.405 * d['a'], d['d0'] / 2, part.code)         # the hole stays clear of the opening
            self.assertGreater(d['b'], 0.1 * d['a'], part.code)                # the ear reaches the band


class Checker(unittest.TestCase):
    def test_a_mirrored_part_fails(self):
        for code in ('RTWN20', 'NPN2-15', 'RNPN8', 'JNSPN8'):
            part = cat.parse(code)
            self.assertNotEqual(failed(part, built(part, flip_y=True)), [], code)

    def test_a_ring_no_wider_than_its_groove_fails(self):
        part = cat.parse('RTWN20')
        shape = built(part)
        wide = dataclasses.replace(part, dims=dict(part.dims, d2=part.dims['d3'] + 1))
        self.assertIn('free diameter d3 stands proud of the groove diameter d2', failed(wide, shape))

    def test_a_straight_leg_returned_as_a_spline_is_measured(self):
        part = cat.parse('RNPN12')
        box, faces = built(part)
        leg = next(f for f in faces if 'cylinder' in f and f['cylinder']['axis'][0] < -.999)
        end = box['bodies'][0]['bbox']['max'][0]
        wire, y = 2 * leg['cylinder']['radius'], leg['cylinder']['origin'][1]
        length = leg['cylinder']['origin'][0]
        self.assertAlmostEqual(length, end)
        tube = {'surface_type': 'spline', 'centroid': [end - length / 2, y, 0], 'area': math.pi * wire * length}
        others = [f for f in faces if f is not leg and not ('cylinder' in f)]
        self.assertEqual(failed(part, (box, others + [tube])), [])
        thin = dict(tube, area=0.9 * tube['area'])
        self.assertIn('one straight leg along X', failed(part, (box, others + [thin])))
        short = dict(tube, centroid=[end - (length - 1) / 2, y, 0], area=math.pi * wire * (length - 1))
        self.assertIn('one straight leg along X', failed(part, (box, others + [short])))
        turned = dict(tube, centroid=[end - length / 2, y + length / 2 * math.sin(math.radians(1)), 0])
        self.assertIn('one straight leg along X', failed(part, (box, others + [turned])))

    def test_swapped_letters_fail(self):
        swaps = {'RTWN20': [('b', 'a'), ('d3', 'd2'), ('t', 'd0')], 'NPN2-15': [('a', 'b'), ('b', 'c'), ('d', 'c')],
                 'RNPN8': [('L1', 'L2'), ('h', 'R'), ('L', 'L1')], 'JNPN8': [('S', 'h'), ('d1', 'R'), ('L2', 'S')]}
        for code, pairs in swaps.items():
            part = cat.parse(code)
            shape = built(part)
            for one, two in pairs:
                dims = dict(part.dims)
                dims[one], dims[two] = dims[two], dims[one]
                self.assertNotEqual(failed(dataclasses.replace(part, dims=dims), shape), [], (code, one, two))


if __name__ == '__main__':
    unittest.main()
