"""Proof calibration stays independent of the optional PDF dependency."""
import importlib
import sys
import unittest
from unittest.mock import patch

BASE = 'vendors.misumi.sth.flanged-shaft-support.src.'


class FrontCalibration(unittest.TestCase):
    def test_every_size_uses_two_different_printed_references(self):
        with patch.dict(sys.modules, {'pypdf': None}):
            proof = importlib.import_module(BASE+'proof')
            support = importlib.import_module(BASE+'support')
            families = (('round', support.AVAILABILITY),
                        ('thick_round', support.THICK_AVAILABILITY),
                        ('square', support.SQUARE_AVAILABILITY),
                        ('thick_square', support.THICK_SQUARE_AVAILABILITY))
            for family, types in families:
                row = proof.CALIBRATION[family]
                for typ, sizes in types.items():
                    for size in sizes:
                        if typ in (support.THICK_TYPES | support.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                            continue
                        part = support.parse(typ+size)
                        spec = proof.drawing(part.code)
                        cal = spec['calibration']
                        self.assertAlmostEqual(cal['scale_x']*float(part.spec['flange_d']),
                                               float(row['width_pt']))
                        self.assertAlmostEqual(cal['scale_y']*float(part.spec['pitch']),
                                               float(row['pitch_y_pt']))
                        self.assertAlmostEqual(cal['height_mm']*cal['scale_y'],
                                               float(row['height_pt']))
                        self.assertIn(f"{cal['ratio']:.6f}", ' '.join(proof.notes(part.code, {}, {})))

    def test_outline_preserves_mean_scale_and_does_not_force_height_to_h(self):
        with patch.dict(sys.modules, {'pypdf': None}):
            proof = importlib.import_module(BASE+'proof')
            from types import SimpleNamespace
            fake = SimpleNamespace(outline=lambda *args: args)
            with patch.dict(sys.modules, {'runtime.proof.drawing': fake}):
                # Import resolution may use an already cached package attribute.
                import runtime.proof
                with patch.object(runtime.proof, 'drawing', fake, create=True):
                    spec = proof.drawing('STHRB12')
                    args = proof.outline('STHRB12', 'local.pdf', spec)
            self.assertEqual(args[-1][0], 36)
            self.assertNotAlmostEqual(args[-1][1], 36, places=2)
            self.assertAlmostEqual(args[-1][1], spec['calibration']['height_mm'])

    def test_vector_measurement_rejects_incomplete_artwork(self):
        # Optional dependency stays stubbed for the entire import and use.
        from types import SimpleNamespace
        fake = SimpleNamespace(in_clip=lambda path, clip: True)
        with patch.dict(sys.modules, {'pypdf': None, 'runtime.proof.pdfvec': fake}):
            measurement = importlib.import_module(BASE+'measure_front')
            with self.assertRaisesRegex(ValueError, 'seven|flange'):
                measurement.spans([], [0, 0, 1, 1], .57)
