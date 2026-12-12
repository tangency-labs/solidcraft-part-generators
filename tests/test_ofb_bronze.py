"""US bronze ordering boundaries and independently printed fit bands."""
import importlib.util
from pathlib import Path
import sys
import unittest

PATH = Path(__file__).resolve().parents[1] / 'vendors/misumi/ofb/oil-free-bushing/src'
spec = importlib.util.spec_from_file_location('ofb_bronze_src', PATH / '__init__.py',
                                              submodule_search_locations=[str(PATH)])
package = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = package
spec.loader.exec_module(package)
from ofb_bronze_src.bronze import SIZES, catalogue, samples


class BronzeOrdering(unittest.TestCase):
    def test_complete_size_and_length_matrix(self):
        self.assertEqual(len(SIZES), 33)
        codes = samples()
        self.assertEqual(len(codes), len(set(codes)))
        for code in codes:
            with self.subTest(code=code):
                row = catalogue(code)
                self.assertEqual(row['source'], 'US449')
                self.assertEqual(row['page'], '449')
                self.assertEqual(float(row['outer_mm']) - float(row['bore_mm']),
                                 2 * float(row['wall_mm']))
                self.assertLess(float(row['bore_lower_mm']), float(row['bore_upper_mm']))
                self.assertLess(float(row['outer_lower_mm']), float(row['outer_upper_mm']))

    def test_first_samples_and_fit_difference(self):
        self.assertEqual(catalogue('SHBZ10-12')['outer_mm'], '14')
        self.assertEqual(catalogue('SHBZ10-12')['bore_lower_mm'], '0.013')
        self.assertEqual(catalogue('SHBR10-12')['bore_lower_mm'], '0.025')
        flange = catalogue('SHFZ30-50')
        self.assertEqual([flange[k] for k in ('outer_mm', 'flange_d_mm', 'flange_t_mm')],
                         ['40', '50', '5'])
        self.assertEqual(catalogue('SHBZ30-50')['outer_mm'], '38')

    def test_discrete_lengths_and_no_alterations(self):
        for code in ('SHFZ5-8', 'SHFZ25-25', 'SHBZ13-12', 'SHBR20-60',
                     'SHBZ10-13', 'SHBZ010-12', 'SHFZ30-50-T', 'SHBZ32-30'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                catalogue(code)

    def test_economy_refusal_priority(self):
        for code in ('E-SHBZ10-12', 'E-SHFZ30-50'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'US standard code:'):
                catalogue(code)
