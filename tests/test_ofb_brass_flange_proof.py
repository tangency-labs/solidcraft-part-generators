"""Round brass flange overlays cover both mounting patterns and every length."""
import unittest
from runtime import registry


class BrassFlangeProof(unittest.TestCase):
    def test_all_sizes_and_lengths(self):
        gen = registry.find('MPTZ6-15')
        flange = gen.module('flange')
        proof = gen.module('proof')
        hooks = gen.module('brass_flange_proof')
        codes = [c for c in flange.samples() if c.startswith('MPTZ')]
        self.assertEqual(len(codes), 43)
        self.assertEqual(len(hooks.DRAWINGS), 12)
        for code in codes:
            with self.subTest(code=code):
                row = flange.catalogue(code)
                spec = proof.drawing(code)
                self.assertEqual(spec['clip'], hooks.CLIPS['MPTZ'+row['hole_count']])
                self.assertEqual((spec['plane'], spec['at']), ('x', 0))
                self.assertIn('p.447', spec['source_html'])
                diameter = float(row['flange_d_mm'])
                self.assertEqual(spec['size_mm'], (diameter, diameter))
                for offset in (0, 1):
                    rows = proof.dimensions(code, {'bbox': [0, diameter+offset, 0, diameter+offset]}, {})
                    self.assertTrue(all((abs(r['ours']-r['printed']) <= r['tol']) == (offset == 0) for r in rows))
                self.assertEqual(proof.independent(code, {}, {}), [])
                self.assertIn('Diagnostic', proof.notes(code, {}, {})[0])

    def test_invalid_and_other_families(self):
        hook = registry.find('MPTZ6-15').module('brass_flange_proof')
        for code in ('MPTZ7-15', 'MPTZ6-11', 'MPTSZ6-15', 'MPKZ6-10'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                hook.drawing(code)
