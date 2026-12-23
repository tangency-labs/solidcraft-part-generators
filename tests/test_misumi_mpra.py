"""MISUMI oil-free bushing pillow blocks: the printed values, the check on the recipes' own shapes, the two code readers."""
import csv
import functools
import itertools
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import fieldtemplate, recipe_static, registry
from tests import rhai_reader

ID = 'misumi.mpra.pillow-block'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker, tables = GEN.module('catalogue'), GEN.module('check'), GEN.module('tables')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / 'parametric' / d / f'{d}.recipe.json').read_text())['commands'] for d in tables.DESIGNS}

# 2019 US p.456, typed from the page. d -> D, L, L1, S, H, T, d1, d2, t, P.C.D., K, F, A. None: a printed dash.
FLANGED = {6: (15, 21, 5, 15, 32, 5, 3.5, 6, 3.1, 23, 23, None, 23), 8: (17, 26, 5, 20, 34, 5, 3.5, 6, 3.1, 25, 25, None, 25),
           10: (20, 32, 5, 25, 39, 6, 4.5, 7.5, 4.1, 29, 29, None, 29), 12: (24, 32, 10, 25, 44, 6, 4.5, 7.5, 4.1, 34, 34, None, 34),
           13: (26, 32, 10, 25, 46, 6, 4.5, 7.5, 4.1, 36, 36, None, 36), 16: (30, 37, 10, 30, 50, 6, 4.5, 7.5, 4.1, 40, 40, 26, 30),
           20: (36, 42, 10, 35, 62, 8, 5.5, 9, 5.1, 48, 48, 30, 38), 25: (42, 57, 10, 50, 68, 8, 5.5, 9, 5.1, 54, 54, 36, 40),
           30: (48, 67, 10, 60, 78, 10, 6.6, 11, 6.1, 62, 62, 40, 48)}
# d -> h, W, H, L, L1, L2, ell, S, M1, M2, d1, t, screw
TALL = {6: (14, 16, 22, 22, 6, 14, 5, 15, 3, 4, 6, 5, 3), 8: (16, 20, 26, 27, 11, 19, 5, 20, 3, 4, 6, 5, 3),
        10: (19, 26, 32, 37, 17, 27, 6, 30, 5, 5, 8, 6, 4), 12: (20, 28, 34, 37, 17, 27, 6, 30, 5, 5, 8, 6, 4),
        13: (25, 30, 43, 37, 14, 26, 7, 30, 6, 6, 9, 7, 5), 16: (27, 36, 49, 47, 24, 36, 7, 40, 6, 6, 9, 7, 5),
        20: (31, 42, 54, 57, 28, 44, 8, 50, 8, 8, 11, 8, 6), 25: (37, 52, 65, 67, 30, 50, 9, 60, 10, 10, 14, 10, 8),
        30: (40, 58, 71, 67, 30, 50, 9, 60, 10, 10, 14, 10, 8)}
# p.457. dr -> h, W, H, D, L single and double, L1, L2, S, T, M1, M2, d, t, screw
TALL_COMPACT = {10: (17, 20, 26, 15, 37, 62, 13, 36, 25, 50, 24.8, 49.6, 5, 6, 5, 8, 6, 4),
                12: (18, 22, 28, 17, 37, 62, 14, 36, 26, 50, 24.8, 49.6, 5, 6, 5, 8, 6, 4),
                16: (21, 28, 35, 22.2, 42, 78, 15, 52, 28, 65, 29.8, 59.6, 5.5, 6, 6, 9, 7, 4),
                20: (24, 34, 40, 26, 48, 85, 21, 58, 34, 70, 34.8, 69.6, 5.5, 6, 6, 9, 7, 4),
                25: (30, 42, 50, 32, 56, 120, 25, 80, 42, 100, 49.8, 99.6, 8, 8, 8, 11, 8, 6),
                30: (33, 48, 57, 37, 68, 128, 37, 90, 54, 110, 59.8, 119.6, 8, 8, 8, 11, 8, 6)}
# dr -> h, W, H, D, L, L1 and S single and double, W1, W2, M, d, d1, t, h1, A, C
WIDE_COMPACT = {10: (10, 30, 19, 15, 32, 56, 22, 46, 24.8, 49.6, 22, 4, 5, 4.3, 8, 12, 4, 15, 5),
                12: (11, 34, 21, 17, 34, 58, 24, 48, 24.8, 49.6, 24, 5, 5, 4.3, 8, 12, 5, 15, 5),
                16: (14, 40, 27, 22.2, 42, 68, 32, 58, 29.8, 59.6, 30, 5, 5, 4.3, 8, 12, 7, 20, 6),
                20: (17, 46, 33, 26, 48, 78, 32, 66, 34.8, 69.6, 36, 5, 6, 5.1, 9, 12, 9, 20, 7),
                25: (20, 54, 39, 32, 62, 110, 42, 92, 49.8, 99.6, 42, 6, 8, 7, 11, 18, 11, 30, 8),
                30: (24, 58, 47, 37, 70, 128, 50, 110, 59.8, 119.6, 46, 6, 8, 7, 11, 18, 13, 30, 10)}
