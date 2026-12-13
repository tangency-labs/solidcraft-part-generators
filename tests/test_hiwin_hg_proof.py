"""Diagnostic proof routing and independent mass declarations, without PDF imports."""
import importlib
import unittest

proof = importlib.import_module('vendors.hiwin.hg.guideway.src.proof')
parse = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue').parse


class HGProofTests(unittest.TestCase):
    def test_hgw_front_face_per_size(self):
        for size in proof.BLOCK_DRAWINGS:
            code = 'HGW'+size+'CA'
            with self.subTest(code=code):
                p = parse(code)
                d = proof.drawing(code)
                self.assertAlmostEqual(d['at'], -p.block['L1']/2)
                self.assertEqual(d['page'], 42)
                self.assertEqual(d['size_mm'], (p.block['W'], p.block['H']-p.block['H1']))
        self.assertEqual(proof.drawing('HGW20CA2R1000')['at'], 0)

    def test_mass_rows_follow_component_kind(self):
        for code, labels in [('HGR20R1000', ['Rail mass kg/m']),
                             ('HGW20CA', ['Block mass kg']),
                             ('HGW20CA2R1000', ['Block mass kg', 'Rail mass kg/m'])]:
            with self.subTest(code=code):
                rows = proof.independent(code, {}, None)
                self.assertEqual([r['item'] for r in rows], labels)
                for row in rows:
                    self.assertIsNone(row['ours'])
                    self.assertGreater(row['published'], 0)
                    self.assertTrue(row['gap'])
                    self.assertIn('S7', row['how'])

    def test_block_dimensions_use_block_envelope(self):
        rows = proof.dimensions('HGW20CA', {'bbox': [-31.5, 31.5, 4.6, 30]}, {})
        self.assertEqual([r['item'] for r in rows], ['W', 'H-H1'])
        for r in rows:
            self.assertAlmostEqual(r['ours'], r['printed'])
