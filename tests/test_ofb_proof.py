"""Straight overlays must preserve size-specific scales and printed fit limits."""
import unittest
from runtime import registry


class StraightProof(unittest.TestCase):
    def setUp(self):
        gen = registry.find('MPBZ6-10')
        self.proof = gen.module('proof')
        self.straight = gen.module('straight')

    def test_every_size_and_length_has_a_front_face_overlay(self):
        self.assertEqual({key for key in self.proof.DRAWINGS if key[0].startswith("MPBZ")}, set(self.straight.SIZES))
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
            self.proof.drawing('MPTZ6-15')


class ThrustProof(unittest.TestCase):
    def test_every_printed_size_and_length(self):
        proof = registry.find('MPKZ6-10').module('thrust_proof')
        self.assertEqual(len(proof.DRAWINGS), 27)
        for (kind, size), row in proof.ROWS.items():
            for length in row['lengths_mm'].split('|'):
                code = kind+size+'-'+length
                with self.subTest(code=code):
                    spec = proof.drawing(code)
                    diameter = float(row['flange_d_mm'])
                    self.assertEqual(spec['size_mm'], (diameter, diameter))
                    self.assertEqual((spec['plane'], spec['at']), ('x', 0))
                    self.assertEqual(spec['stroke_pt'], .510)
                    bbox = [-diameter/2, diameter/2, -diameter/2, diameter/2]
                    rows = proof.dimensions(code, {'bbox': bbox}, {})
                    self.assertTrue(all(r['ours'] == r['printed'] for r in rows))
                    wrong = proof.dimensions(code, {'bbox': [0, diameter+1, 0, diameter+1]}, {})
                    self.assertTrue(all(abs(r['ours']-r['printed']) > r['tol'] for r in wrong))
                    routed = registry.find(code).module('proof')
                    self.assertEqual(routed.drawing(code), spec)
                    self.assertEqual(routed.dimensions(code, {'bbox': bbox}, {}), rows)
                    self.assertEqual(routed.independent(code, {}, {}), [])
                    self.assertIn('Diagnostic', routed.notes(code, {}, {})[0])

    def test_mounting_count_selects_correct_front_artwork(self):
        proof = registry.find('MPKZ6-10').module('thrust_proof')
        self.assertEqual(proof.drawing('MPKZ12-12')['clip'], proof.CLIPS['MPKZ2'])
        self.assertEqual(proof.drawing('MPKZ15-12')['clip'], proof.CLIPS['MPKZ4'])
        for code in ('MPSZ6-10', 'MPKZ13-12', 'MPGZ6-11'):
            with self.assertRaises(ValueError):
                proof.drawing(code)