COLUMNS = {'round': 'D L L1 S H T d1 d2 t PCD K F A', 'tall': 'h W H L L1 L2 ell S M1 M2 d1 t screw',
           'tall_compact': 'h W H D L_single L_double L1_single L1_double L2_single L2_double S_single S_double T M1 M2 d t screw',
           'wide_compact': 'h W H D L_single L_double L1_single L1_double S_single S_double W1 W2 M d d1 t h1 A C'}
PRINTED = {'round': FLANGED, 'tall': TALL, 'tall_compact': TALL_COMPACT, 'wide_compact': WIDE_COMPACT}
STEEL, COMPACT = ('MPRA', 'MPSA', 'MPCA', 'MPBA'), ('MHCTS', 'MHCTS-S', 'MHCTW', 'MHCTW-S', 'MHCAS', 'MHCAS-S', 'MHCAW', 'MHCAW-S')
OFFERED = {**{t: tuple(FLANGED) for t in STEEL}, **{t: tuple(WIDE_COMPACT) for t in COMPACT}}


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


def offered():
    return [f'{typ}{size}' for typ, sizes in OFFERED.items() for size in sizes]


def design_of(code):
    return next(d for d, family in tables.DESIGNS.items() if family == GEN.parse(code).family)


# ---- the recipe followed by calculation ----

OTHERS = ((1, 2), (0, 2), (0, 1))
compiled = functools.lru_cache(None)(lambda text: compile(text, text, 'eval'))


class Solid:
    """One design at one set of parameter values: its steps as numbers, and whether a point lies in a body."""

    def __init__(self, design, values, off=()):
        commands, self.v = RECIPES[design], values
        self.steps, self.threads, points = [], {}, None
        for command in commands:
            kind, p = command['command'], command['params']
            if kind == 'sketch.line':
                points = [(self.at(y), self.at(z)) for y, z in p['points']]
            if not kind.startswith('solid.') or p['name'] in off:
                continue
            if kind == 'solid.thread':
                self.threads[p['name']] = p
                continue
            step = {'name': p['name'], 'op': p['operation'], 'kind': kind[6:], 'body': (p.get('targets') or [p.get('body_name')])[0]}
            if kind == 'solid.cylinder':
                base, axis = [self.at(v) for v in p['base']], 'XYZ'.index(p['axis'])
                step.update(axis=axis, r=self.at(p['diameter']) / 2, base=base, low=base[axis], high=base[axis] + self.at(p['height']))
            elif kind == 'solid.box':
                low = [self.at(v) for v in p['corner']]
                step.update(low=low, high=[a + self.at(p[k]) for a, k in zip(low, ('length', 'width', 'height'))])
            else:
                start = self.at(next(c['params']['offset'] for c in commands if c['command'] == 'sketch.create'))
                step.update(points=points, low=start, high=start + self.at(p['distance']))
            self.steps.append(step)

    def at(self, value):
        return float(eval(compiled(value), {'__builtins__': {}, 'sqrt': math.sqrt}, self.v)) if isinstance(value, str) else float(value)

    @staticmethod
    def holds(step, p):
        if step['kind'] == 'box':
            return all(a < v < b for a, v, b in zip(step['low'], p, step['high']))
        if step['kind'] == 'cylinder':
            k, base = step['axis'], step['base']
            a, b = OTHERS[k]
            return step['low'] < p[k] < step['high'] and (p[a] - base[a])**2 + (p[b] - base[b])**2 < step['r']**2
        inside, ring = False, step['points']
        if not step['low'] < p[0] < step['high']:
            return False
        for (ay, az), (by, bz) in zip(ring, ring[1:] + ring[:1]):
            if (az > p[2]) != (bz > p[2]) and p[1] < ay + (p[2] - az) * (by - ay) / (bz - az):
                inside = not inside
        return inside

    def inside(self, body, p):
        for step in reversed(self.steps):              # the last step that covers the point decides
            if step['body'] == body and self.holds(step, p):
                return step['op'] != 'cut'
        return False

    def planes(self, body, k):
        out = set()
        for s in self.steps:
            if s['body'] != body:
                continue
            if s['kind'] == 'box':
                out |= {s['low'][k], s['high'][k]}
            elif s['kind'] == 'cylinder' and s['axis'] == k:
                out |= {s['low'], s['high']}
            elif s['kind'] == 'extrude':
                out |= {s['low'], s['high']} if k == 0 else {p[k - 1] for p in s['points']}
        return sorted(out)

    def wall(self, step, t, angle):
        """Whether the body has a wall on this cylinder at the height t along its axis, in this direction."""
        a, b = OTHERS[step['axis']]
        sides = []
        for r in (step['r'] - 1e-5, step['r'] + 1e-5):
            p = list(step['base'])
            p[step['axis']], p[a], p[b] = t, p[a] + r * math.cos(angle), p[b] + r * math.sin(angle)
            sides.append(self.inside(step['body'], p))
        return sides[0] != sides[1]

    def rims(self, step, count=8):
        """The circular edges of a cylinder: where its wall starts or ends in a plane, over the whole turn or a part of it."""
        a, b = OTHERS[step['axis']]

        def point(t, angle):
            p = [0.0] * 3
            p[step['axis']], p[a], p[b] = t, step['base'][a] + step['r'] * math.cos(angle), step['base'][b] + step['r'] * math.sin(angle)
            return p
        angles = sorted([.1 + 2 * math.pi * i / count for i in range(count)] + [math.pi * (i + .5) / 2 for i in range(4)])   # and the corners of K
        edges = []
        for t in self.planes(step['body'], step['axis']):
            turned = [n for n in angles if self.wall(step, t - 1e-4, n) != self.wall(step, t + 1e-4, n)]
            if len(turned) == len(angles):                   # closed: known by two opposite points
                edges.append({'start': point(t, 0), 'mid': point(t, math.pi), 'end': point(t, 0)})
            elif turned:
                edges.append({'start': point(t, turned[0] - .01), 'mid': point(t, turned[0]), 'end': point(t, turned[0] + .01)})
        return edges


