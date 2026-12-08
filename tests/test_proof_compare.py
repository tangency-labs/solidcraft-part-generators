"""Outline comparisons on synthetic segments; PDF reading is outside these tests."""
import os, sys, unittest
from unittest.mock import patch
from types import ModuleType
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# drawing.sample needs no PDF reader. Isolate its eager pdfvec import, without
# importing or substituting any third-party package.
pdfvec = ModuleType('runtime.proof.pdfvec')
pdfvec.page_paths = pdfvec.in_clip = None
with patch.dict(sys.modules, {'runtime.proof.pdfvec': pdfvec}):
    from runtime.proof.compare import outline_distance
from runtime.proof.section import Edge


def compare(start=(0, 0), end=(2, 0), ours=((0, 0), (2, 0)), exclude=()):
    return outline_distance({'segments': [('l', [start, end])], 'stroke_mm': 0.2},
                            {'loops': [[Edge(*ours)]]}, exclude)


class OutlineDistance(unittest.TestCase):
    def test_identical(self):
        r = compare()
        self.assertEqual(r['samples'], 201)
        for key in ('max', 'max_kept', 'p95_kept', 'mean_kept', 'reverse_max'):
            self.assertAlmostEqual(r[key], 0)
        self.assertEqual(r['worst'], [])
        self.assertEqual(r['excluded'], [])
        self.assertEqual(r['stroke_mm'], 0.2)

    def test_parallel_negative_coordinates(self):
        r = compare((-2, -1), (0, -1), ((-2, -0.75), (0, -0.75)))
        for key in ('max', 'max_kept', 'p95_kept', 'mean_kept', 'reverse_max'):
            self.assertAlmostEqual(r[key], 0.25)
        self.assertEqual(r['worst'][0], {'at': [0.0, -1.0], 'mm': 0.25})
        self.assertLessEqual(len(r['worst']), 5)

    def test_direction_and_endpoint_projection(self):
        r = compare(ours=((0, 0), (1, 0)))
        self.assertAlmostEqual(r['max'], 1)
        self.assertAlmostEqual(r['reverse_max'], 0)
        self.assertAlmostEqual(r['p95_kept'], 0.9)
        # Samples at 0.01 intervals: distances 0, ..., 0, .01, ..., 1.
        self.assertAlmostEqual(r['mean_kept'], 50.5 / 201)

    def test_exclusion_boundary_and_all_excluded_fallback(self):
        r = compare(ours=((0, 0), (1, 0)), exclude=((2, 0, 0.5),))
        self.assertEqual(r['excluded'], [[2, 0, 0.5]])
        self.assertAlmostEqual(r['max'], 1)
        self.assertAlmostEqual(r['max_kept'], 0.49)
        all_out = compare(ours=((0, 0), (1, 0)), exclude=((1, 0, 5),))
        self.assertAlmostEqual(all_out['max_kept'], 1)

    def test_missing_segments_reports_key(self):
        with self.assertRaisesRegex(KeyError, 'segments'):
            outline_distance({}, {'loops': []})


if __name__ == '__main__':
    unittest.main()
