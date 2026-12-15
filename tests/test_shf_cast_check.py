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

    def test_each_printed_round_and_chamfer_needs_independent_evidence(self):
        for code in self.orders():
            typ, spec = self.holder.cast_order(code)
            family = self.holder.CAST_TYPES[typ]['family']
            callouts = [r for r in self.holder.read('cast_callouts')
                        if r['family'] == family and r['size'] == spec['key']
                        and 'tolerance' not in r['feature']]
            for callout in callouts:
                feature = callout['feature']
                count = int(callout['count'])
                expected = float(callout['value'])
                with self.subTest(code=code, feature=feature):
                    probes = [expected] * count
                    good = self.check.evaluate(code, {feature: probes}).rows
                    names = {feature + ' ' + str(i+1) for i in range(count)}
                    self.assertEqual({r[1] for r in good if r[0] is True}, names)
                    for i in range(count):
                        changed = probes.copy()
                        changed[i] += 1
                        bad = self.check.evaluate(code, {feature: changed}).rows
                        self.assertEqual([r[1] for r in bad if r[0] is False],
                                         [feature + ' ' + str(i+1)])

    def test_round_probes_cannot_hide_missing_occurrences(self):
        for invalid in (1, [1], [1, 1, 1], [1, None], [1, float('nan')],
                        [1, float('inf')]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.check.evaluate('SHA10', {'front top radius': invalid})

    def test_tolerance_is_gap_even_if_nominal_measurement_is_supplied(self):
        rows = self.check.evaluate('SHA10', {
            'shaft center height tolerance': [0.02], 'A tolerance': [0.05]}).rows
        for feature in ('shaft center height tolerance', 'A tolerance'):
            self.assertEqual(next(r[0] for r in rows if r[1] == feature), 'GAP')

    def test_missing_callouts_have_one_gap_per_printed_occurrence(self):
        for code in self.orders():
            typ, spec = self.holder.cast_order(code)
            family = self.holder.CAST_TYPES[typ]['family']
            rows = self.check.evaluate(code).rows
            for callout in self.holder.read('cast_callouts'):
                if (callout['family'], callout['size']) != (family, spec['key']):
                    continue
                if 'tolerance' in callout['feature']:
                    continue
                for index in range(1, int(callout['count']) + 1):
                    name = callout['feature'] + ' ' + str(index)
                    matches = [row for row in rows if row[1] == name]
                    self.assertEqual(len(matches), 1, (code, name))
                    self.assertEqual(matches[0][0], 'GAP')

    def test_invalid_evidence_is_rejected_for_every_scalar_dimension(self):
        for code in self.orders():
            typ, spec = self.holder.cast_order(code)
            keys = (self.check.WIDE_DIMENSIONS if self.holder.CAST_TYPES[typ]['family']
                    == 'wide' else self.check.STANDARD_DIMENSIONS)
            for key in keys:
                if spec[key] == 'NONE':
                    continue
                for value in (True, False, '1', [], float('nan'),
                              float('inf'), -float('inf')):
                    with self.subTest(code=code, dimension=key, value=value):
                        with self.assertRaisesRegex(ValueError, 'finite numbers'):
                            self.check.evaluate(code, {key: value})

    def test_boolean_callout_is_not_measurement_evidence(self):
        with self.assertRaisesRegex(ValueError, 'finite numbers'):
            self.check.evaluate('SHA10', {'front top radius': [True, 1]})

    def test_material_and_finish_remain_gaps_for_every_catalog_order(self):
        for code in self.orders():
            typ, _ = self.holder.cast_order(code)
            for supplied in (None, {'material': 1, 'finish': 1}):
                rows = self.check.evaluate(code, supplied).rows
                for key in ('material', 'finish'):
                    with self.subTest(code=code, feature=key, supplied=supplied):
                        matches = [row for row in rows if row[1] == key]
                        self.assertEqual(len(matches), 1)
                        self.assertEqual(matches[0][0], 'GAP')
                        self.assertEqual(matches[0][2], self.holder.CAST_TYPES[typ][key])
                        self.assertIn('S303', matches[0][5])
                        self.assertIn('not verified', matches[0][6])

    def test_no_finish_dash_is_preserved_as_catalog_selection(self):
        rows = self.check.evaluate('SHASS10').rows
        finish = next(row for row in rows if row[1] == 'finish')
        self.assertEqual((finish[0], finish[2]), ('GAP', 'NONE'))
