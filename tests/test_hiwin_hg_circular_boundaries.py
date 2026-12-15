"""Seam-split hole boundaries need complete, nonoverlapping circular evidence."""
import importlib
from math import cos, sin, pi
import unittest

checker = importlib.import_module('vendors.hiwin.hg.guideway.src.check')


def arc(start, stop, z=4):
    def point(angle):
        return [20+3*cos(angle), 10+3*sin(angle), z]
    return dict(start=point(start), mid=point((start+stop)/2),
                end=point(stop), length=3*(stop-start))


class CircularBoundaryTests(unittest.TestCase):
    def levels(self, edges):
        return checker.circular_levels(edges, [20, 10, 0], 6)

    def test_full_and_split_boundaries_in_both_directions(self):
        for cuts in ((0, 2*pi), (0, pi, 2*pi), (.4, 1, 4, .4+2*pi)):
            edges = [arc(a, b) for a, b in zip(cuts, cuts[1:])]
            self.assertEqual(self.levels(edges), [4])
            for edge in edges:
                edge['start'], edge['end'] = edge['end'], edge['start']
            self.assertEqual(self.levels(edges), [4])

    def test_missing_duplicate_or_wrong_boundaries_fail(self):
        halves = [arc(0, pi), arc(pi, 2*pi)]
        for edges in ([halves[0]], halves+[halves[0]],
                      [arc(0, pi), arc(pi+.1, 2*pi)],
                      [arc(0, pi), arc(0, pi)]):
            self.assertEqual(self.levels(edges), [])
        for field in ('length', 'mid'):
            edges = [arc(0, pi), arc(pi, 2*pi)]
            if field == 'length':
                edges[0]['length'] += .1
            else:
                edges[0]['mid'][0] += .5
            self.assertEqual(self.levels(edges), [])

    def test_boundaries_on_distinct_levels_are_not_combined(self):
        self.assertEqual(self.levels([arc(0, pi), arc(pi, 2*pi, z=5)]), [])
        self.assertEqual(self.levels([arc(0, 2*pi), arc(0, 2*pi, z=5)]), [4, 5])