def solid(code, **changed):
    design = design_of(code)
    reply = READERS[design].parse(code)[0]
    return at_row(design, reply['configuration'], **changed)


def at_row(design, name, **changed):
    row = next(c['params']['values'] for c in RECIPES[design] if c['command'] == 'config.row' and c['params']['name'] == name)
    values = {c['params']['name']: c['params']['expression'] for c in RECIPES[design]
              if c['command'] == 'parameters.add' and c['params']['unit'] == 'mm'}
    values.update({k[6:]: v for k, v in row.items() if k.startswith('param:')})
    values = {k: float(v) for k, v in values.items()}
    values.update(changed)
    return Solid(design, values, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v})


def line(a, b):
    return {'start': list(a), 'mid': [(u + v) / 2 for u, v in zip(a, b)], 'end': list(b)}


def measured(part, shape):
    """The replies of inspect.measure, model.faces, model.edges and model.threads for the shape the recipe describes."""
    main = checker.body_names(part)[0]
    first = shape.steps[0]
    edges, faces, bodies = [], {}, []
    for step in shape.steps:
        if step['kind'] != 'cylinder':
            continue
        heights = shape.planes(step['body'], step['axis'])
        middles = [a + (b - a) * n / 8 for a, b in zip(heights, heights[1:]) if b - a > 1e-6 for n in range(1, 8)]
        if any(shape.wall(step, t, n / 2) for t in middles for n in range(12)):
            axis = [0.0] * 3
            axis[step['axis']] = 1.0
            faces.setdefault(step['body'], []).append({'cylinder': {'radius': step['r'], 'origin': step['base'], 'axis': axis}})
        if step['body'] == main:
            edges += shape.rims(step)
    if first['kind'] == 'cylinder':                    # a flange: its flats are chords of the circle H
        r, low, high = first['r'], [first['low'], -first['r'], -first['r']], [first['base'][0], first['r'], first['r']]
        for step in (s for s in shape.steps if s['kind'] == 'box'):
            k = 1 if 'Y' in step['name'] else 2
            sign = 1 if 'Plus' in step['name'] else -1
            flat = step['low'][k] if sign > 0 else step['high'][k]
            half = math.sqrt(max(0, r * r - flat * flat))
            (high if sign > 0 else low)[k] = flat
            for x in (first['low'], first['high']):
                ends = [[x, flat, s * half] if k == 1 else [x, s * half, flat] for s in (-1, 1)]
                edges.append(line(*ends))
        high[0] = max(s['high'] for s in shape.steps if s['op'] == 'add')
    elif first['kind'] == 'box':
        low, high = first['low'], first['high']
    else:
        ring = first['points']
        low, high = ([x, f(p[0] for p in ring), f(p[1] for p in ring)] for x, f in ((first['low'], min), (first['high'], max)))
        edges += [line([x, *a], [x, *b]) for x in (first['low'], first['high']) for a, b in zip(ring, ring[1:] + ring[:1])]
    for step in shape.steps:                           # the curve in which a hole from the top enters the bore looks like a circle too
        if step['name'].startswith('TopDrill'):
            bore, (x, *_), r = shape.steps[1]['r'], step['base'], step['r']
            if 0 < r < bore and step['low'] < math.sqrt(bore**2 - r**2) < step['high']:
                z = math.sqrt(bore**2 - r**2)
                edges.append({'start': [x, r, z], 'mid': [x, -r, z], 'end': [x, r, z]})
    volume = {'tall': checker.tall_volume, 'tall_compact': checker.tall_volume, 'wide_compact': checker.wide_volume}
    bodies.append({'name': main, 'closed': True, 'bbox': {'min': list(low), 'max': list(high)},
                   'volume_mm3': volume.get(part.family, checker.flanged_volume)(part)})
    for step in shape.steps[1:]:
        if step['op'] == 'new':
            r = step['r']
            bodies.append({'name': step['body'], 'closed': True, 'bbox': {'min': [step['low'], -r, -r], 'max': [step['high'], r, r]}})
    threads = []
    for name, p in shape.threads.items():              # each thread sits on the drill of its own hole, wherever the row has moved it
        prefix, letter = re.fullmatch(r'(TopTap|SideTap|Tap)M\d+([A-D])', name).groups()
        drill = next(s for s in shape.steps if s['name'] == {'TopTap': 'TopDrill', 'SideTap': 'SideDrill', 'Tap': 'TapDrill'}[prefix] + letter)
        k = drill['axis']
        top = high[k] if p['from'][k] > 0 else low[k]
        way = [0.0] * 3
        way[k] = -1.0 if p['from'][k] > 0 else 1.0
        start = list(drill['base'])
        start[k] = top - way[k]
        threads.append({'designation': p['designation'], 'axis_point': start, 'axis': way, 'start': 1, 'end': 1 + shape.at(p['length'])})
    return {'bodies': bodies}, faces, edges, threads


