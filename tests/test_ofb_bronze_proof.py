"""Bronze overlays preserve printed fits and route every discrete length."""
import unittest
from runtime import registry


class BronzeProof(unittest.TestCase):
    def test_every_size_and_length(self):
        gen = registry.find('SHBZ6-10')
        bronze = gen.module('bronze')
        proof = gen.module('proof')
        hooks = gen.module('bronze_proof')
        self.assertEqual(set(hooks.DRAWINGS), set(bronze.SIZES))
        for code in bronze.samples():
            with self.subTest(code=code):
                row = bronze.catalogue(code)
                spec = proof.drawing(code)
                diameter = hooks.diameter(row)
                self.assertEqual(spec['size_mm'], (diameter, diameter))
                self.assertEqual((spec['plane'], spec['at'], spec['page']), ('x', 0, 0))
                self.assertIn('p.449', spec['source_html'])
                if row['type'] == 'SHFZ':
                    mid = diameter
                else:
                    mid = diameter + (float(row['outer_lower_mm']) + float(row['outer_upper_mm']))/2
                rows = proof.dimensions(code, {'bbox': [-mid/2, mid/2, -mid/2, mid/2]}, {})
                self.assertTrue(all(abs(r['ours']-r['printed']) <= r['tol'] for r in rows))
                wrong = proof.dimensions(code, {'bbox': [0, mid+1, 0, mid+1]}, {})
                self.assertTrue(all(abs(r['ours']-r['printed']) > r['tol'] for r in wrong))
                self.assertEqual(proof.independent(code, {}, {}), [])
                self.assertIn('Diagnostic', proof.notes(code, {}, {})[0])

    def test_unlisted_lengths_refused(self):
        proof = registry.find('SHBZ6-10').module('proof')
        for code in ('SHBZ6-9', 'SHBR7-10', 'SHFZ6-50'):
            with self.assertRaises(ValueError):
                proof.drawing(code)
