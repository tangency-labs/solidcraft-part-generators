"""Measured straight boundaries may be split, but not gapped or duplicated."""
import importlib
import unittest
from math import dist

CHECK = importlib.import_module('vendors.hiwin.hg.guideway.src.check')


def edge(start, end):
    return dict(start=start, end=end, mid=[(a+b)/2 for a, b in zip(start, end)],
                length=dist(start, end))


class LongitudinalTests(unittest.TestCase):
    def test_fragment_coverage_is_independent_of_order_and_direction(self):
        box = dict(min=[-10, -5, 0], max=[10, 5, 8])
        fragments = [edge([0, 2, 3], [-10, 2, 3]),
                     edge([10, 2, 3], [0, 2, 3])]
        self.assertEqual(CHECK.longitudinal_edges(fragments, box),
                         [edge([-10, 2, 3], [10, 2, 3])])
        for bad in ([fragments[0]], fragments+[fragments[0]],
                    [fragments[0], edge([.1, 2, 3], [10, 2, 3])],
                    [fragments[0], edge([-.1, 2, 3], [10, 2, 3])]):
            with self.subTest(edges=bad):
                self.assertEqual(CHECK.longitudinal_edges(bad, box), [])

    def test_neighboring_parallel_lines_are_not_joined(self):
        box = dict(min=[-10, -5, 0], max=[10, 5, 8])
        self.assertEqual(CHECK.longitudinal_edges([
            edge([-10, 2, 3], [0, 2, 3]),
            edge([0, 2.01, 3], [10, 2.01, 3])], box), [])
