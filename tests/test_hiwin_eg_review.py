"""Nonstandard rail ends must not inherit the standard-length Es limit."""
import unittest
from vendors.hiwin.eg.guideway.src.catalogue import parse


class RailEndReview(unittest.TestCase):
    def test_nonstandard_end_below_standard_es(self):
        # S15 p.56 Eq.2.2: 500 = (9-1)*60 + 2*10.
        part = parse('EGR20R500')
        self.assertEqual(part.holes, 9)
        self.assertEqual(part.end_distance, 10)
        self.assertLess(part.end_distance, part.rail['Es'])