def failed(code, after=None, **changed):
    part, shape = GEN.parse(code), solid(code, **changed)
    model = measured(part, shape)
    if after:
        after(*model)
    return {r[1] for r in checker.evaluate(part, *model).rows if not r[0]}


class Printed(unittest.TestCase):
    def test_sizes(self):
        for family, printed in PRINTED.items():
            columns = COLUMNS[family].split()
            self.assertEqual([int(k) for k in cat.SIZES[family]], list(printed))
            for size, want in printed.items():
                row = cat.SIZES[family][str(size)]
                self.assertEqual(tuple(None if row[c] == '' else float(row[c].lstrip('M')) for c in columns), want, (family, size))

    def test_tolerances_and_relief(self):
        steel = {6: (.022, .010), 8: (.028, .013), 10: (.028, .013), 12: (.034, .016), 13: (.034, .016), 16: (.034, .016), 20: (.041, .020),
                 25: (.041, .020), 30: (.041, .020)}
        for size, limits in steel.items():
            for family in ('round', 'tall'):
                row = cat.SIZES[family][str(size)]
                self.assertEqual((float(row['d_upper']), float(row['d_lower'])), limits)
            row = cat.FLANGED[str(size)]
            self.assertEqual(float(row['D_lower']), -.018 if size <= 8 else -.021 if size <= 16 else -.025)
            self.assertEqual((float(row['relief_upper']), float(row['relief_lower'])), (-.1, -.3) if float(row['D']) <= 26 else (-.3, -.5))
        for size, upper in {10: .028, 12: .034, 16: .034, 20: .041, 25: .041, 30: .041}.items():
            for family in ('tall_compact', 'wide_compact'):
                row = cat.SIZES[family][str(size)]
                self.assertEqual((float(row['dr_upper']), float(row['dr_lower'])), (upper, 0))

    def test_types_and_notes(self):
        steel = ('1018 carbon steel or equivalent', 'electroless nickel plating', '')
        aluminum = ('aluminum alloy', 'clear anodizing', '-40 to 150')
        self.assertEqual(set(cat.TYPES), set(OFFERED))
        for typ, row in cat.TYPES.items():
            self.assertEqual((row['material'], row['surface'], row['temperature']), steel if typ in STEEL else aluminum)
            self.assertEqual(row['seal'], 'none' if typ in STEEL else 'yes' if typ.endswith('-S') else 'no')
            self.assertEqual(row['style'], 'double' if typ.startswith(('MHCTW', 'MHCAW')) else 'single')
            self.assertEqual(row['page'], '456' if typ in STEEL else '457')
        self.assertEqual(cat.NOTES, {'flat_over_D': 6, 'recess_d': 1, 'seal_t': .3})

    def test_the_printed_numbers_fit_each_other(self):
        for dr, (h, w, height, _, *rest) in WIDE_COMPACT.items():
            w1, w2, h1, c = rest[6], rest[7], rest[12], rest[14]
            self.assertEqual(w1 + 2 * w2, w, dr)
            self.assertEqual(height - h - c, h1, 'the chamfer starts at the height of the counterbore floor')
        for table in (TALL_COMPACT, WIDE_COMPACT):
            first = 10 if table is TALL_COMPACT else 8
            for row in table.values():
                self.assertAlmostEqual(row[first + 1], 2 * row[first])
            self.assertEqual({k: r[3] for k, r in table.items()}, {10: 15, 12: 17, 16: 22.2, 20: 26, 25: 32, 30: 37})


