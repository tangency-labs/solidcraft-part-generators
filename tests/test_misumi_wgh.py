"""MISUMI work guides: the printed values, the check, the recipes and the code readers."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.wgh.work-guide'
GEN = next(g for g in registry.generators() if g.id == ID)
DESIGNS = ('wgh-straight', 'wgh-l-shaped', 'wgh-height-adjusting', 'wgh-pedestal')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)

# 2019 US pp.1724 and 1725, typed from the page.
# T -> every A, (smallest, largest H), H less h, X, Y, d1, d2, l; the straight and the L-shaped table print the same numbers
COMPACT = {10: ([17, 20], (6, 10), 3, 4.5, 4.5, 6.5, 3.5, 3.5), 12: ([20, 30], (6, 10), 3, 4.5, 4.5, 6.5, 3.5, 3.5)}
STANDARD = {12: ([20, 30, 40, 50], (10, 30), 5, 5, 5, 6.5, 3.5, 3.5), 15: ([20, 30, 40, 50], (10, 30), 5, 5, 6, 8, 4.5, 4.5),
            20: ([30, 40, 50, 60], (10, 30), 5, 7, 9, 9.5, 5.5, 5.5), 25: ([30, 40, 50, 60], (15, 30), 5, 8, 11, 11, 6.5, 6.5),
            30: ([40, 50, 60], (15, 30), 5, 11, 14, 14, 9, 9)}
# A -> H range, T range, B, W, F, X, d1, d2, l, b
HEIGHT = {15: ((3, 5), (2, 5), 10, 10, 4, 4, 4.8, 2.4, 2.4, 7), 20: ((3, 12), (3, 10), 20, 10, 5, 3.5, 6.5, 3.5, 3.5, 15),
          30: ((3, 22), (3, 15), 30, 15, 5, 6, 8, 4.5, 4.5, 25), 40: ((3, 32), (3, 15), 40, 20, 7, 9, 9.5, 5.5, 5.5, 35),
          50: ((3, 42), (3, 15), 50, 20, 7, 9, 9.5, 5.5, 5.5, 45)}
# A -> H range, T range, B, W, X, Y, d1, d2, l
PEDESTAL = {20: ((3, 12), (2, 15), 20, 15, 5, 6, 8, 4.5, 4.5), 30: ((3, 12), (2, 15), 30, 15, 5, 6, 8, 4.5, 4.5),
            40: ((5, 20), (2, 15), 40, 20, 7, 9, 9.5, 5.5, 5.5), 50: ((5, 20), (2, 15), 50, 20, 7, 9, 9.5, 5.5, 5.5),
            60: ((10, 25), (2, 15), 60, 25, 8, 11, 11, 6.5, 6.5)}
COMPACT_TYPES = [p + m for p in ('WGH', 'WGL') for m in ('BC', 'MC', 'SC', 'JC', 'NC')]
STANDARD_TYPES = [p + m for p in ('WGH', 'WGL') for m in ('B', 'M', 'HB', 'HM', 'A', 'S', 'J', 'N', 'NE', 'PT')]
HEIGHT_TYPES = ['WGDLJ', 'WGDLN', 'WGDLNE']
PEDESTAL_TYPES = ['WGDB', 'WGDM', 'WGDHB', 'WGDHM', 'WGDS', 'WGDJ', 'WGDN', 'WGDNE']


def span(ends):
    return range(ends[0], ends[1] + 1)


def printed(typ):
    """Every (A, H, T) the page offers for the type."""
    if typ in COMPACT_TYPES + STANDARD_TYPES:
        table = COMPACT if typ in COMPACT_TYPES else STANDARD
        return {(a, h, t) for t, row in table.items() for a in row[0] for h in span(row[1])}
    table = HEIGHT if typ in HEIGHT_TYPES else PEDESTAL
    return {(a, h, t) for a, row in table.items() for h in span(row[0]) for t in span(row[1])}


def corner_codes():
    """One type per shape, with the smallest and the largest H and T of every table row."""
    out = []
    for typ in ('WGHJC', 'WGHJ', 'WGLJC', 'WGLJ'):
        for t, row in (COMPACT if typ.endswith('C') else STANDARD).items():
            out += [f'{typ}-{a}-{h}-{t}' for a in row[0] for h in row[1]]
    for typ, table in (('WGDLJ', HEIGHT), ('WGDJ', PEDESTAL)):
        out += [f'{typ}-{a}-{h}-{t}' for a, row in table.items() for h in row[0] for t in row[1]]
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


def values(code):
    """(design, every number the recipe has for `code`: its defaults, its configuration row, then the reader's values)."""
    design = cat.DESIGNS[GEN.parse(code).design]
    commands, reply = recipe(design), READERS[design].parse(code)[0]
    out = {c['params']['name']: float(c['params']['expression']) for c in commands
           if c['command'] == 'parameters.add' and c['params']['unit'] == 'mm'}
    row = next(c['params'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    out.update({k.removeprefix('param:'): float(v) for k, v in row['values'].items()})
    out.update({k: float(reply['parameters'][k]) for k in ('a_len', 'height', 'thick')})
    return design, out


# ---- what the recipe builds: prisms, boxes and upright cylinders, so every cross-section at a height z is a set of rectangles ----

class Prism:
    """A profile [(u, z)] extruded: u is X and the length runs along Y (plane XZ), or u is Y and the length runs along X."""

    def __init__(self, points, along, low, high):
        self.points, self.along, self.ends = points, along, (low, high)
        self.levels = {z for _, z in points}

    def rectangles(self, z):
        """[x0, x1, y0, y1] of the cross-section; the profiles of this part have one or no interval at every height between two levels."""
        cuts = []
        for (u1, z1), (u2, z2) in zip(self.points, self.points[1:] + self.points[:1]):
            if min(z1, z2) < z < max(z1, z2):
                cuts.append(u1 + (u2 - u1) * (z - z1) / (z2 - z1))
        if not cuts:
            return []
        assert len(cuts) == 2
        sides, length = sorted(cuts), list(self.ends)
        return [sides + length if self.along == 'Y' else length + sides]


def built(code, change=None):
    """(solids, cylinders) of the recipe: a cylinder is (x, y, radius, from z, to z)."""
    design, numbers = values(code)
    numbers.update(change(numbers) if change else {})
    at = lambda v: float(v) if not isinstance(v, str) else float(eval(v, {'__builtins__': {}, 'sqrt': math.sqrt}, numbers))
    solids, cylinders, plane, offset, points = [], [], None, 0.0, []
    for c in recipe(design):
        kind, p = c['command'], c['params']
        if kind == 'sketch.create':
            plane, offset = p['plane'], at(p.get('offset', 0))
        elif kind == 'sketch.line':
            points = [(at(u), at(v)) for u, v in p['points']]
        elif kind == 'solid.extrude':
            length = at(p['distance'])
            if plane == 'XZ':                                       # the sketch's second axis is -Z; it extrudes toward +Y
                solids.append(Prism([(u, -v) for u, v in points], 'Y', offset, offset + length))
            else:
                assert plane == {'origin': [0, 0, 0], 'x_dir': [0, 1, 0], 'y_dir': [0, 0, 1]}
                solids.append(Prism(points, 'X', 0.0, length))
        elif kind == 'solid.box':
            (x, y, z), high = map(at, p['corner']), at(p['height'])
            side = at(p['length'])
            solids.append(Prism([(x, z), (x + side, z), (x + side, z + high), (x, z + high)], 'Y', y, y + at(p['width'])))
        elif kind == 'solid.cylinder':
            assert p['operation'] == 'cut' and p['axis'] == 'Z'
            x, y, z = map(at, p['base'])
            cylinders.append((x, y, at(p['diameter']) / 2, z, z + at(p['height'])))
    return solids, cylinders


def section(solids, z):
    return [r for s in solids for r in s.rectangles(z)]


def cells(rectangles):
    """The union of the rectangles as disjoint ones, on the grid of their own edges."""
    xs, ys = sorted({v for r in rectangles for v in r[:2]}), sorted({v for r in rectangles for v in r[2:]})
    return [(a, b, c, d) for a, b in zip(xs, xs[1:]) for c, d in zip(ys, ys[1:])
            if b - a > 1e-9 and d - c > 1e-9 and holds(rectangles, (a + b) / 2, (c + d) / 2)]


def holds(rectangles, x, y):
    return any(a < x < b and c < y < d for a, b, c, d in rectangles)


def area(rectangles):
    return sum((b - a) * (d - c) for a, b, c, d in cells(rectangles))


def plane_face(normal, point):
    return {'surface_type': 'plane', 'plane_normal': normal, 'centroid': point}


def measured(parts):
    """(inspect.measure, model.faces) of the union of the solids less the cylinders, worked out from the cross-sections."""
    solids, cylinders = parts
    levels, tiny, faces, volume = sorted({z for s in solids for z in s.levels}), 1e-6, [], 0.0
    corners = []
    for low, high in zip(levels, levels[1:]):
        a, m, b = (section(solids, z) for z in (low + tiny, (low + high) / 2, high - tiny))
        volume += (high - low) * (area(a) + 4 * area(m) + area(b)) / 6         # exact: an area is at most quadratic in z
        corners += [(r[i], r[j]) for z in (a, b) for r in z for i in (0, 1) for j in (2, 3)]
        middle = (low + high) / 2
        for i, r in enumerate(m):
            for side, outward in enumerate(((-1, 0), (1, 0), (0, -1), (0, 1))):
                along = (r[2], r[3]) if side < 2 else (r[0], r[1])
                steps = sorted({v for q in m for v in (q[2:] if side < 2 else q[:2]) if along[0] <= v <= along[1]})
                for s0, s1 in zip(steps, steps[1:]):
                    x, y = (r[side], (s0 + s1) / 2) if side < 2 else ((s0 + s1) / 2, r[side])
                    if s1 - s0 < 1e-9 or holds(m, x + outward[0] * 1e-7, y + outward[1] * 1e-7):
                        continue
                    lean = (b[i][side] - a[i][side]) / (high - low - 2 * tiny)          # how far the face moves per mm of height
                    size = math.sqrt(1 + lean * lean)
                    up = -lean * (outward[0] + outward[1]) / size
                    faces.append(plane_face([outward[0] / size, outward[1] / size, up], [x, y, middle]))
    for z in levels:
        below, above = section(solids, z - tiny), section(solids, z + tiny)
        for way, mine, other in ((1, below, above), (-1, above, below)):
            grid = [v for v in cells(mine + other) if v[1] - v[0] > 1e-3 and v[3] - v[2] > 1e-3]
            for a, b, c, d in grid:
                x, y = (a + b) / 2, (c + d) / 2
                if holds(mine, x, y) and not holds(other, x, y):
                    faces.append(plane_face([0, 0, way], [x + .0137, y + .0171, z]))    # never by chance on a hole axis
    for x, y, r, low, high in cylinders:
        faces.append({'surface_type': 'cylinder', 'cylinder': {'origin': [x, y, low], 'axis': [0, 0, 1], 'radius': r}})
        if holds(section(solids, low - tiny), x, y):
            faces.append(plane_face([0, 0, 1], [x, y, low]))
        if holds(section(solids, high + tiny), x, y):
            faces.append(plane_face([0, 0, -1], [x, y, high]))
    for x, y in {(round(c[0], 6), round(c[1], 6)) for c in cylinders}:
        mine = [c for c in cylinders if math.dist(c[:2], (x, y)) < 1e-5]
        stops = sorted({min(max(v, levels[0]), levels[-1]) for c in mine for v in c[3:]})
        for low, high in zip(stops, stops[1:]):
            volume -= (high - low) * math.pi * max((c[2] for c in mine if c[3] <= low + tiny and c[4] >= high - tiny), default=0) ** 2
    xs, ys = [c[0] for c in corners], [c[1] for c in corners]
    box = {'min': [min(xs), min(ys), levels[0]], 'max': [max(xs), max(ys), levels[-1]]}
    return {'bodies': [{'name': 'Main', 'closed': True, 'bbox': box, 'volume_mm3': volume}]}, faces


def failed(code, found=None):
    measurement, faces = found or measured(built(code))
    return {r[1] for r in checker.evaluate(GEN.parse(code), measurement, faces).rows if r[0] is False}


def reflected(found, axis):
    """The mirror image across the middle of the part's own box, so that only what is on which side changes."""
    measurement, faces = json.loads(json.dumps(found))
    box = measurement['bodies'][0]['bbox']
    total = box['min'][axis] + box['max'][axis]
    for f in faces:
        if 'cylinder' in f:
            f['cylinder']['origin'][axis] = total - f['cylinder']['origin'][axis]
        else:
            f['centroid'][axis] = total - f['centroid'][axis]
            f['plane_normal'][axis] *= -1
    return measurement, faces


def swap(a, b):
    return lambda numbers: {a: numbers[b], b: numbers[a]}


class Printed(unittest.TestCase):
    def test_straight_and_l_shaped_tables(self):
        for typ in COMPACT_TYPES + STANDARD_TYPES:
            for t, (lengths, heights, rise, x, y, d1, d2, l) in (COMPACT if typ in COMPACT_TYPES else STANDARD).items():
                for a in lengths:
                    for h in heights:
                        p = GEN.parse(f'{typ}-{a}-{h}-{t}')
                        self.assertEqual((p.A, p.H, p.T, p.top, p.slope_from, p.X, p.Y, p.d1, p.d2, p.l), (a, h, t, h, h - rise, x, y, d1, d2, l), p.code)

    def test_height_adjusting_table(self):
        for a, (heights, widths, B, W, F, X, d1, d2, l, b) in HEIGHT.items():
            for h, t in zip(heights, widths):
                p = GEN.parse(f'WGDLN-{a}-{h}-{t}')
                self.assertEqual((p.A, p.H, p.T, p.top, p.W, p.F, p.X, p.d1, p.d2, p.l, p.slope_from), (a, h, t, B, W, F, X, d1, d2, l, b), p.code)

    def test_pedestal_table(self):
        for a, (heights, widths, B, W, X, Y, d1, d2, l) in PEDESTAL.items():
            for h, t in zip(heights, widths):
                p = GEN.parse(f'WGDS-{a}-{h}-{t}')
                self.assertEqual((p.A, p.H, p.T, p.top, p.W, p.X, p.Y, p.d1, p.d2, p.l, p.slope_from), (a, h, t, B, W, X, Y, d1, d2, l, B - 5), p.code)

    def test_types_of_the_page(self):
        self.assertEqual(set(cat.TYPES), set(COMPACT_TYPES + STANDARD_TYPES + HEIGHT_TYPES + PEDESTAL_TYPES))
        self.assertEqual(set(cat.NOT_MADE), {'WGN' + m for m in ('B', 'M', 'HB', 'HM', 'A', 'S', 'J', 'N', 'NE')})

    def test_drawing_values(self):
        self.assertEqual(cat.DRAWING, {'slope_deg': 30, 'pedestal_rise': 5})


class Shape(unittest.TestCase):
    def test_smallest_and_largest_sizes_pass_their_check(self):
        for code in corner_codes():
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_counterbores_stay_clear_of_slope_ends_and_each_other(self):
        for code in corner_codes():
            solids, cylinders = built(code)
            top = max(z for s in solids for z in s.levels)
            wide = [c for c in cylinders if c[4] > top and c[3] > 0]
            self.assertEqual(len(wide), 2, code)
            for x, y, r, _, _ in wide:
                for i in range(24):
                    edge = x + r * math.cos(math.pi * i / 12), y + r * math.sin(math.pi * i / 12)
                    self.assertTrue(holds(section(solids, top - 1e-6), *edge), (code, edge))
            self.assertGreater(math.dist(wide[0][:2], wide[1][:2]), 2 * wide[0][2], code)

    def test_a_guide_facing_the_other_way_fails(self):
        """The page has no form with a hand, so the mirror image that matters is the one with the guiding side or the top reversed."""
        for code in ('WGHJ-40-10-20', 'WGHBC-17-6-10', 'WGLJ-40-20-20', 'WGDLJ-20-10-3', 'WGDM-30-10-10'):
            for axis in (0, 2):
                with self.subTest(code=code, axis='XYZ'[axis]):
                    self.assertTrue(failed(code, reflected(measured(built(code)), axis)))

    def test_counterbores_in_the_mounting_face_fail(self):
        for code in ('WGHJ-40-10-20', 'WGLS-30-10-15', 'WGDLN-30-10-5', 'WGDB-60-20-10'):
            solids, cylinders = built(code)
            top = max(z for s in solids for z in s.levels)
            wrong = solids, [(x, y, r, top - high, top - low) for x, y, r, low, high in cylinders]
            self.assertTrue({n for n in failed(code, measured(wrong)) if 'counterbore floor' in n}, code)

    def test_swapped_letters_fail(self):
        for code, pairs in (('WGHJ-40-15-20', [('hole_x', 'hole_y'), ('height', 'thick'), ('cbore_d', 'hole_d'), ('slope_h', 'cbore_l')]),
                            ('WGLJ-50-15-25', [('hole_x', 'hole_y'), ('height', 'thick'), ('cbore_d', 'hole_d'), ('slope_h', 'cbore_l')]),
                            ('WGDLJ-40-10-5', [('hole_f', 'hole_x'), ('height', 'thick'), ('cbore_d', 'hole_d')]),
                            ('WGDLNE-20-10-3', [('hole_f', 'hole_x'), ('top_b', 'slope_from')]),
                            ('WGDM-40-15-10', [('hole_x', 'hole_y'), ('height', 'thick'), ('cbore_d', 'hole_d'), ('slope_h', 'cbore_l')])):
            for a, b in pairs:
                with self.subTest(code=code, swap=(a, b)):
                    self.assertTrue(failed(code, measured(built(code, swap(a, b)))))

    def test_h_less_3_and_h_less_5_are_not_mixed_up(self):
        for code, other in (('WGHJC-20-10-12', 5), ('WGHJ-20-10-12', 3), ('WGLJC-20-10-12', 5), ('WGLJ-20-10-12', 3)):
            found = failed(code, measured(built(code, lambda v: {'slope_h': other})))
            self.assertTrue({n for n in found if 'height where it leaves the guiding face' in n}, code)

    def test_one_slope_alone_fails_on_the_corner_types(self):
        for code in ('WGLJ-40-20-20', 'WGDLJ-30-10-5'):
            solids, cylinders = built(code)
            top, leg = max(z for s in solids for z in s.levels), max(u for u, _ in solids[1].points)
            solids[1] = Prism([(0, 0), (leg, 0), (leg, top), (0, top)], 'X', *solids[1].ends)
            self.assertIn('slope toward +Y: flat faces at 30 degrees from the guiding face', failed(code, measured((solids, cylinders))), code)

    def test_the_shelf_at_its_largest_t_closes_the_open_corner(self):
        for a, row in HEIGHT.items():
            part = GEN.parse(f'WGDLJ-{a}-{row[0][0]}-{row[1][1]}')
            self.assertLessEqual(part.W + part.T, part.A)
            self.assertEqual(part.W + part.T == part.A, a <= 30, part.code)

    def test_a_missing_shelf_or_an_extra_body_fails(self):
        solids, cylinders = built('WGDLJ-30-10-5')
        self.assertTrue(failed('WGDLJ-30-10-5', measured((solids[:2], cylinders))))
        measurement, faces = measured((solids, cylinders))
        measurement['bodies'].append(dict(measurement['bodies'][0], name='Shelf'))
        self.assertIn('closed bodies', failed('WGDLJ-30-10-5', (measurement, faces)))

    def test_a_shelf_in_the_inner_corner_only_fails(self):
        """p.1725: the shelf runs along both walls up to their free ends (plan and front view), it is not a square block in the corner."""
        for code in ('WGDLJ-40-10-5', 'WGDLNE-20-10-3', 'WGDLJ-50-40-3'):
            solids, cylinders = built(code)
            part = GEN.parse(code)
            side = part.W + part.T
            self.assertEqual([(s.ends, max(u for u, _ in s.points)) for s in solids[2:]], [((0.0, side), part.A), ((0.0, part.A), side)], code)
            block = Prism([(0, 0), (side, 0), (side, part.H), (0, part.H)], 'Y', 0.0, side)
            self.assertIn('volume', failed(code, measured((solids[:2] + [block], cylinders))), code)

    def test_what_the_page_does_not_size_is_never_a_pass(self):
        for code in ('WGLJ-40-20-20', 'WGDLJ-30-10-5'):
            rows = checker.evaluate(GEN.parse(code), *measured(built(code))).rows
            self.assertIn('round relief in the inner corner', [r[1] for r in rows if r[0] == 'GAP'], code)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('WGHJ-40-10-20', 'WGDLJ-20-10-3', 'WGDM-30-10-10'):
            self.assertEqual(self.same(code), (code, None))

    def test_the_example_the_table_contradicts(self):
        message = self.same('WGLMC-15-8-10')[1]
        self.assertIn('A 15 mm is not listed for WGLMC with T 10', message)
        self.assertIn('part number example WGLMC-15-8-10', message)

    def test_offered_sizes_are_the_printed_ones(self):
        """Every type, with every A and T around the printed ones and the H at and beyond the ends of the ranges."""
        for typ in cat.TYPES:
            sizes = printed(typ)
            for a in (10, 15, 17, 20, 25, 30, 40, 50, 60, 70):
                for t in (1, 2, 3, 5, 6, 10, 11, 12, 15, 16, 20, 25, 30, 35):
                    for h in (2, 3, 5, 6, 10, 11, 12, 13, 15, 20, 21, 22, 23, 25, 26, 30, 31, 32, 33, 42, 43):
                        self.assertEqual(cat.offered(typ, str(a), str(h), str(t)), (a, h, t) in sizes, (typ, a, h, t))

    def test_both_readers_agree_at_the_ends_of_every_range(self):
        for typ in ('WGHJC', 'WGHHM', 'WGLSC', 'WGLPT', 'WGDLNE', 'WGDB'):
            lengths, heights, widths = (sorted({s[i] for s in printed(typ)}) for i in range(3))
            for a in (lengths[0] - 1, *{lengths[0], lengths[1], lengths[-1]}, lengths[-1] + 1):
                for h in (heights[0] - 1, heights[0], heights[-1], heights[-1] + 1):
                    for t in (widths[0] - 1, widths[0], widths[-1], widths[-1] + 1):
                        self.assertEqual(self.same(f'{typ}-{a}-{h}-{t}')[0] is not None, (a, h, t) in printed(typ), (typ, a, h, t))

    def test_a_refusal_names_the_type_that_is_offered(self):
        for code, near in (('WGHJ-20-10-10', 'WGHJC-20-10-10'), ('WGHJC-20-10-15', 'WGHJ-20-10-15'), ('WGHS-20-8-12', 'WGHSC-20-8-12'),
                           ('WGLNC-30-20-12', 'WGLN-30-20-12')):
            self.assertTrue(self.same(code)[1].endswith('; the page offers ' + near), code)
        self.assertNotIn('the page offers', self.same('WGHA-20-8-12')[1])            # no compact type in aluminum

    def test_steps_of_less_than_1_mm_are_refused(self):
        for code in ('WGHJ-40-10.5-20', 'WGDLJ-20-10.5-3', 'WGDLJ-20-10-3.5', 'WGDM-30-10-2.5'):
            self.assertIn('in 1 mm steps', self.same(code)[1], code)

    def test_the_angle_type_is_refused_with_its_reason(self):
        for typ in cat.NOT_MADE:
            for code in (f'{typ}-20-40', f'{typ}20-40', f'{typ}-20-40-8'):
                self.assertEqual(self.same(code), (None, f'{typ}: {cat.NOT_MADE[typ]}'))

    def test_missing_hyphens(self):
        for code, meant in (('WGHJ40-10-20', 'WGHJ-40-10-20'), ('WGHBC17-6-10', 'WGHBC-17-6-10'), ('WGDLNE-2010-3', 'WGDLNE-20-10-3'),
                            ('WGDM-30-1010', 'WGDM-30-10-10')):
            self.assertEqual(self.same(code), (None, f'{code}: did you mean {meant}?'))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 25)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1724)
        for _ in range(700):
            code = (rng.choice(list(cat.TYPES)) + rng.choice(['-', '-', '-', '', ' ', '.', '--']) + rng.choice(['15', '20', '30', '020', '100', ''])
                    + rng.choice(['-', '-', '-', '', '.']) + rng.choice(['3', '8', '10', '10.5', '010', '20', '1000'])
                    + rng.choice(['-', '-', '-', '']) + rng.choice(['3', '10', '12', '15', '2.50', '']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BNC0.3') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for typ in cat.TYPES:
            for a, h, t in sorted(printed(typ))[::97]:
                self.assertEqual(registry.find(f'{typ}-{a}-{h}-{t}').id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, (design, name))

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)

    def test_codes_txt_builds_every_configuration_row(self):
        built_rows = {}
        for line in GEN.codes():
            if line.valid:
                part = GEN.parse(line.code)
                built_rows.setdefault(cat.DESIGNS[part.design], set()).add(part.key)
        for design in DESIGNS:
            rows = {c['params']['name'] for c in recipe(design) if c['command'] == 'config.row'}
            self.assertEqual(built_rows[design], rows, design)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('WGHPT-60-30-30', 'WGLMC-20-8-10', 'WGDLNE-50-42-15', 'WGDHB-60-10-2'):
            reply = READERS[cat.DESIGNS[GEN.parse(code).design]].parse(code)[0]['parameters']
            self.assertEqual('-'.join(reply[k] for k in ('part_type', 'a_code', 'h_code', 't_code')), code)


if __name__ == '__main__':
    unittest.main()
