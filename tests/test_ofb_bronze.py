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
                self.assertEqual(row['source'], 'S449')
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


class BronzeChecks(unittest.TestCase):
    @staticmethod
    def geometry(code):
        row = catalogue(code)
        def midpoint(field, prefix):
            return float(row[field]) + (float(row[prefix + '_lower_mm'])
                                       + float(row[prefix + '_upper_mm']))/2
        length = midpoint('length_mm', 'length')
        radii = [midpoint('bore_mm', 'bore')/2, midpoint('outer_mm', 'outer')/2]
        if row['flange_d_mm']:
            radii.append(float(row['flange_d_mm'])/2)
        measurement = {'bodies': [{'closed': True, 'bbox': {
            'min': [0, -max(radii), -max(radii)],
            'max': [length, max(radii), max(radii)]}}]}
        faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0], 'radius': r}}
                 for r in radii]
        return measurement, faces

    def test_every_size_and_length_against_printed_fit_intervals(self):
        from ofb_bronze_src.bronze_check import evaluate
        for code in samples():
            with self.subTest(code=code):
                measurement, faces = self.geometry(code)
                from test_ofb_end_measure import edges_for
                rows = evaluate(code, measurement, faces,
                                float(catalogue(code)['flange_t_mm']) - .05
                                if code.startswith('SHFZ') else None,
                                edges=edges_for(measurement, faces) if not code.startswith('SHFZ') else __import__('test_ofb_end_straight').edge_fixture(code)).rows
                self.assertFalse(any(r[0] is False for r in rows))
                gaps = {r[1] for r in rows if r[0] == 'GAP'}
                expected = {'bore end rounds (2)', 'inlet guide angle', 'inlet guide axial length'}
                expected |= ({'flange outer chamfers (2)', 'shoulder root round'}
                             if code.startswith('SHFZ') else {'outside end chamfer'})
                self.assertEqual(gaps, set())
                self.assertTrue(all(r[5] == 'S449 2019 US p.449' for r in rows))

    def test_missing_geometry_fails_real_checks(self):
        from ofb_bronze_src.bronze_check import evaluate
        rows = evaluate('SHFZ10-12', {}, []).rows
        self.assertTrue(all(r[0] is False for r in rows if r[0] != 'GAP'))
        measurement, faces = self.geometry('SHFZ10-12')
        faces[0]['cylinder']['origin'] = [0, 3, 0]
        failed = {r[1] for r in evaluate('SHFZ10-12', measurement, faces).rows if r[0] is False}
        self.assertTrue({'d bore diameter', 'D barrel diameter'} <= failed)

    def test_nominal_dimensions_fail_positive_fit_and_negative_length_limits(self):
        from ofb_bronze_src.bronze_check import evaluate
        for code in ('SHBZ10-12', 'SHBR10-12', 'SHFZ10-12'):
            with self.subTest(code=code):
                measurement, faces = self.geometry(code)
                row = catalogue(code)
                measurement['bodies'][0]['bbox']['max'][0] = float(row['length_mm'])
                faces[0]['cylinder']['radius'] = float(row['bore_mm'])/2
                faces[1]['cylinder']['radius'] = float(row['outer_mm'])/2
                failed = {r[1] for r in evaluate(code, measurement, faces).rows if r[0] is False}
                self.assertTrue({'L overall length', 'd bore diameter', 'D barrel diameter'} <= failed)

    def test_economy_refusal_priority(self):
        for code in ('E-SHBZ10-12', 'E-SHFZ30-50'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'US standard code:'):
                catalogue(code)

    def test_flange_diameter_is_measured_and_missing_surface_fails(self):
        from ofb_bronze_src.bronze_check import evaluate
        for code in samples():
            if not code.startswith('SHFZ'):
                continue
            with self.subTest(code=code):
                measurement, faces = self.geometry(code)
                for delta in (None, 0.1, -0.1):
                    changed = faces[:-1] if delta is None else faces[:-1] + [
                        {'cylinder': dict(faces[-1]['cylinder'],
                                          radius=faces[-1]['cylinder']['radius'] + delta)}]
                    row = next(r for r in evaluate(code, measurement, changed).rows
                               if r[1] == 'H flange diameter')
                    self.assertIs(row[0], False)

    def test_end_detail_ranges_are_individual_declared_gaps(self):
        from ofb_bronze_src.bronze_check import evaluate
        for code in ('SHBZ10-12', 'SHBR10-12', 'SHFZ10-12'):
            rows = {r[1].split(' left')[0].split(' right')[0].rstrip('01'): r for r in evaluate(code, {}, []).rows}
            expected = {'bore end rounds (2)': 'R0.5 to R2 mm',
                        'inlet guide angle': '15 deg',
                        'inlet guide axial length': '1 to 2.5 mm'}
            if code.startswith('SHFZ'):
                expected.update({'flange outer chamfers (2)': 'C0.3 to C0.5 mm',
                                 'shoulder root round': 'R0.3 to R0.5 mm'})
            else:
                expected['outside end chamfer'] = 'C0.3 to C0.5 mm'
            for label, printed in expected.items():
                if not code.startswith('SHFZ'):
                    continue
                self.assertIs(rows[label][0], False)
                self.assertEqual(rows[label][5], 'S449 2019 US p.449')

    def test_shoulder_thickness_requires_independent_measurement(self):
        from ofb_bronze_src.bronze_check import evaluate
        for code in samples():
            if not code.startswith('SHFZ'):
                continue
            measurement, faces = self.geometry(code)
            nominal = float(catalogue(code)['flange_t_mm'])
            for actual, expected in [(None, False), (nominal-.05, True),
                                     (nominal+.1, False), (nominal-.2, False)]:
                row = next(r for r in evaluate(code, measurement, faces, actual).rows
                           if r[1] == 't flange thickness')
                self.assertIs(row[0], expected)