class Shape(unittest.TestCase):
    def test_every_offered_code_passes_its_check(self):
        for code in offered():
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_the_nominal_volume_is_the_volume_of_the_recipe(self):
        rng = random.Random(456)
        for code in ('MPSA10', 'MPCA25', 'MPBA6', 'MHCTS12', 'MHCAS10'):
            part, shape = GEN.parse(code), solid(code)
            bodies, *_ = measured(part, shape)
            body = bodies['bodies'][0]
            low, size = body['bbox']['min'], [b - a for a, b in zip(body['bbox']['min'], body['bbox']['max'])]
            n, hits = 40, 0
            for cell in itertools.product(range(n), repeat=3):
                hits += shape.inside(body['name'], [a + (i + rng.random()) * s / n for a, i, s in zip(low, cell, size)])
            with self.subTest(code=code):
                self.assertAlmostEqual(hits / n**3 * math.prod(size) / body['volume_mm3'], 1, delta=.004)

    def test_flanged_housings_followed_by_hand(self):
        main = lambda code, *points: [solid(code).inside('Main', p) for p in points]
        # MPRA16: H 50, T 6, L 37, L1 10, D 30, d 16, P.C.D. 40, d1 4.5, d2 7.5, t 4.1; relief 29.6
        self.assertEqual(main('MPRA16', (-3, 17.6, 17.6), (-3, 17.7, 17.8), (-6.01, 12, 0), (-5.99, 12, 0), (30.99, 12, 0), (31.01, 12, 0)),
                         [True, False, False, True, True, False])
        self.assertEqual(main('MPRA16', (9.9, 14.9, 0), (10.1, 14.9, 0), (30, 14.79, 0), (-3, 7.9, 0), (-3, 8.1, 0)), [True, False, True, False, True])
        # the counterbore is in the free face, away from the boss
        self.assertEqual(main('MPRA16', (-5.9, 23, 0), (-2, 23, 0), (-1.8, 23, 0), (-1, 22, 0), (-1, 22.4, 0)), [False, False, True, False, True])
        # MPSA16: flats 40 apart, holes in the corners. MPCA16: flats 36 apart, F 26 across, A 30 along. MPCA13: two holes, A 36.
        self.assertEqual(main('MPSA16', (-3, 19.9, 0), (-3, 20.1, 0), (-1, 14.14, -14.14), (-1, 0, 17)), [True, False, False, True])
        self.assertEqual(main('MPCA16', (-3, 17.9, 0), (-3, 18.1, 0), (-1, 0, 24.9), (-1, 13, 15), (-1, 15, 13)), [True, False, True, False, True])
        self.assertEqual(main('MPCA13', (-1, 0, 18), (-1, 0, -18), (-1, 13, 10)), [False, False, True])
        self.assertEqual([len([s for s in solid(c).steps if s['name'].startswith('Hole')]) for c in ('MPCA13', 'MPCA16', 'MPRA6', 'MPSA6')], [2, 4, 4, 4])

    def test_blocks_followed_by_hand(self):
        main = lambda code, body, *points: [solid(code).inside(body, p) for p in points]
        # MPBA16: h 27 and H 49 from the top, W 36, L 47, L1 24, L2 36, ell 7, counterbore 9 x 7 on +Y
        self.assertEqual(main('MPBA16', 'Main', (0, 0, 26.9), (0, 0, 27.1), (0, 0, -21.9), (0, 0, -22.1), (12, 0, 15), (15, 0, 15)),
                         [True, False, True, False, False, True])
        self.assertEqual(main('MPBA16', 'Main', (18, -17, 20), (18, 17, 24), (18, 10.9, 24), (18, -17, 24), (0, 17, 20)), [False, False, True, True, True])
        # MHCAS16: h 14, H 27, W 40, A 20, L1 32, W1 30, M5 to 12, h1 7, C 6
        self.assertEqual(main('MHCAS16', 'Housing', (0, 9.9, 13.5), (0, 10.1, 13.5), (0, 0, 12.9), (0, 19.9, -6.9), (0, 19.9, -7.3), (0, 13.9, -12.9)),
                         [False, True, True, True, False, True])
        self.assertEqual(main('MHCAS16', 'Housing', (16, 15, 0), (16, 17.12, 3), (16, 17.12, 1), (16, 18, -6.9), (16, 18, -7.1), (0, 15, 0)),
                         [False, True, False, True, False, True])
        # the bushings: S in the middle of L, two for Double
        for code, ends in (('MHCAS16', [('Bushing1', -14.9, 14.9)]), ('MHCTW30', [('Bushing1', -59.8, 0), ('Bushing2', 0, 59.8)])):
            self.assertEqual([(s['body'], s['low'], s['high']) for s in solid(code).steps if s['op'] == 'new'][1:], ends)

    def test_holes_miss_each_other_the_bore_and_the_edges(self):
        for code in offered():
            part = GEN.parse(code)
            v, tap = part.v, lambda m: cat.TAP[part.row[m]] / 2
            with self.subTest(code=code):
                if part.family in ('tall', 'tall_compact'):
                    name = checker.letters(part)
                    r, depth, bore = name['cbore'][1] / 2, name['depth'][1], name['bore'][1] / 2
                    self.assertGreater((v['L2'] - v['L1']) / 2, tap('M1') + tap('M2'))
                    self.assertGreater(v['W'] / 2 - v['t'], tap('M1'))
                    self.assertGreater(depth, r)
                    self.assertGreater(math.hypot(v['W'] / 2 - v['t'], v['h'] - depth - r), bore)
                    self.assertGreater(v['h'] - depth - tap('M2'), bore)
                    self.assertLess(v['L2'] / 2 + r, v['L'] / 2)
                elif part.family == 'wide_compact':
                    self.assertGreater(v['W1'] / 2 - v['d'] / 2, v['D'] / 2)
                    self.assertGreater(math.hypot(v['W1'] / 2 - v['d1'] / 2, v['h1']), v['D'] / 2)
                    self.assertGreater(v['W1'] / 2 - tap('M'), v['A'] / 2)
                    self.assertLessEqual(v['W1'] / 2 + v['d1'] / 2, v['W'] / 2)
                    self.assertLess(v['L1'] / 2 + v['d1'] / 2, v['L'] / 2)
                    self.assertLess(v['t'], v['h'] + v['h1'])
                else:
                    r = v['d2'] / 2
                    for _, y, z in checker.centers(part):
                        self.assertLess(math.hypot(y, z) + r, v['H'] / 2)
                        self.assertGreater(math.hypot(y, z) - v['d1'] / 2, v['D'] / 2)
                        if part.family == 'square':
                            self.assertLess(max(abs(y), abs(z)) + r, v['K'] / 2)
                        if part.family == 'compact':
                            self.assertLess(abs(y) + r, (v['D'] + 6) / 2)

    def swapped(self, codes):
        """Any two different values of a row put in each other's place are found."""
        for code in codes:
            values = solid(code).v
            for a, b in itertools.combinations(sorted(values), 2):
                if values[a] > 0 and values[b] > 0 and abs(values[a] - values[b]) > .01:
                    with self.subTest(code=code, letters=(a, b)):
                        self.assertNotEqual(failed(code, **{a: values[b], b: values[a]}), set())

    def test_swapped_letters_of_a_flanged_housing_fail(self):
        self.swapped(('MPRA20', 'MPSA20', 'MPCA20'))

    def test_swapped_letters_of_a_tall_block_fail(self):
        self.swapped(('MPBA20', 'MHCTS20', 'MHCTW12'))

    def test_swapped_letters_of_a_wide_block_fail(self):
        self.swapped(('MHCAS20', 'MHCAW25'))

    def test_every_value_a_little_off_fails(self):
        for code in ('MPRA16', 'MPSA16', 'MPCA16', 'MPBA16', 'MHCTS16', 'MHCTW16', 'MHCAS16', 'MHCAW16'):
            for name, value in solid(code).v.items():
                with self.subTest(code=code, value=name):
                    self.assertNotEqual(failed(code, **{name: value + .15}), set())

    def test_a_wrong_letter_fails_by_its_name(self):
        for code, name, value, row in (
                ('MPRA16', 'fit_l', 12, 'D boss from the mounting face to L1'), ('MPRA16', 'cbore_t', 3, 'hole +Y: d2 counterbore t deep from the free face'),
                ('MPSA16', 'square_k', 41, 'K flat -Z, free face'), ('MPCA16', 'pitch_f', 27, 'hole +Y -Z: d1 from the counterbore floor to the mounting face'),
                ('MPBA16', 'h', 22, 'h top face above the bore axis'), ('MPBA16', 'side_z', 8, 'M2 hole +X at L2/2, ell below the top face: M2 thread'),
                ('MHCAS16', 'cbore_z', 6, 'hole -X +Y at L1/2, W1/2: h1 counterbore floor below the bore axis'),
                ('MHCAS16', 'tap_l', 10, 'hole +X -Y at L1/2, W1/2: thread ends'), ('MHCAS16', 'chamfer', 5, 'C chamfer up the side, +Y side, -X end'),
                ('MHCAS16', 'recess_w', 22, 'A/2 side of the recess, -Y side, +X end'), ('MHCAS16', 'recess_d', 2, '(1) recess below the top face, -Y side, +X end'),
                ('MHCTW16', 'bush_l', 28, 'S +X end of Bushing2')):
            with self.subTest(code=code, name=name):
                self.assertIn(row, failed(code, **{name: value}))

    def test_a_relief_outside_its_printed_limits_fails(self):
        row = 'housing relief diameter within its printed limits'
        for diameter in (29.5, 29.7):
            self.assertNotIn(row, failed('MPRA16', relief_d=diameter))
        for diameter in (29.8, 29.4, 30):
            self.assertIn(row, failed('MPRA16', relief_d=diameter))

    def test_an_unprinted_bushing_outside_is_never_a_pass(self):
        """p.457 draws the bushing of the tall compact blocks inside D, without a size; only the wide figure draws it at D."""
        for code, passed in (('MHCTS16', False), ('MHCTW30', False), ('MHCAS16', True), ('MHCAW30', True)):
            part, shape = GEN.parse(code), solid(code)
            rows = checker.evaluate(part, *measured(part, shape)).rows
            named = [r for r in rows if r[1].endswith('outside of Bushing1')]
            with self.subTest(code=code):
                self.assertEqual([r[0] is True for r in named], [passed])

    def test_the_mirror_image_fails(self):
        def mirror(axis):
            def after(measurement, faces, edges, threads):
                for body in measurement['bodies']:
                    box = body['bbox']
                    box['min'][axis], box['max'][axis] = -box['max'][axis], -box['min'][axis]
                for edge in edges:
                    for point in edge.values():
                        point[axis] = -point[axis]
                for found in faces.values():
                    for face in found:
                        face['cylinder']['origin'] = [-v if i == axis else v for i, v in enumerate(face['cylinder']['origin'])]
                for thread in threads:
                    for key in ('axis', 'axis_point'):
                        thread[key][axis] = -thread[key][axis]
            return after
        side = 'M2 hole +X at L2/2, %s below the top face: counterbore %s t deep from the side +Y'
        for code, axis, row in (('MPRA16', 0, 'T free face of the flange, away from the boss'),
                                ('MPSA16', 0, 'hole +Y +Z: d2 counterbore t deep from the free face'),
                                ('MPCA13', 0, 'hole +Z: d2 counterbore t deep from the free face'), ('MPBA16', 1, side % ('ell', 'd1')),
                                ('MPBA16', 2, 'h top face above the bore axis'), ('MHCTS16', 1, side % ('T', 'd')),
                                ('MHCTW16', 2, 'h top face above the bore axis'), ('MHCAS16', 2, 'h top face above the bore axis')):
            with self.subTest(code=code, axis=axis):
                self.assertIn(row, failed(code, mirror(axis)))

    def test_a_thread_missing_wrong_or_from_the_other_side_fails(self):
        def gone(measurement, faces, edges, threads):
            threads.pop()

        def other(measurement, faces, edges, threads):
            threads[0]['designation'] = 'M12'

        def turned(measurement, faces, edges, threads):
            for t in threads:
                k = next(i for i in range(3) if t['axis'][i])
                t['axis_point'][k] += t['axis'][k] * 3
        for code in ('MPBA10', 'MHCTS25', 'MHCAS20'):
            self.assertIn('threads in the part', failed(code, gone))
            self.assertTrue(any(r.endswith(' thread') for r in failed(code, other)))
            self.assertTrue(any(r.endswith('thread starts at its face') for r in failed(code, turned)))

    def test_the_curve_in_the_bore_is_not_taken_for_a_rim(self):
        part, shape = GEN.parse('MPBA16'), solid('MPBA16')
        edges = measured(part, shape)[2]
        self.assertEqual(checker.rims(edges, 2, (12, 0), 2.5, 8), [27])
        self.assertEqual(len(checker.rims(edges, 2, (12, 0), 2.5)), 2)


