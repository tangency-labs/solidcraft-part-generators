"""Independent printed limits must detect missing and incorrect observations."""
import unittest

from runtime.check import GAP
from vendors.misumi.scs.collar.src.catalog import slit_samples, slit_selection
from vendors.misumi.scs.collar.src.check import evaluate, requirements


class SlitRequirements(unittest.TestCase):
    def test_every_size_and_every_measured_label_detects_errors(self):
        seen = set()
        for code in slit_samples():
            spec = slit_selection(code)
            key = (spec['D'], spec['B'])
            if key in seen:
                continue
            seen.add(key)
            _, bounds, _ = requirements(code)
            good = {label: (low + high) / 2 for label, (low, high) in bounds.items()}
            for label, (low, high) in bounds.items():
                for actual in (low, high):
                    result = evaluate(code, dict(good, **{label: actual}))
                    self.assertTrue(all(row[0] for row in result.rows), (code, label))
                for actual in (None, low - .001, high + .001):
                    result = evaluate(code, dict(good, **{label: actual}))
                    failures = [row[1] for row in result.rows if row[0] is False]
                    self.assertEqual(failures, [label], (code, actual))
        self.assertEqual(len(seen), 39)

    def test_nominal_bore_does_not_satisfy_positive_deviations(self):
        _, bounds, _ = requirements('SCS3-8')
        self.assertEqual(bounds['D'], (3.01, 3.05))
        rows = evaluate('SCS3-8', {'D': 3}).rows
        self.assertIs(next(r[0] for r in rows if r[1] == 'D'), False)

    def test_absent_features_are_gaps_and_missing_measurements_fail(self):
        rows = evaluate('SCS3-8', {}).rows
        gaps = [r for r in rows if r[0] == GAP]
        self.assertEqual({r[1] for r in gaps},
                         {'M clamp thread', 'edge chamfer', 'perpendicularity'})
        self.assertTrue(all(r[3] == '-' and r[6].startswith('DECLARED GAP:') for r in gaps))
        self.assertEqual(sum(r[0] is False for r in rows), 11)

    def test_source_and_interval_are_retained(self):
        _, bounds, _ = requirements('SCS4-8')
        self.assertEqual(bounds['Z'], (3.5, 6))
        for row in evaluate('SCS4-8', {}).rows:
            self.assertEqual(row[5], 'US332 2019 US p.332')

    def test_ambiguous_source_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'CONFLICT'):
            requirements('SCS8-10')
