"""Pending SHA views select every printed ordering number independently."""
import sys
import types
import unittest
from unittest.mock import patch
from test_shf_proof import load


class CastProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        package = load().__package__
        cls.proof = __import__(package+'.cast_proof', fromlist=['cast_proof'])
        cls.holder = __import__(package+'.holder', fromlist=['holder'])

    def test_every_size_has_its_own_calibration(self):
        h, proof = self.holder, self.proof
        for family, sizes, prefix, stroke in (
                ('standard', h.CAST_STANDARD_SIZES, 'SHA', .567),
                ('wide', h.CAST_WIDE_SIZES, 'SHAN', .541)):
            self.assertEqual(set(proof.DRAWINGS[family]), set(sizes))
            for size, row in sizes.items():
                code = prefix+size
                with self.subTest(code=code):
                    spec = proof.drawing(code)
                    self.assertEqual(spec['size_mm'], (float(row['L']), float(row['H1'])))
                    self.assertEqual(spec['origin_mm'], (0, float(row['H1'])/2))
                    self.assertEqual((spec['plane'], spec['at']), ('x', 0))
                    self.assertEqual(spec['stroke_pt'], stroke)
                    self.assertEqual(spec['url'], proof.URL)
                    with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                        h.parse(code)
                    spec['clip'][0] = -1
                    self.assertGreater(proof.drawing(code)['clip'][0], 0)

    def test_alternate_height_is_an_ordering_number(self):
        self.assertEqual(self.proof.drawing('SHA1220')['size_mm'], (42, 35))
        self.assertEqual(self.proof.drawing('SHA12')['size_mm'], (42, 37.5))

    def test_conflicts_and_invalid_orders_do_not_get_proof_metadata(self):
        for code in ('SHAKD10', 'SHAT6', 'SHA999', 'SHA10-H20', 'E-SHA10'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                self.proof.drawing(code)

    def test_outline_preserves_diagnostic_scale_without_optional_pdf_library(self):
        import runtime.proof as package
        calls = []
        stub = types.ModuleType('runtime.proof.drawing')
        stub.outline = lambda *args: calls.append(args) or {'segments': []}
        with patch.object(package, 'drawing', stub, create=True), patch.dict(
                sys.modules, {'pypdf': None, 'runtime.proof.drawing': stub}):
            for code in ('SHA10', 'SHAN20'):
                spec = self.proof.drawing(code)
                self.assertEqual(self.proof.outline(code, 'local.pdf', spec), {'segments': []})
                self.assertEqual(calls[-1], ('local.pdf', 0, spec['clip'],
                    spec['stroke_pt'], spec['size_mm'], spec['origin_mm']))

    def test_notes_report_distortion_uncertainty_and_material_mass_gap(self):
        for code, mass in (('SHA10', '24'), ('SHAT10', '69'), ('SHAN20', '140')):
            text = ' '.join(self.proof.notes(code, {},
                {'scale_x_vs_y': .7572, 'stroke_mm': .378}))
            for expected in ('0.757200', '0.189000', mass+' g', 'GAP', 'Pending SHA'):
                self.assertIn(expected, text)
