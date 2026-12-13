"""Independent US ordering validation, without SolidCraft or PDF dependencies."""
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / 'vendors/misumi/ofb/oil-free-bushing/src'
spec = importlib.util.spec_from_file_location('ofb_straight_src', PATH / '__init__.py',
                                              submodule_search_locations=[str(PATH)])
package = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = package
spec.loader.exec_module(package)
from ofb_straight_src.straight import SIZES, catalogue, samples


class StraightOrdering(unittest.TestCase):
    def test_all_rows_and_lengths(self):
        self.assertEqual(len(SIZES), 42)
        codes = samples()
        self.assertEqual(len(codes), len(set(codes)))
        for code in codes:
            with self.subTest(code=code):
                row = catalogue(code)
                self.assertEqual(float(row['outer_mm']) - float(row['bore_mm']),
                                 2 * float(row['wall_mm']))
                self.assertEqual(row['source'], 'US' + row['page'])

    def test_thick_wall_variants_are_distinct(self):
        self.assertEqual(catalogue('MPBZ20A-50')['outer_mm'], '30')
        self.assertEqual(catalogue('MPBZ20-60')['outer_mm'], '28')
        self.assertEqual(catalogue('MPBZ25A-60')['outer_mm'], '35')

    def test_nonexistent_lengths_and_options(self):
        for code in ('MPBZ20A-60', 'MPBZU20-50', 'MPBZ38-30', 'MPBZ32-25',
                     'MPBZU20A-20', 'MPBZ10-15.5', 'MPBZ10-15-T', 'MPBZ010-15'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                catalogue(code)

    def test_economy_refusal_has_priority(self):
        with self.assertRaisesRegex(ValueError, 'US standard code: SHBZ10-12'):
            catalogue('E-SHBZ10-12')


class OrderingRouting(unittest.TestCase):
    def test_every_transcribed_combination_has_exactly_one_owner(self):
        from ofb_straight_src.ordering import READERS, catalogue, samples
        self.assertEqual(len(samples()), len(set(samples())))
        for code in samples():
            accepted = []
            for reader in set(READERS.values()):
                try:
                    accepted.append(reader(code))
                except ValueError:
                    pass
            self.assertEqual(len(accepted), 1, code)
            self.assertEqual(catalogue(code), accepted[0])

    def test_out_of_scope_types_have_explicit_refusals(self):
        from ofb_straight_src.ordering import NOT_MODELLED, catalogue
        for kind, page in NOT_MODELLED.items():
            with self.subTest(kind=kind), self.assertRaisesRegex(
                    ValueError, 'valid type, not modelled.*p.' + page):
                catalogue(kind + '10-20')
        for code in ('E-SHBZ10-12', 'C-MPTZ12-30'):
            with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                catalogue(code)

    def test_family_rules_and_unknown_types_remain_refusals(self):
        from ofb_straight_src.ordering import catalogue
        for code in ('MPBZ10-15-T', 'MPBZ010-15', 'SHBZ10-13',
                     'MPTZ12-31', 'UNKNOWN10-20', '10-20'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                catalogue(code)
