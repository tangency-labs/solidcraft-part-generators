"""Measured catalog paths remain separate from dimension assertions."""
import importlib
import unittest

proof = importlib.import_module('vendors.hiwin.qe.guideway.src.proof')


class MeasuredProfiles(unittest.TestCase):
    def test_curve_control_points_and_size_scaling(self):
        for shape in ('QEH', 'QEW'):
            reference = proof.measured_cap_segments(shape + '30CA')
            self.assertTrue(reference)
            self.assertTrue(any(kind == 'c' for kind, _ in reference))
            for kind, points in reference:
                self.assertEqual(len(points), 4 if kind == 'c' else 2)
            for size in (15, 20, 25, 35):
                model = f'{shape}{size}CA'
                scaled = proof.measured_cap_segments(model)
                self.assertEqual(len(reference), len(scaled))
                for (_, original), (_, actual) in zip(reference, scaled):
                    for a, b in zip(original, actual):
                        for axis, dimension in enumerate(('W', 'H')):
                            factor = float(proof.BLOCKS[model][dimension]) / float(proof.BLOCKS[shape+'30CA'][dimension])
                            self.assertAlmostEqual(b[axis], a[axis] * factor)
