"""Both printed K directions must be measured independently."""
import importlib
import unittest
from math import sqrt
from unittest.mock import patch

BASE = 'vendors.misumi.sth.flanged-shaft-support.src.'
support = importlib.import_module(BASE+'support')
check = importlib.import_module(BASE+'check')


class SquareWidths(unittest.TestCase):
    def parts(self):
        for availability in (support.SQUARE_AVAILABILITY,
                             support.THICK_SQUARE_AVAILABILITY):
            for typ, sizes in availability.items():
                for size in sizes:
                    if typ in (support.THICK_TYPES | support.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                        continue
                    yield support.parse(typ+size)

    def test_second_probe_selects_other_pair_of_flat_centers(self):
        for part in self.parts():
            with self.subTest(code=part.code):
                points = []
                for direction in (-1, 1):
                    items = check.square_probe(part, direction)['params']['items']
                    a, b = [item['point'] for item in items]
                    self.assertEqual(a[0], float(part.spec['flange_t'])/2)
                    self.assertEqual(a[1], direction*a[2])
                    self.assertAlmostEqual(sum((x-y)**2 for x, y in zip(a,b))**.5,
                                           float(part.spec['square_width']))
                    # Each midpoint lies on the flange outside the sleeve.
                    self.assertGreater(sqrt(a[1]**2+a[2]**2),
                                       float(part.spec['sleeve_d'])/2)
                    points.append(a)
                self.assertAlmostEqual(sum(a*b for a,b in zip(points[0][1:], points[1][1:])), 0)

    def test_wrong_missing_and_nonfinite_second_measurements_fail(self):
        for part in self.parts():
            expected = float(part.spec['square_width'])
            for distance, valid in ((expected, True), (expected-1, False),
                                    (expected+1, False), (None, False),
                                    (float('nan'), False), (float('inf'), False)):
                results = [{}, {'faces': []}, {'distance_mm': float(part.spec['flange_t'])},
                           {'distance_mm': expected}, {'distance_mm': 1},
                           {'distance_mm': 2}, {'distance_mm': distance}]
                with self.subTest(code=part.code, distance=distance), patch.object(
                        check, 'run_measure', return_value=results) as run:
                    rows = check.check(part, 'design', 'out').rows
                    self.assertEqual(run.call_args.args[1][-1], check.square_probe(part, -1))
                    first = next(r for r in rows if r[1] == 'square flange width K')
                    second = next(r for r in rows if r[1] == 'square flange width K Y-Z')
                    self.assertIs(first[0], True)
                    self.assertIs(second[0], valid)
                    self.assertEqual(second[5], part.spec['source']+' p.'+part.spec['page'])

    def test_invalid_probe_direction_is_rejected(self):
        with self.assertRaises(ValueError):
            check.square_probe(support.parse('STHSB12'), 0)
