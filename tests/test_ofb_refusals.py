"""Economy codes must never silently select a US standard part."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / 'vendors/misumi/ofb/oil-free-bushing/src/refusals.py'
spec = importlib.util.spec_from_file_location('ofb_refusals', PATH)
refusals = importlib.util.module_from_spec(spec)
spec.loader.exec_module(refusals)


class EconomyRefusals(unittest.TestCase):
    def test_every_supplied_code_is_refused(self):
        self.assertEqual(len(refusals.COUNTERPARTS), 29)
        for code, counterpart in refusals.COUNTERPARTS.items():
            with self.subTest(code=code):
                with self.assertRaises(ValueError) as caught:
                    refusals.refuse_economy(code)
                self.assertIn('not sold on MISUMI US (2019 US catalogue)', str(caught.exception))
                self.assertEqual('US standard code:' in str(caught.exception), bool(counterpart))
                if counterpart:
                    self.assertIn(counterpart, str(caught.exception))

    def test_normalisation_and_unknown_economy_codes(self):
        for code in (' e-shbz10-12 ', 'C-UNKNOWN1-2', 'E-UNKNOWN'):
            with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                refusals.refuse_economy(code)

    def test_exact_counterparts_only(self):
        self.assertEqual({k: v for k, v in refusals.COUNTERPARTS.items() if v},
                         {'E-SHBZ10-12': 'SHBZ10-12', 'E-SHFZ30-50': 'SHFZ30-50'})
        with self.assertRaises(ValueError) as caught:
            refusals.refuse_economy('E-SHBZ13-20')
        self.assertNotIn('US standard code:', str(caught.exception))

    def test_standard_codes_still_need_separate_validation(self):
        self.assertIsNone(refusals.refuse_economy('SHBZ10-12'))
        self.assertIsNone(refusals.refuse_economy('MPBZ10-15'))
