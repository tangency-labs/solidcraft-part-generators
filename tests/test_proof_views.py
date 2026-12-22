"""The projected views of a proof page: circles, outlines and dimension lines from hand-made CALCULATED replies."""
import math
import os
import sys
import unittest

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
from calculated_replies import Calculated
from runtime.proof.views import Body, View, rows


def pin(r=4.0, a=0.0, b=10.0, sweep=2 * math.pi, first=.3):
    c = Calculated()
    c.wall(0, (0, 1, 2), r, a, b)
    for x in (a, b):
        c.circle(0, (0, 1, 2), r, x, first, sweep)
        c.plane(0, 1 if x else -1, x, 1, 2)
    return Body(*c.replies())


class Views(unittest.TestCase):
    def test_circles_and_arcs(self):
        for sweep in (2 * math.pi, 4.0, 1.0, -2.0):
            for first in (0, .3, 2.5):
                circle = pin(sweep=sweep, first=first).circles("x", 0)
                self.assertEqual(len(circle), 1)
                self.assertAlmostEqual(circle[0].r, 4)
                self.assertAlmostEqual(math.dist(circle[0].center, (0, 1, 2)), 0)

    def test_side_view_is_the_outline(self):
        body = pin()
        self.assertEqual(body.reach(body.walls("x")[0]), (0, 10))
        view = View("side", "", "x", "z")
        view.draw(body)
        solid = [line for style, line in view.strokes if style == "solid"]
        corners = {tuple(round(v, 6) + 0 for v in p) for line in solid for p in line}
        self.assertEqual((len(solid), corners), (4, {(0, -2), (0, 6), (10, -2), (10, 6)}))

    def test_older_replies_in_a_list(self):
        c = Calculated()
        c.line((0, 0, 0), (1, 0, 0))
        faces, edges = c.replies()
        self.assertEqual(len(Body([faces], [edges]).lines()), 1)

    def test_picture_and_table_share_the_measured_value(self):
        view = View("side", "", "x", "-z")
        view.draw(pin(b=10.1))
        view.span("L", "end to end", (0, 1, 6), (10.1, 1, 6), "below", 10, "p.1")
        view.span("2", "short", (0, 1, 6), (0, 1, 5.9), "right", .1, "p.1")
        view.leader("C", "corner", (0, 1, -2), (-20, -30), 0, "1 or less", "p.1")
        text, width, height = view.svg()
        for words in (">L = 10.1<", ">0.1<", ">C 1 or less<"):
            self.assertIn(words, text)
        self.assertEqual([round(r["ours"], 6) for r in rows([view])], [10.1, .1, 0])
        self.assertGreater(height, 0)


if __name__ == "__main__":
    unittest.main()
