"""Bronze flange diagnostic sections cover both families and mounting patterns."""
import unittest
from runtime import registry


class BronzeFlangeProof(unittest.TestCase):
    def test_all_sizes_and_lengths(self):
        gen = registry.find('SHTZ6-15')
        flange = gen.module('bronze_flange')
        proof = gen.module('proof')
        hooks = gen.module('bronze_flange_proof')
        codes = flange.samples()
        self.assertEqual(len(codes), 50)
        self.assertEqual(len(hooks.DRAWINGS), 16)
        for code in codes:
            with self.subTest(code=code):
                row = flange.catalogue(code)
                spec = proof.drawing(code)
                self.assertEqual(spec['clip'], hooks.CLIPS[row['type']+row['hole_count']])
                self.assertEqual((spec['plane'], spec['at']), ('x', 0))
                self.assertIn('p.450', spec['source_html'])
                height = float(row['flange_d_mm'])
                width = float(row['outer_mm'])+6 if row['type'] == 'SHTNZ' else height
                self.assertEqual(spec['size_mm'], (width, height))
                for dy, dz in ((0, 0), (1, 0), (0, 1)):
                    rows = proof.dimensions(code, {'bbox': [0, width+dy, 0, height+dz]}, {})
                    self.assertEqual([abs(r['ours']-r['printed']) <= r['tol'] for r in rows],
                                     [dy == 0, dz == 0])
                self.assertEqual(proof.independent(code, {}, {}), [])
                self.assertIn('Diagnostic', proof.notes(code, {}, {})[0])

    def test_invalid_and_other_families(self):
        hook = registry.find('SHTZ6-15').module('bronze_flange_proof')
        for code in ('SHTZ7-15', 'SHTNZ6-20', 'MPTZ6-15', 'SHFZ6-10'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                hook.drawing(code)
