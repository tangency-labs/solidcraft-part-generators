"""Independent coverage of the square-flange ordering matrix and flat probes."""
from test_ofb_flange import package
import unittest
from unittest.mock import patch
from ofb_flange_src.flange import samples, catalogue
from ofb_flange_src.square_check import evaluate, check
from ofb_flange_src.part import parse


class SquareFlange(unittest.TestCase):
    def test_every_size_and_length(self):
        codes = [c for c in samples() if c.startswith('MPTSZ')]
        self.assertEqual(len(codes), 43)
        for code in codes:
            spec = catalogue(code)
            self.assertEqual(parse(code).code, code)
            width = float(spec['square_width_mm'])
            for actual, valid in [((width, width), True), ((width, width+1), False), ((), False)]:
                rows = [r for r in evaluate(code, {}, [], widths=actual).rows
                        if r[1].startswith('W square')]
                self.assertEqual(len(rows), 2)
                self.assertEqual(all(r[0] is True for r in rows), valid)
                self.assertFalse(any(r[0] == 'GAP' for r in rows))

    def test_flat_face_probes_stay_between_bore_and_edge(self):
        from types import SimpleNamespace
        for code in samples():
            if not code.startswith('MPTSZ'):
                continue
            spec = catalogue(code)
            with patch('ofb_flange_src.square_check.round_check') as rounded:
                rounded.return_value = SimpleNamespace(rows=[], num=lambda *args: None)
                with patch('runtime.check.run_measure', return_value=[{}, {}]) as measure:
                    check(parse(code), object(), object(), measure=measure)
                commands = measure.call_args.args[1]
                self.assertEqual(len(commands), 2)
                for command in commands:
                    points = [item['point'] for item in command['params']['items']]
                    self.assertAlmostEqual(sum(v*v for v in points[0][1:])**.5,
                                           float(spec['square_width_mm'])/2)
                    self.assertEqual(points[0][1], -points[1][1])
                    self.assertEqual(points[0][2], -points[1][2])
