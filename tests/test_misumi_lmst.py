"""MISUMI fixing plates for linear bushings: the printed values, the check, the recipe rows and the two code readers."""
import csv
import math
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import recipe_features, rhai_reader
from tests.calculated_replies import Calculated

ID = 'misumi.lmst.fixing-plate'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/lmst-fixing-plate'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['lmst-fixing-plate']
COMMANDS = recipe_features.load(PKG)

# 2019 US p.384, typed from the page: dr -> D1, W, H, B, t, d, P, h.
PRINTED = {5: (9.6, 14, 13, 12, 1.0, 3.4, 6, 9), 6: (11.5, 14, 14, 13, 1.0, 3.4, 6, 10), 8: (14.3, 16, 16, 15, 1.0, 3.4, 8, 12),
           10: (18, 16, 18, 13, 1.2, 3.4, 8, 14), 12: (20, 16, 19, 12.5, 1.2, 3.4, 8, 15), 13: (22, 16, 20, 12, 1.2, 3.4, 8, 16),
           16: (27, 20, 25, 15.5, 1.5, 4.5, 10, 20), 20: (30.5, 20, 27, 15, 1.5, 4.5, 10, 22), 25: (38, 20, 31, 14.5, 1.5, 4.5, 10, 26),
           30: (43, 20, 34, 14.5, 1.5, 4.5, 10, 29)}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READER.parse(code)[0]['properties']['part_number'], None)


def built(code):
    """The outline and the cylinders of the recipe for this code, as numbers a test can change."""
    reply = READER.parse(code)[0]
    solids = recipe_features.features(COMMANDS, reply)
    return {'outline': recipe_features.outline(COMMANDS, 'PlateOutline', recipe_features.values(COMMANDS, reply)[0]), 't': solids['PlateExtrude']['distance'],
            'arc': solids['GrooveArc'], 'holes': [solids['HolePlusY'], solids['HoleMinusY']]}


def bite(outline, radius):
    """The area of the disc about the axis inside the polygon, by strips: it needs no formula of the checker."""
    top, low, count = max(z for _, z in outline), min(z for _, z in outline), 20000
    wide = max(y for y, _ in outline)
    step = (min(top, radius) - low) / count
    return sum(2 * min(wide, math.sqrt(max(0, radius ** 2 - (low + (i + .5) * step) ** 2))) * step for i in range(count))


def measured(size):
    """inspect.measure, model.faces and model.edges of the plate."""
    c, t, points = Calculated(), size['t'], size['outline']
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))) / 2
    radius = size['arc']['diameter'] / 2
    c.wall(0, (0, *size['arc']['base'][1:]), radius, 0, t)
    for hole in size['holes']:
        at = (0, *hole['base'][1:])
        c.wall(0, at, hole['diameter'] / 2, 0, t)
        for x in (0, t):
            c.circle(0, at, hole['diameter'] / 2, x)
        area -= math.pi * hole['diameter'] ** 2 / 4
    for sign, x in ((-1, 0), (1, t)):
        c.plane(0, sign, x, 0, 10)
        c.faces[-1]['area'] = area - bite(points, radius)
    for a, b in zip(points, points[1:] + points[:1]):               # counterclockwise seen from +X, so (dz, -dy) points outward
        length = math.dist(a, b)
        c.faces.append({'surface_type': 'plane', 'area': length * t, 'centroid': [t / 2, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2],
                        'plane_normal': [0, (b[1] - a[1]) / length, -(b[0] - a[0]) / length]})
    ys, zs = [p[0] for p in points], [p[1] for p in points]
    box = {'min': [0, min(ys), min(zs)], 'max': [t, max(ys), max(zs)]}
    return {'bodies': [{'closed': True, 'bbox': box}]}, c.faces, c.edges


def failed(code, edit=lambda size: None):
    size = built(code)
    edit(size)
    return {row[1] for row in checker.evaluate(GEN.parse(code), *measured(size)).rows if not row[0]}


class Printed(unittest.TestCase):
    def test_every_row(self):
        keys = ('groove_d', 'width', 'top_h', 'side_b', 'thickness', 'hole_d', 'pitch', 'hole_h')
        self.assertEqual({r['key']: tuple(r[k] for k in keys) for r in cat.SIZES.values()}, PRINTED)

    def test_the_arc_leaves_a_straight_piece_of_the_lower_edge(self):
        """As drawn: the lower edge ends in a short straight piece on each side of the arc."""
        for dr, (arc, width, top, side, *_) in PRINTED.items():
            half = math.sqrt((arc / 2) ** 2 - (top - side) ** 2)
            self.assertGreater(half, 0, dr)
            self.assertLess(half, width / 2, dr)


class Shape(unittest.TestCase):
    def test_every_size_passes_its_check(self):
        for dr in PRINTED:
            with self.subTest(dr=dr):
                self.assertEqual(failed(f'LMST{dr}'), set())

    def test_swapped_heights_fail(self):
        def swap(size):                         # h and H change places
            for hole in size['holes']:
                hole['base'][2] = 25
            size['outline'] = [(y, z - 5) for y, z in size['outline']]
        bad = failed('LMST16', swap)
        self.assertIn('H bushing axis to the far edge', bad)
        self.assertIn('d hole, +Y side, at P/2 and h', bad)

    def test_an_upside_down_plate_fails(self):
        def turn(size):
            size['outline'] = [(-y, 34.5 - z) for y, z in size['outline']]        # about its own middle: the chamfers are at the bushing
        bad = failed('LMST16', turn)
        self.assertIn('C1 corner, +Y side: at the far edge', bad)
        self.assertNotIn('W width', bad)

    def test_a_wrong_size_fails_its_own_row(self):
        def hole(size): size['holes'][1]['base'][1] -= .02
        def arc(size): size['arc']['diameter'] += .02
        def thick(size): size['t'] += .02
        self.assertEqual(failed('LMST5', hole), {'d hole, -Y side, at P/2 and h', 'd hole, -Y side: through'})
        self.assertIn('D1 arc about the bushing axis', failed('LMST5', arc))
        self.assertIn('t thickness', failed('LMST5', thick))

    def test_a_missing_chamfer_fails(self):
        def square(size): size['outline'] = [p for p in size['outline'] if p not in ((9, 25), (10, 24))][:2] + [(10, 25)] + size['outline'][4:]
        bad = failed('LMST16', square)
        self.assertIn('C1 corner, +Y side: leg', bad)
        self.assertNotIn('C1 corner, -Y side: leg', bad)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_number_up_to_60(self):
        for dr in range(1, 61):
            self.assertEqual(self.same(f'LMST{dr}')[1] is None, dr in PRINTED, dr)

    def test_one_spelling_per_part(self):
        for code in ('lmst16', 'LMST-16', 'LMST 16'):
            self.assertEqual(self.same(code), ('LMST16', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertEqual(len(lines), 4)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for dr in PRINTED:
            self.assertEqual(registry.find(f'LMST{dr}').id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('lmst-fixing-plate').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])


if __name__ == '__main__':
    unittest.main()
