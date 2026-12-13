"""Front proof dimensions use section geometry, including missing-edge cases."""
import importlib
import math
import unittest
from runtime.proof.section import Edge

proof = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.proof')
support = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.support')


def circle(y, z, r):
    return [Edge((y+r, z), (y+r, z), (y-r, z))]


def section(part):
    spec = part.spec
    h = float(spec['flange_d'])/2
    outer = circle(0, 0, h)
    if part.square:
        q = float(spec['square_width'])/math.sqrt(2)
        outer = [Edge((q, 0), (0, q)), Edge((0, q), (-q, 0)),
                 Edge((-q, 0), (0, -q)), Edge((0, -q), (q, 0))]
    pitch = float(spec['pitch'])/2
    return dict(bbox=[-h, h, -h, h], loops=[outer,
        circle(0, 0, float(part.size.rstrip('M'))/2)] +
        [circle(y, z, part.mounting_d/2) for y, z in
         ((pitch, 0), (-pitch, 0), (0, pitch), (0, -pitch))])


class FrontDimensions(unittest.TestCase):
    def test_all_supported_sizes_options_and_shapes(self):
        for availability in (support.AVAILABILITY, support.THICK_AVAILABILITY,
                             support.SQUARE_AVAILABILITY, support.THICK_SQUARE_AVAILABILITY):
            for typ, sizes in availability.items():
                for size in sizes:
                    part = support.parse(typ+size)
                    with self.subTest(code=part.code):
                        rows = proof.dimensions(part.code, section(part), {})
                        self.assertEqual(len(rows), 10 if part.square else 8)
                        for row in rows:
                            self.assertAlmostEqual(row['ours'], row['printed'])

    def test_missing_and_wrong_holes_do_not_echo_expected_values(self):
        part = support.parse('STHRB12')
        props = section(part)
        props['loops'].pop()
        rows = {r['item']: r for r in proof.dimensions(part.code, props, {})}
        self.assertIsNone(rows['Mounting hole 4 diameter']['ours'])
        self.assertIsNone(rows['Mounting pitch P Y']['ours'])
        props = section(part)
        props['loops'][2] = circle(13, 0, 3)
        rows = {r['item']: r for r in proof.dimensions(part.code, props, {})}
        self.assertEqual(rows['Mounting hole 1 diameter']['ours'], 6)
        self.assertNotEqual(rows['Mounting hole 1 diameter']['printed'], 6)

    def test_split_circle_is_one_hole_and_open_arc_is_not_a_hole(self):
        part = support.parse('STHRB12')
        props = section(part)
        r = part.mounting_d/2
        a, b = (13+r, 0), (13-r, 0)
        props['loops'][2] = [Edge(a, b, (13, r)), Edge(b, a, (13, -r))]
        rows = {r['item']: r for r in proof.dimensions(part.code, props, {})}
        self.assertAlmostEqual(rows['Mounting hole 1 diameter']['ours'], part.mounting_d)
        props['loops'][2].pop()
        rows = {r['item']: r for r in proof.dimensions(part.code, props, {})}
        self.assertIsNone(rows['Mounting hole 1 diameter']['ours'])

    def test_missing_flats_are_missing_measurements(self):
        part = support.parse('STHSB12')
        props = section(part)
        props['loops'][0] = circle(0, 0, 18)
        rows = proof.dimensions(part.code, props, {})
        self.assertTrue(all(r['ours'] is None for r in rows if r['item'].startswith('Square')))


    def test_repeated_or_backtracking_arcs_are_missing_measurements(self):
        part = support.parse('STHRB12')
        r = part.mounting_d/2
        a, b = (13+r, 0), (13-r, 0)
        upper = Edge(a, b, (13, r))
        for loop in ([upper, upper], [upper, upper.reversed()]):
            with self.subTest(sweeps=[edge.sw for edge in loop]):
                props = section(part)
                props['loops'][2] = loop
                rows = {row['item']: row for row in proof.dimensions(part.code, props, {})}
                self.assertIsNone(rows['Mounting hole 1 diameter']['ours'])
                self.assertIsNone(rows['Mounting pitch P Y']['ours'])

    def test_clockwise_split_circle_is_measured(self):
        part = support.parse('STHRB12')
        props = section(part)
        r = part.mounting_d/2
        a, b = (13+r, 0), (13-r, 0)
        loop = [Edge(a, b, (13, r)), Edge(b, a, (13, -r))]
        props['loops'][2] = [edge.reversed() for edge in reversed(loop)]
        rows = {row['item']: row for row in proof.dimensions(part.code, props, {})}
        self.assertAlmostEqual(rows['Mounting hole 1 diameter']['ours'], part.mounting_d)

    def test_nonfinite_circle_is_missing_measurement(self):
        part = support.parse('STHRB12')
        for value in (float('nan'), float('inf')):
            props = section(part)
            props['loops'][2][0].sw = value
            rows = {row['item']: row for row in proof.dimensions(part.code, props, {})}
            self.assertIsNone(rows['Mounting hole 1 diameter']['ours'])
