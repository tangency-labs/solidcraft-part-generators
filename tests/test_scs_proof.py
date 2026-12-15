"""Proof hooks remain usable without importing optional PDF packages."""
import unittest
from unittest.mock import patch

from vendors.misumi.scs.collar.src import proof
from vendors.misumi.scs.collar.src.catalog import slit_samples, slit_selection


class SlitProof(unittest.TestCase):
    def test_each_supported_size_has_its_own_scale(self):
        self.assertEqual(set(proof.DRAWINGS), set(slit_samples()))
        for code in slit_samples():
            with self.subTest(code=code):
                spec = proof.drawing(code)
                diameter = float(slit_selection(code)['D1'])
                self.assertEqual(spec['size_mm'], (diameter, diameter))
                self.assertEqual((spec['plane'], spec['at']), ('z', 0))
                self.assertEqual(spec['page'], 0)
                self.assertIn('0332.pdf', spec['url'])
                self.assertGreater(spec['stroke_pt'], 0)
        first = proof.drawing('SCS10-10')
        first['size_mm'] = (0, 0)
        self.assertEqual(proof.drawing('SCS10-10')['size_mm'], (30, 30))

    def test_envelope_detects_mismatch_and_notes_keep_gaps(self):
        code = 'SCS10-10'
        for width in (30, 31):
            rows = proof.dimensions(code, {'bbox': [-width/2, width/2, -15, 15]}, {})
            row = rows[0]
            self.assertEqual(row['ours'], width)
            self.assertEqual(abs(row['ours']-row['printed']) <= row['tol'], width == 30)
        notes = ' '.join(proof.notes(code, {}, {'pt_per_mm': 2, 'scale_x_vs_y': 1.1}))
        self.assertIn('0.14425', notes)
        self.assertIn('1.1', notes)
        self.assertIn('declared GAP', notes)
        self.assertEqual(proof.independent(code, {}, {}), [])

    def test_missing_family_has_explicit_refusal(self):
        with self.assertRaisesRegex(ValueError, 'not implemented for split-standard'):
            proof.drawing('SCSP10-10')

    def test_hooks_import_with_pdf_unavailable(self):
        import importlib
        import sys
        with patch.dict(sys.modules, {'pypdf': None, 'pypdf.generic': None,
                                      'runtime.proof.drawing': None}):
            importlib.reload(proof)
            self.assertEqual(proof.drawing('SCS10-10')['plane'], 'z')
