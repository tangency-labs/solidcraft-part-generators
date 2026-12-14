"""Pending cast checks expose missing evidence and detect changed dimensions."""
import unittest
from test_shf_proof import load


class CastCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        proof = load()
        cls.holder = __import__(proof.__package__ + '.holder', fromlist=['holder'])
        cls.check = __import__(proof.__package__ + '.cast_check', fromlist=['cast_check'])

    def orders(self):
        h = self.holder
        for typ, material in h.CAST_TYPES.items():
            sizes = h.CAST_WIDE_SIZES if material['family'] == 'wide' else h.CAST_STANDARD_SIZES
            for size in sizes:
                code = typ + size
                try:
                    h.cast_order(code)
                except ValueError:
                    continue
                yield code

    def test_absent_geometry_is_gap_for_every_size_and_material(self):
        for code in self.orders():
            with self.subTest(code=code):
                rows = self.check.evaluate(code).rows
                self.assertTrue(rows)
                self.assertEqual({r[0] for r in rows}, {'GAP'})
                self.assertTrue(all('S303' in r[5] for r in rows))

    def test_every_printed_dimension_detects_changed_measurement(self):
        for code in self.orders():
            typ, spec = self.holder.cast_order(code)
            family = self.holder.CAST_TYPES[typ]['family']
            keys = self.check.WIDE_DIMENSIONS if family == 'wide' else self.check.STANDARD_DIMENSIONS
            measured = {key: float(spec[key]) for key in keys if spec[key] != 'NONE'}
            good = self.check.evaluate(code, measured).rows
            self.assertEqual({r[1] for r in good if r[0] is True}, set(measured))
            for key in measured:
                with self.subTest(code=code, dimension=key):
                    changed = dict(measured, **{key: measured[key] + 1})
                    bad = self.check.evaluate(code, changed).rows
                    self.assertEqual([r[1] for r in bad if r[0] is False], [key])

    def test_mass_is_material_specific_gap_even_with_supplied_measurement(self):
        for code, expected in [('SHA10', '24'), ('SHAT10', '69')]:
            row = next(r for r in self.check.evaluate(code, {'mass': 24}).rows
                       if r[1] == 'mass (g)')
            self.assertEqual((row[0], row[2]), ('GAP', expected))
            self.assertIn('density', row[6])

    def test_dash_is_not_a_zero_dimension(self):
        self.assertNotIn('T1', [r[1] for r in self.check.evaluate('SHAN10').rows])
        self.assertIn('T1', [r[1] for r in self.check.evaluate('SHAN20').rows])

    def test_conflicting_orders_stay_refused(self):
        for code in ('SHAT6', 'SHAKD10', 'SHAD10', 'SHA999'):
            with self.assertRaises(ValueError):
                self.check.evaluate(code)
