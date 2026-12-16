"""Outline comparisons on synthetic segments; PDF reading is outside these tests."""
import math, os, random, sys, time, unittest
from unittest.mock import patch
from types import ModuleType
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# drawing.sample needs no PDF reader. Isolate its eager pdfvec import, without
# importing or substituting any third-party package.
pdfvec = ModuleType('runtime.proof.pdfvec')
pdfvec.page_paths = pdfvec.in_clip = None
with patch.dict(sys.modules, {'runtime.proof.pdfvec': pdfvec}):
    from runtime.proof.compare import _Segs, outline_distance
from runtime.proof.section import Edge


def compare(start=(0, 0), end=(2, 0), ours=((0, 0), (2, 0)), exclude=()):
    return outline_distance({'segments': [('l', [start, end])], 'stroke_mm': 0.2},
                            {'loops': [[Edge(*ours)]]}, exclude)


class BruteSegments:
    def __init__(self, polys):
        self.segments = [(a, b) for poly in polys for a, b in zip(poly[:-1], poly[1:])]

    def dist(self, q):
        best = math.inf
        for a, b in self.segments:
            dx, dy = b[0] - a[0], b[1] - a[1]
            length2 = dx * dx + dy * dy
            t = 0 if length2 < 1e-18 else max(0, min(1, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / length2))
            best = min(best, math.hypot(a[0] + t * dx - q[0], a[1] + t * dy - q[1]))
        return best


class SegmentSearch(unittest.TestCase):
    def test_random_and_degenerate_against_brute_force(self):
        rng = random.Random(412)
        for scale in (0.001, 1, 1000):
            point = lambda: (rng.uniform(-scale, scale), rng.uniform(-scale, scale))
            polys = [[point(), point()] for _ in range(150)]
            polys += [[(0, 0), (0, 0)], [(0, 0), (1e-10, 0)],
                      [(-scale, 0), (scale, 0)]]
            fast, brute = _Segs(polys), BruteSegments(polys)
            points = [point() for _ in range(200)] + [(1e6, -1e6), (0, 0), (0.5, 0.5)]
            points += [p for poly in polys for p in poly]
            for q in points:
                self.assertAlmostEqual(fast.dist(q), brute.dist(q), delta=1e-9)
        self.assertEqual(_Segs([]).dist((0, 0)), math.inf)

    def test_all_reported_figures_against_brute_force(self):
        drawing = {'segments': [('l', [(-2, 1), (3, 2)]),
                                ('l', [(1, -1), (1, 2)])], 'stroke_mm': 0.2}
        props = {'loops': [[Edge((-2, 0), (3, 0)), Edge((3, 0), (3, 2))]]}
        fast = outline_distance(drawing, props, ((0, 0, 0.5),))
        with patch('runtime.proof.compare._Segs', BruteSegments):
            brute = outline_distance(drawing, props, ((0, 0, 0.5),))
        self.assertEqual(fast, brute)

    def test_100000_points_under_five_cpu_seconds(self):
        # A detailed synthetic outline and distant points: empty grid rings used
        # to dominate this case. Use distinct points so caching cannot hide cost.
        polys = [[(i * 0.1, math.sin(i)), ((i + 1) * 0.1, math.sin(i + 1))]
                 for i in range(256)]
        start = time.process_time()
        search = _Segs(polys)
        distances = [search.dist((i * 0.0003, 30 + i * 0.00001)) for i in range(100000)]
        elapsed = time.process_time() - start
        self.assertTrue(all(math.isfinite(d) for d in distances))
        self.assertLess(elapsed, 5.0, f"100,000 queries took {elapsed:.3f} CPU seconds")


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
