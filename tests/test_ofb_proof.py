"""Straight overlays must preserve size-specific scales and printed fit limits."""
import unittest
from runtime import registry


class StraightProof(unittest.TestCase):
    def setUp(self):
        gen = registry.find('MPBZ6-10')
        self.proof = gen.module('proof')
        self.straight = gen.module('straight')

    def test_every_size_and_length_has_a_front_face_overlay(self):
        self.assertEqual(set(self.proof.DRAWINGS), set(self.straight.SIZES))
        for code in self.straight.samples():
            with self.subTest(code=code):
                row = self.straight.catalogue(code)
                spec = self.proof.drawing(code)
                diameter = float(row['outer_mm'])
                self.assertEqual(spec['size_mm'], (diameter, diameter))
                self.assertEqual((spec['plane'], spec['at']), ('x', 0))
                self.assertEqual(spec['page'], 0)
                self.assertEqual(spec['stroke_pt'], .567)
                self.assertIn(row['page'], spec['source_html'])
                self.assertTrue(all('diagnostic' in s.lower() for s in
                                    self.proof.notes(code, {}, {})[:1]))

    def test_wrong_section_span_is_not_hidden_by_schematic_scaling(self):
        for code in self.straight.samples():
            row = self.straight.catalogue(code)
            lo = float(row['outer_mm']) + float(row['outer_lower_mm'])
            hi = float(row['outer_mm']) + float(row['outer_upper_mm'])
            mid = (lo+hi)/2
            rows = self.proof.dimensions(code, {'bbox': [-mid/2, mid/2, -mid/2, mid/2]}, {})
            self.assertEqual(len(rows), 2)
            for r in rows:
                self.assertEqual(r['ours'], mid)
                self.assertEqual(r['tol'], (hi-lo)/2)
            wrong = self.proof.dimensions(code, {'bbox': [0, hi+1, 0, hi+1]}, {})
            self.assertTrue(all(abs(r['ours']-r['printed']) > r['tol'] for r in wrong))
            self.assertEqual(self.proof.independent(code, {}, {}), [])

    def test_other_families_are_not_given_a_straight_drawing(self):
        with self.assertRaises(ValueError):
            self.proof.drawing('MPKZ6-10')