class Recipes(unittest.TestCase):
    def test_threads_are_picked_on_a_wall_that_exists_at_that_step(self):
        for design, commands in RECIPES.items():
            values = {c['params']['name']: float(c['params']['expression']) for c in commands
                      if c['command'] == 'parameters.add' and c['params']['unit'] == 'mm'}
            start, on = dict(values), set()
            rows = [{k[6:]: float(v) for k, v in c['params']['values'].items() if k.startswith('param:')} for c in commands if c['command'] == 'config.row']
            for command in commands:
                p = command['params']
                if command['command'] == 'parameters.change':
                    self.assertFalse(on, 'a thread of another size is still on')
                    values[p['name']] = float(p['expression'])
                elif command['command'] == 'timeline.suppress':
                    on.discard(p['feature'])
                elif command['command'] == 'solid.thread':
                    with self.subTest(design=design, thread=p['name']):
                        on.add(p['name'])
                        self.assertTrue(any(all(values[k] == v for k, v in row.items()) for row in rows), 'not a row of the table')
                        shape, face = Solid(design, dict(values)), p['faces'][0]
                        walls = [s for s in shape.steps if s['kind'] == 'cylinder' and s['body'] == face['body'] and
                                 abs(math.dist(*([v for i, v in enumerate(q) if i != s['axis']] for q in (face['point'], s['base']))) - s['r']) < 1e-3
                                 and s['low'] < face['point'][s['axis']] < s['high']]
                        self.assertEqual([2 * s['r'] for s in walls], [cat.TAP[p['designation']]])
                        k = walls[0]['axis']
                        self.assertGreater(abs(p['from'][k]), 500)
                        self.assertAlmostEqual(math.dist(*([v for i, v in enumerate(q) if i != k] for q in (p['from'], walls[0]['base']))), 0)
                        outward = [(v - b) * 1e-3 if i != k else 0 for i, (v, b) in enumerate(zip(face['point'], walls[0]['base']))]
                        self.assertEqual([shape.inside(face['body'], [v + s * o for v, o in zip(face['point'], outward)]) for s in (-1, 1)], [False, True])
            self.assertEqual(values, start, 'the defaults come back')
            self.assertFalse(on)

    def test_the_block_stays_whole_while_the_sizes_change(self):
        """Between two parameter changes the bore lies inside the block and the holes inside its length."""
        for design in ('mpra-tall', 'mpra-tall-compact', 'mpra-wide-compact'):
            values = {}
            for command in RECIPES[design]:
                p = command['params']
                if command['command'] in ('parameters.add', 'parameters.change') and p.get('unit') != 'text':
                    values[p['name']] = float(p['expression'])
                if command['command'] == 'parameters.change':
                    bore = values.get('housing_d', values['shaft_d']) / 2
                    with self.subTest(design=design, values=dict(values)):
                        self.assertLess(bore, min(values['h'], values['height'] - values['h'], values['width'] / 2))
                        self.assertLess(max(values.get(k, 0) for k in ('pitch_top', 'pitch_side', 'pitch')) + values['cbore_d'], values['length'])

    def test_each_row_has_the_threads_of_its_size_only(self):
        for code in offered():
            part = GEN.parse(code)
            names = sorted(p['designation'] for p in solid(code).threads.values())
            row = part.row
            want = {'tall': 2, 'tall_compact': 2, 'wide_compact': 4}.get(part.family, 0)
            self.assertEqual(names, sorted([row[m] for m in ('M', 'M1', 'M2') if m in row] * want), code)

    def test_recipes_are_sound(self):
        for design, commands in RECIPES.items():
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [])
            names = [c['params']['name'] for c in commands if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            self.assertLessEqual(len(names), 64)
            self.assertNotIn('Body', {c['params'].get('body_name') for c in commands})


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_type_and_size_from_1_to_40(self):
        for typ, sizes in OFFERED.items():
            page = '456' if typ in STEEL else '457'
            for size in range(1, 41):
                code, got = f'{typ}{size}', self.same(f'{typ}{size}')
                if size in sizes:
                    self.assertEqual(got, (code, None))
                else:
                    self.assertEqual(got[1], f"{code}: shaft size {size} is not listed (2019 US catalog p.{page}); listed: {', '.join(map(str, sizes))}")

    def test_codes_txt_builds_every_offered_code(self):
        self.assertEqual({e.code for e in GEN.codes() if e.valid}, set(offered()))
        self.assertEqual(len(offered()), 84)

    def test_refusal_lines(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 12)
        for text in lines:
            code, message = text[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_a_near_code_is_named(self):
        for code, meant in (('MHCTS16-S', 'MHCTS-S16'), ('MHCTSS16', 'MHCTS-S16'), ('MHCAW-S016', 'MHCAW-S16'), ('MHCTS-S16-S', 'MHCTS-S16'),
                            ('MPBA016', 'MPBA16')):
            self.assertTrue(self.same(code)[1].endswith(f': did you mean {meant}?'), code)
        for code in ('MPRA-S10', 'MPCA16S', 'MPSA16-S'):
            self.assertRegex(self.same(code)[1], r': no sealed type of MP[RSC]A is printed .*; MP[RSC]A1[06] is offered$')
        for code in ('MPRA10X', 'MHCTS-S', 'MPBA1.6', 'MHCAS-S-', 'MPRA0'):
            self.assertNotIn('did you mean', self.same(code)[1], code)

    def test_one_separator_between_the_parts(self):
        for code, want in (('MPRA-10', 'MPRA10'), ('mhcts-s 16', 'MHCTS-S16'), ('MHCTW-S-30', 'MHCTW-S30')):
            self.assertEqual(self.same(code), (want, None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(457)
        for _ in range(900):
            code = rng.choice([*OFFERED, 'mpra', 'MPXA']) + rng.choice(['', '', '-', ' ', 'S', '0', '--']) + rng.choice(['6', '10', '16', '30', '7', '100']) \
                + rng.choice(['', '', 'S', '-S', '.0', 'X'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-SM0.C') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_part_text(self):
        reply = READERS['mpra-tall-compact'].parse('MHCTW-S30')[0]
        self.assertEqual(reply['configuration'], 'double-30')
        text = reply['properties']
        self.assertEqual((text['bushing_length'], text['seals'], text['shaft_bore_tolerance']), ('119.6 mm', 'non-contact, 0.3 mm', '+0.041 / 0 mm'))
        self.assertIn('2019 US catalog p.457', text['description'])
        text = READERS['mpra-compact'].parse('MPCA13')[0]['properties']
        self.assertEqual((text['mounting_holes'], text['seals']), ('2 x 4.5 mm, counterbore 7.5 x 4.1 mm', 'none'))
        self.assertEqual(text['shaft_bore_tolerance'], '+0.034 / +0.016 mm')


class Package(unittest.TestCase):
    def test_every_code_has_one_owner_and_one_design(self):
        designs = [(g.id, m.parent.name, fieldtemplate.load(m.parent)) for g in registry.generators() for m in sorted(g.dir.glob('parametric/*/generator.toml'))]
        for code in offered():
            with self.subTest(code=code):
                self.assertEqual([(o, d) for o, d, template in designs if template.match(code) is not None], [(ID, design_of(code))])

    def test_tables_follow_the_data(self):
        for design in tables.DESIGNS:
            for name, rows in tables.tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), [[str(v) for v in row] for row in rows], (design, name))

    def test_a_design_reads_back_as_its_code(self):
        for code in ('MPRA10', 'MPCA6', 'MPBA16', 'MHCTS-S16', 'MHCAW20'):
            values = READERS[design_of(code)].parse(code)[0]['parameters']
            self.assertEqual(str(values['part_type']) + str(values['size_code']), code)


if __name__ == '__main__':
    unittest.main()
