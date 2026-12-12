"""US stock boundaries and Economy refusals, independent of SolidCraft."""
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'vendors/misumi/sfj/shaft/src'
spec = importlib.util.spec_from_file_location('sfj_test', SRC / '__init__.py', submodule_search_locations=[str(SRC)])
package = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = package
spec.loader.exec_module(package)
from sfj_test.shaft import parse, SIZES, TYPES, REFUSALS
from sfj_test.check import evaluate


class ShaftTests(unittest.TestCase):
    def test_every_size_and_finish_boundaries(self):
        for typ in TYPES:
            for size, row in SIZES.items():
                for length in (row['l_min'], row['l_max']):
                    with self.subTest(typ=typ, size=size, length=length):
                        self.assertEqual(parse(f'{typ}{size}-{length}').size, size)
                for length in (float(row['l_min'])-1, float(row['l_max'])+1):
                    with self.assertRaisesRegex(ValueError, 'range'):
                        parse(f'{typ}{size}-{length}')

    def test_economy_refusal_and_suggestions(self):
        for code, row in REFUSALS.items():
            with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US') as got:
                parse(code)
            if row['standard'] != 'NONE':
                self.assertIn(row['standard'], str(got.exception))
        with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
            parse('C-PSFJ6-20')

    def test_options_and_increments(self):
        self.assertEqual(parse('SSFJ10-123.4-LKC').length, 123.4)
        for code in ('SFJ6-20.1', 'SFJ6-20.01-LKC', 'SFJ6-20-SC0', 'SFJ6-20-LKC-LKC'):
            with self.assertRaises(ValueError):
                parse(code)
        with self.assertRaisesRegex(ValueError, 'valid type, not modelled'):
            parse('PSFJT12-60-M6')

    def test_checker_detects_wrong_envelope(self):
        part = parse('SFJ6-20-LKC')
        good = {'bodies': [{'closed': True, 'bbox': {'min': [0,-3,-3], 'max': [20,3,3]}}]}
        self.assertTrue(all(r[0] for r in evaluate(part, good).rows))
        good['bodies'][0]['bbox']['max'][1] = 4
        self.assertTrue(any(r[0] is False for r in evaluate(part, good).rows))
        self.assertTrue(any(r[0] is False for r in evaluate(part, {}).rows))

    def test_proof_import_without_pypdf(self):
        # Whole import is under the stub: no hidden dependency on proof packages.
        from unittest.mock import patch
        with patch.dict(sys.modules, {'pypdf': None}):
            from sfj_test import proof
            self.assertEqual(proof.DRAWINGS, {})
