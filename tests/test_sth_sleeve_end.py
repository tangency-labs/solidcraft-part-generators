"""The printed sleeve length must reach the sleeve end, not just the bbox."""
import importlib
import unittest
from unittest.mock import patch

support = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.support')
check = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.check')


class SleeveEnd(unittest.TestCase):
    def parts(self):
        for availability in (support.AVAILABILITY, support.THICK_AVAILABILITY,
                             support.SQUARE_AVAILABILITY, support.THICK_SQUARE_AVAILABILITY):
            for typ, sizes in availability.items():
                for size in sizes:
                    yield support.parse(typ+size)

    def test_probe_is_on_annulus_for_every_size_and_length(self):
        for part in self.parts():
            with self.subTest(code=part.code):
                items = check.sleeve_end_probe(part)['params']['items']
                long = part.type_spec['long_sleeve'] == 'true'
                length = float(part.spec['long_length' if long else 'length'])
                self.assertEqual([item['point'][0] for item in items], [0, length])
                for item in items:
                    self.assertEqual(item['body'], part.code)
                    x, y, z = item['point']
                    self.assertEqual(z, 0)
                    self.assertGreater(y, float(part.size.rstrip('M'))/2)
                    self.assertLess(y, float(part.spec['sleeve_d'])/2)

    def test_wrong_or_absent_end_distance_fails_for_every_size(self):
        for part in self.parts():
            long = part.type_spec['long_sleeve'] == 'true'
            length = float(part.spec['long_length' if long else 'length'])
            for measured, expected in ((length, True), (length-1, False),
                                       (length+1, False), (None, False)):
                with self.subTest(code=part.code, distance=measured):
                    row, = check.sleeve_end_rows(part, measured).rows
                    self.assertIs(row[0], expected)
                    self.assertEqual(row[5], part.spec['source']+' p.'+part.spec['page'])

    def test_actual_probe_result_is_used_for_round_and_square(self):
        for code in ('STHRB12', 'STHSB12', 'STHRBN12', 'STHSBN12'):
            part = support.parse(code)
            results = [{}, {'faces': []}, {'distance_mm': 6}]
            if part.square:
                results.append({'distance_mm': float(part.spec['square_width'])})
            results.append({'distance_mm': 2})
            with self.subTest(code=code), patch.object(check, 'run_measure', return_value=results) as run:
                rows = check.check(part, 'design', 'out').rows
                self.assertEqual(run.call_args.args[1][-1], check.sleeve_end_probe(part))
                row = next(r for r in rows if r[1].startswith('sleeve end from'))
                self.assertIs(row[0], False)
                self.assertEqual(float(row[3]), 2)
