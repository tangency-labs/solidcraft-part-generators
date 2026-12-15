"""Preparatory MPSZ overlays must never enable an unsupported insertion."""
import unittest
from runtime import registry


class CountersunkProof(unittest.TestCase):
    def test_every_size_and_length(self):
        gen = registry.find('MPKZ6-10')
        proof = gen.module('countersunk_proof')
        inventory = gen.module('countersunk')
        self.assertEqual(len(proof.DRAWINGS), 13)
        for code in inventory.samples():
            with self.subTest(code=code):
                row = inventory.catalogue(code)
                spec = proof.drawing(code)
                diameter = float(row['flange_d_mm'])
                self.assertEqual(spec['size_mm'], (diameter, diameter))
                self.assertEqual((spec['plane'], spec['at'], spec['page']), ('x', 0, 0))
                self.assertEqual(spec['clip'], proof.CLIPS[row['hole_count']])
                self.assertEqual(spec['stroke_pt'], .510)
                dims = proof.dimensions(code, {'bbox': [0, diameter, 0, diameter]}, {})
                self.assertTrue(all(r['printed'] == r['ours'] for r in dims))
                wrong = proof.dimensions(code, {'bbox': [0, diameter+1, 0, diameter+1]}, {})
                self.assertTrue(all(abs(r['printed']-r['ours']) > r['tol'] for r in wrong))
                self.assertIn('insertion remains refused', ' '.join(proof.notes(code, {}, {})))
                with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                    gen.parse(code)

    def test_other_types_and_invalid_lengths_refused(self):
        proof = registry.find('MPKZ6-10').module('countersunk_proof')
        for code in ('MPKZ6-10', 'MPSZ8-10', 'MPSZ13-12', 'MPSZ6-10-T'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                proof.drawing(code)
