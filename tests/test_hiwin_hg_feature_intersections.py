"""Check intended feature intersections against independent catalog dimensions.

These arithmetic checks do not build solids or establish CAD regeneration.
"""
import importlib
import unittest

from runtime.table import read_csv

HG = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue')


class FeatureIntersectionTests(unittest.TestCase):
    def test_every_block_has_material_at_ports_and_mounting_axes(self):
        for detail in read_csv(HG.DATA / 'block-details.csv'):
            with self.subTest(code=detail['key']):
                part = HG.parse(detail['key'])
                b = part.block
                # End bodies extend from L1/2 to L/2 on each side.
                top_x = b['C']/2 + float(detail['K1'])
                side_x = b['L1']/2 + float(detail['K2'])
                for x in (top_x, side_x):
                    self.assertGreater(x, b['L1']/2)
                    self.assertLess(x, b['L']/2)
                self.assertGreater(b['H']-float(detail['H3']), b['H1'])
                self.assertLess(b['H']-float(detail['H3']), b['H'])
                self.assertGreater(b['H']-float(detail['H2']), b['H1'])
                self.assertLess(b['H']-float(detail['H2']), b['H'])
                self.assertLess(b['C'], b['L1'])
                self.assertLess(b['B'], b['W'])
                self.assertGreater(float(detail['T']), 0)
                self.assertLess(float(detail['T']), b['H']-b['H1'])
