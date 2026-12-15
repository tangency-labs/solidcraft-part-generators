"""Offline camera framing for every EG size and insertion kind."""
import unittest
from vendors.hiwin.eg.guideway.src.catalogue import parse
from vendors.hiwin.eg.guideway.src.shots import views


class EgShots(unittest.TestCase):
    def test_standalone_blocks_are_centered_and_fit_the_widest_axis(self):
        for size in ('15', '20', '25', '30', '35'):
            for series, mount in (('EGH', 'A'), ('EGW', 'A'), ('EGW', 'B')):
                for load in ('S', 'C'):
                    code = series+size+load+mount
                    with self.subTest(code=code):
                        part = parse(code)
                        name, camera = views(part)[0]
                        self.assertEqual(name, '')
                        self.assertEqual(camera['target'],
                                         [0, 0, (part.block['H']+part.block['H1'])/2])
                        self.assertGreaterEqual(camera['distance'], 2*part.block['W'])
                        self.assertGreaterEqual(camera['distance'], 2*part.block['L'])

    def test_rail_and_assembly_have_distinct_height_centers(self):
        rail = parse('EGR20R1000')
        assembly = parse('EGW20SA1R500')
        self.assertEqual(views(rail)[0][1]['target'], [500, 0, rail.rail['HR']/2])
        self.assertEqual(views(assembly)[0][1]['target'], [250, 0, assembly.block['H']/2])
        self.assertEqual(views(assembly)[0][1]['distance'], 1000)
