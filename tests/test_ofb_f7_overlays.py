"""F7 flange diagnostics cover every ordering row without certifying artwork."""
import unittest
from runtime import registry


class F7Overlays(unittest.TestCase):
    def test_every_size_and_length_routes_to_its_own_scale(self):
        proof = registry.find('MPTSZ6-15').module('proof')
        module = registry.find('MPTSZ6-15').module('f7_flange_proof')
        self.assertEqual(len(module.ROWS), 24)
        for (kind, size), row in module.ROWS.items():
            for length in row['lengths_mm'].split('|'):
                code = kind + size + '-' + length
                with self.subTest(code=code):
                    spec = proof.drawing(code)
                    width = float(row['outer_mm'])+6 if kind == 'MPTNZ' else float(row['flange_d_mm'])
                    height = float(row['flange_d_mm'])
                    self.assertEqual(spec['size_mm'], (width, height))
                    self.assertEqual((spec['plane'], spec['at']), ('x', 0))
                    self.assertEqual(spec['clip'], module.CLIPS[kind+('2' if int(size) <= 13 else '4')])
                    dims = proof.dimensions(code, {'bbox': [0, width, 0, height]}, {})
                    self.assertTrue(all(r['printed'] == r['ours'] for r in dims))
                    wrong = proof.dimensions(code, {'bbox': [0, width+1, 0, height+1]}, {})
                    self.assertTrue(all(abs(r['printed']-r['ours']) > r['tol'] for r in wrong))
                    self.assertEqual(proof.independent(code, {}, {}), [])
                    self.assertIn('x/y scale ratio: 1.250000', ' '.join(proof.notes(code, {}, {'scale_x_vs_y': 1.25})))
