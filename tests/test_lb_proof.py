"""Proof planes and catalog outline selection, without rendering dependencies."""
import unittest
from unittest.mock import patch
from runtime import registry


class Proof(unittest.TestCase):
    def setUp(self):
        self.hook = registry.find('LMU12').module('proof')

    def test_tangent_planes_follow_each_catalog_size(self):
        for code, field in [('LMU12', 'end_r'), ('LMUT12', 'end_r'), ('LMK12', 'end_c')]:
            part = registry.find(code).parse(code)
            drawing = self.hook.drawing(code)
            self.assertEqual(drawing['plane'], 'x')
            self.assertEqual(drawing['at'], float(part.spec[field]))
        self.assertEqual(self.hook.drawing('LHFS12')['at'], 0)

    def test_rim_rejects_dimension_lines_and_broken_arcs(self):
        def path(items, width=.567):
            return dict(op='stroke', width=width, items=items)
        circle = path([('c', (1025, 222), (1058, 222), (1058, 255), (1025, 255))])
        line = path([('l', (1025, 222), (1058, 222))])
        thin = dict(circle, width=.2)
        broken = path([('c', (1025, 222), (1030, 224), (1035, 228), (1040, 232))])
        with patch('runtime.proof.pdfvec.page_paths', return_value=[line, thin, broken, circle]), patch('runtime.proof.drawing.outline', return_value={}) as output:
            self.hook.outline('LMU12', 'unused.pdf', self.hook.drawing('LMU12'))
        self.assertEqual(output.call_args.kwargs['paths'], [circle])

    def test_rotated_frame_keeps_all_four_corners(self):
        from runtime.proof.frame import bounds
        self.assertEqual(bounds([(-1, -1), (1, 1)], [1, 1, -1, 1, 0, 0]),
                         [(-2, -2), (2, 2)])

    def test_square_missing_sides_refuses_partial_outline(self):
        with patch('runtime.proof.pdfvec.page_paths', return_value=[]):
            with self.assertRaisesRegex(ValueError, 'all square flange sides'):
                self.hook.outline('LHFS12', 'unused.pdf', self.hook.drawing('LHFS12'))
