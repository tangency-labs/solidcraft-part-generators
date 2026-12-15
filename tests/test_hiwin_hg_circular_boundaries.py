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

    def test_many_small_gaps_or_overlaps_cannot_accumulate(self):
        # Each join is within 0.005 mm, but the total missing/duplicate
        # circumference exceeds the boundary measurement tolerance.
        for offset in (-.001, .001):
            edges = [arc(i*pi/4, (i+1)*pi/4+offset)
                     for i in range(8)]
            self.assertEqual(self.levels(edges), [])


class BlockDepthBoundaryTests(unittest.TestCase):
    def test_every_catalog_block_depth_requires_both_measured_boundaries(self):
        from runtime.check import Rows
        from runtime.table import read_csv
        catalog = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue')
        for detail in read_csv(catalog.DATA / 'block-details.csv'):
            part = catalog.parse(detail['key'])
            block = part.block
            diameter = (block['hole_d'] if block['hole'] == 'through'
                        else float(block['M'][1:]))
            radius = diameter/2
            for damage in ('none', 'missing', 'shifted', 'wrong_depth'):
                with self.subTest(code=detail['key'], damage=damage):
                    faces, edges = [], []
                    for x in (-block['C']/2, block['C']/2):
                        for y in (-block['B']/2, block['B']/2):
                            faces.append(dict(cylinder=dict(radius=radius,
                                         axis=[0, 0, 1], origin=[x, y, 0])))
                            levels = [block['H']-block['M_depth'], block['H']]
                            if damage == 'missing':
                                levels.pop()
                            elif damage == 'shifted':
                                levels = [z+1 for z in levels]
                            elif damage == 'wrong_depth':
                                levels[0] -= 1
                            for z in levels:
                                for a, b in ((0, pi), (pi, 2*pi)):
                                    def point(t):
                                        return [x+radius*cos(t), y+radius*sin(t), z]
                                    edges.append(dict(start=point(a), mid=point((a+b)/2),
                                                      end=point(b), length=radius*(b-a)))
                    rows = Rows()
                    checker.hole_depths(rows, edges, faces, part, block)
                    # Four axes and three measurement rows per hole. Missing
                    # evidence must remain FAIL, never a declared GAP.
                    self.assertEqual(len(rows.rows), 13)
                    if damage == 'none':
                        self.assertTrue(all(r[0] is True for r in rows.rows))
                    else:
                        self.assertTrue(any(r[0] is False for r in rows.rows))
