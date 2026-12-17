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
                    if typ in (support.THICK_TYPES | support.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                        continue
                    part = support.parse(typ+size)
                    with self.subTest(code=part.code):
                        rows = proof.dimensions(part.code, section(part), {})
                        self.assertEqual(len(rows), (24 if part.square else 22) -
                                         (4 if part.thick and not part.spec['hole_d'] else 0))
                        for row in rows:
                            from runtime.proof.page import evaluate
                            self.assertTrue(evaluate(row)[1])

    def test_shifted_flange_fails_even_with_correct_spans(self):
        from runtime.proof.page import evaluate
        for typ, sizes in (('STHRB', support.SIZES), ('STHSB', support.SQUARE_SIZES),
                           ('STHRBN', support.THICK_SIZES),
                           ('STHSBN', support.THICK_SQUARE_SIZES)):
            for size in sizes:
                if typ in (support.THICK_TYPES | support.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                    continue
                part = support.parse(typ+size)
                for axis in (0, 1):
                    for shift in (-.1, 0, .1):
                        props = section(part)
                        props['bbox'][2*axis] += shift
                        props['bbox'][2*axis+1] += shift
                        rows = proof.dimensions(part.code, props, {})
                        datum = [r for r in rows if 'from shaft axis' in r['item']]
                        with self.subTest(code=part.code, axis=axis, shift=shift):
                            self.assertEqual(len(datum), 4)
                            self.assertEqual(sum(not evaluate(r)[1] for r in datum),
                                             0 if shift == 0 else 2)
                            self.assertTrue(all(evaluate(r)[1] for r in rows[:2]))
                            self.assertTrue(all('p.'+part.spec['page'] in r['note']
                                                for r in datum))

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


    def test_bore_h7_limits_for_every_family_and_size(self):
        from runtime.proof.page import evaluate
        for typ, sizes in (('STHRB', support.SIZES), ('STHSB', support.SQUARE_SIZES),
                           ('STHRBN', support.THICK_SIZES),
                           ('STHSBN', support.THICK_SQUARE_SIZES)):
            for size in sizes:
                if typ in (support.THICK_TYPES | support.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                    continue
                part = support.parse(typ+size)
                nominal = float(size.rstrip('M'))
                upper = nominal+float(part.spec['bore_tol'])
                for diameter, expected in ((nominal, True), (upper, True),
                                           (nominal-1e-7, True), (upper+1e-7, True),
                                           (nominal-2e-6, False), (upper+2e-6, False)):
                    with self.subTest(code=part.code, diameter=diameter):
                        props = section(part)
                        props['loops'][1] = circle(0, 0, diameter/2)
                        row = next(r for r in proof.dimensions(part.code, props, {})
                                   if r['item'].startswith('Bore D'))
                        self.assertEqual(evaluate(row)[1], expected)
                        self.assertAlmostEqual(row['ours'], diameter)
                        self.assertIn('printed limits', row['note'])

    def test_missing_ambiguous_and_open_bores_stay_missing(self):
        part = support.parse('STHRB12')
        for replacement in ([], [circle(0, 0, 6), circle(0, 0, 6)],
                            [[Edge((6, 0), (-6, 0), (0, 6))]],
                            [circle(.01, 0, 6)], [circle(float('nan'), 0, 6)]):
            props = section(part)
            props['loops'][1:2] = replacement
            row = next(r for r in proof.dimensions(part.code, props, {})
                       if r['item'].startswith('Bore D'))
            self.assertIsNone(row['ours'])


class MountingPatternCount(unittest.TestCase):
    def test_extra_missing_and_duplicate_holes_fail_independently(self):
        from runtime.proof.page import evaluate
        for typ, sizes in (('STHRB', support.SIZES), ('STHSB', support.SQUARE_SIZES),
                           ('STHRBN', support.THICK_SIZES),
                           ('STHSBN', support.THICK_SQUARE_SIZES)):
            for size in sizes:
                if typ in (support.THICK_TYPES | support.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                    continue
                part = support.parse(typ+size)
                for mode in ('complete', 'extra', 'duplicate', 'missing'):
                    props = section(part)
                    if mode == 'extra':
                        props['loops'].append(circle(1, 1, .1))
                    elif mode == 'duplicate':
                        props['loops'].append(props['loops'][-1])
                    elif mode == 'missing':
                        props['loops'].pop()
                    row = next(row for row in proof.dimensions(part.code, props, {})
                               if row['item'] == 'Mounting hole count')
                    with self.subTest(code=part.code, mode=mode):
                        self.assertEqual(row['ours'], 4 if mode == 'complete' else
                                         3 if mode == 'missing' else 5)
                        self.assertEqual(evaluate(row)[1], mode == 'complete')
                        self.assertIn('p.'+part.spec['page'], row['note'])


class MountingCoordinates(unittest.TestCase):
    def test_every_size_displaced_and_ambiguous_stations(self):
        from runtime.proof.page import evaluate
        for availability in (support.AVAILABILITY, support.THICK_AVAILABILITY,
                             support.SQUARE_AVAILABILITY, support.THICK_SQUARE_AVAILABILITY):
            for typ, sizes in availability.items():
                for size in sizes:
                    if typ in (support.THICK_TYPES | support.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                        continue
                    part = support.parse(typ+size)
                    for mode in ('correct', 'radial', 'centerline', 'missing', 'duplicate'):
                        props = section(part)
                        pitch = float(part.spec['pitch'])/2
                        if mode == 'radial':
                            props['loops'][2] = circle(pitch+.1, 0, part.mounting_d/2)
                        elif mode == 'centerline':
                            props['loops'][2] = circle(pitch, .1, part.mounting_d/2)
                        elif mode == 'missing':
                            del props['loops'][2]
                        elif mode == 'duplicate':
                            props['loops'].append(props['loops'][2])
                        rows = [r for r in proof.dimensions(part.code, props, {})
                                if r['item'].endswith('coordinate')]
                        with self.subTest(code=part.code, mode=mode):
                            self.assertEqual(len(rows), 8)
                            failed = [r for r in rows if not evaluate(r)[1]]
                            self.assertEqual(len(failed), 0 if mode == 'correct' else
                                             2 if mode in ('missing', 'duplicate') else 1)
                            if mode in ('radial', 'centerline'):
                                self.assertAlmostEqual(failed[0]['ours']-failed[0]['printed'], .1)
                            if mode in ('missing', 'duplicate'):
                                self.assertTrue(all(r['ours'] is None for r in failed))
                            self.assertTrue(all('p.'+part.spec['page'] in r['note'] for r in rows))

    def test_translated_pattern_keeps_pitch_but_fails_coordinates(self):
        from runtime.proof.page import evaluate
        part = support.parse('STHRB12')
        props = section(part)
        pitch = float(part.spec['pitch'])/2
        props['loops'][2:] = [circle(y+.1, z+.1, part.mounting_d/2)
                              for y, z in ((pitch, 0), (-pitch, 0), (0, pitch), (0, -pitch))]
        rows = proof.dimensions(part.code, props, {})
        self.assertTrue(all(evaluate(r)[1] for r in rows if r['item'].startswith('Mounting pitch')))
        self.assertEqual(sum(not evaluate(r)[1] for r in rows
                             if r['item'].endswith('coordinate')), 8)
