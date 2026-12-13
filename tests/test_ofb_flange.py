"""Independent US flange ordering boundaries and topology-specific dimensions."""
import importlib.util
from pathlib import Path
import sys
import unittest

PATH = Path(__file__).resolve().parents[1] / 'vendors/misumi/ofb/oil-free-bushing/src'
spec = importlib.util.spec_from_file_location('ofb_flange_src', PATH / '__init__.py',
                                              submodule_search_locations=[str(PATH)])
package = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = package
spec.loader.exec_module(package)
from ofb_flange_src.flange import SIZES, catalogue, samples


class FlangeOrdering(unittest.TestCase):
    def test_ordering_matrix(self):
        self.assertEqual(len(SIZES), 36)
        self.assertEqual(len(samples()), 129)
        for code in samples():
            with self.subTest(code=code):
                row = catalogue(code)
                self.assertEqual((row['source'], row['page']), ('US447', '447'))
                self.assertLess(float(row['bore_lower_mm']), float(row['bore_upper_mm']))
                self.assertLess(float(row['outer_lower_mm']), float(row['outer_upper_mm']))
                self.assertGreater(float(row['flange_t_mm']), float(row['counterbore_depth_mm']))
                self.assertGreater(float(row['counterbore_d_mm']), float(row['hole_d_mm']))

    def test_topology_and_shared_hole_sizes(self):
        round_row = catalogue('MPTZ12-30')
        square = catalogue('MPTSZ12-30')
        compact = catalogue('MPTNZ30-50')
        self.assertEqual(round_row['hole_count'], '2')
        self.assertEqual(square['hole_count'], '4')
        self.assertEqual(square['square_width_mm'], '28')
        self.assertEqual(round_row['square_width_mm'], '')
        self.assertEqual(square['flat_spacing_mm'], '')
        self.assertEqual((compact['flat_spacing_mm'], compact['compact_height_mm']), ('30', '40'))
        self.assertEqual(catalogue('MPTNZ13-35')['hole_count'], '2')
        self.assertEqual(catalogue('MPTNZ16-40')['hole_count'], '4')
        self.assertEqual(catalogue('MPTZ50-100')['outer_lower_mm'], '-0.030')

    def test_no_invented_length_increments_or_alterations(self):
        for code in ('MPTZ6-16', 'MPTZ8-15', 'MPTNZ30-30', 'MPTSZ13-40',
                     'MPTZ14-30', 'MPTZ06-15', 'MPTZ12-30-T', 'MPTP6-15'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                catalogue(code)

    def test_economy_refusal_first(self):
        with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
            catalogue('C-MUTZ12-30')


class FlangeChecks(unittest.TestCase):
    def test_every_ordering_combination_has_independent_rows(self):
        from ofb_flange_src.flange_check import DIMENSIONS, evaluate
        for code in samples():
            with self.subTest(code=code):
                spec = catalogue(code)
                rows = evaluate(code, {}, []).rows
                gaps = [r for r in rows if r[0] == 'GAP']
                self.assertEqual({r[1] for r in gaps},
                                 {label for key, label in DIMENSIONS.items() if spec[key]})
                self.assertTrue(all(r[5] == 'US447 2019 US p.447' for r in rows))
                self.assertTrue(all(r[0] is False for r in rows if r[0] != 'GAP'))

    def test_fits_use_cylinders_and_length_uses_bounds(self):
        from ofb_flange_src.flange_check import evaluate
        measurement = {'bodies': [{'closed': True, 'bbox': {
            'min': [0, -12.5, -12.5], 'max': [14.8, 12.5, 12.5]}}]}
        faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0], 'radius': r}}
                 for r in (3.008, 4.99625, 12.5)]
        self.assertFalse(any(r[0] is False for r in evaluate('MPTZ6-15', measurement, faces).rows))
        # A mounting-hole cylinder cannot substitute for a missing bore.
        faces[0]['cylinder']['origin'] = [0, 8.5, 0]
        failed = {r[1] for r in evaluate('MPTZ6-15', measurement, faces).rows if r[0] is False}
        self.assertIn('d F7 bore diameter', failed)
        self.assertIn('D h7 barrel diameter', failed)

    def test_nominal_bore_and_length_fail_printed_fits(self):
        from ofb_flange_src.flange_check import evaluate
        measurement = {'bodies': [{'closed': True, 'bbox': {
            'min': [0, -12.5, -12.5], 'max': [15, 12.5, 12.5]}}]}
        faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0], 'radius': r}}
                 for r in (3, 5, 12.5)]
        failed = {r[1] for r in evaluate('MPTZ6-15', measurement, faces).rows if r[0] is False}
        self.assertTrue({'d F7 bore diameter', 'L overall length'} <= failed)
