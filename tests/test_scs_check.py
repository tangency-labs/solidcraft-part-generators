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
                missing = evaluate(code, dict(good, **{label: None})).rows
                self.assertEqual(next(r[0] for r in missing if r[1] == label), GAP)
                self.assertFalse(any(r[0] is False for r in missing))
                for actual in (low - .001, high + .001):
                    result = evaluate(code, dict(good, **{label: actual}))
                    failures = [row[1] for row in result.rows if row[0] is False]
                    self.assertEqual(failures, [label], (code, actual))
        self.assertEqual(len(seen), 38)

    def test_nominal_bore_does_not_satisfy_positive_deviations(self):
        _, bounds, _ = requirements('SCS3-8')
        self.assertEqual(bounds['D'], (3.01, 3.05))
        rows = evaluate('SCS3-8', {'D': 3}).rows
        self.assertIs(next(r[0] for r in rows if r[1] == 'D'), False)

    def test_absent_features_and_measurements_are_declared_gaps(self):
        rows = evaluate('SCS3-8', {}).rows
        gaps = [r for r in rows if r[0] == GAP]
        self.assertEqual({r[1] for r in gaps},
                         {'M clamp thread', 'edge chamfer', 'perpendicularity',
                      'included clamp screw count', 'surface roughness, marked faces',
                      'surface roughness, unmarked faces'}
                         | set(requirements('SCS3-8')[1]))
        self.assertTrue(all(r[3] == '-' and r[6].startswith('DECLARED GAP:') for r in gaps))
        self.assertEqual(sum(r[0] is False for r in rows), 0)

    def test_source_and_interval_are_retained(self):
        _, bounds, _ = requirements('SCS4-8')
        self.assertEqual(bounds['Z'], (3.5, 6))
        for row in evaluate('SCS4-8', {}).rows:
            self.assertEqual(row[5], 'US332 2019 US p.332')

    def test_ambiguous_source_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'CONFLICT'):
            requirements('SCS8-10')


class MountingRequirements(unittest.TestCase):
    def test_all_sizes_detect_each_missing_and_out_of_band_measurement(self):
        from vendors.misumi.scs.collar.src.catalog import split_samples, counterbored_samples
        from vendors.misumi.scs.collar.src.check import mounting_requirements, evaluate_mounting
        for family, samples in [('split-standard', split_samples()),
                                ('counterbored', counterbored_samples())]:
            seen = set()
            for code in samples:
                spec, bounds, _ = mounting_requirements(code, family)
                key = (spec['D'], spec['B'], spec.get('holes'))
                if key in seen:
                    continue
                seen.add(key)
                good = {label: (lo + hi) / 2 for label, (lo, hi) in bounds.items()}
                for label, (lo, hi) in bounds.items():
                    for actual in (lo, hi, None, lo - .001, hi + .001):
                        rows = evaluate_mounting(code, family, dict(good, **{label: actual})).rows
                        if actual is None:
                            self.assertEqual(next(r[0] for r in rows if r[1] == label), GAP)
                        failures = [r[1] for r in rows if r[0] is False]
                        self.assertEqual(failures, [] if actual is None or actual in (lo, hi) else [label],
                                         (code, label, actual))
                        self.assertTrue(all(r[5] == spec['source'] + ' ' + spec['page'] for r in rows))
                        self.assertEqual({r[1] for r in rows if r[0] == GAP},
                                         ({'M clamp thread negative', 'M clamp thread positive',
                                           'edge chamfer', 'included clamp screw count'}
                                          if family == 'split-standard' else
                                          {'M clamp thread', 'edge chamfer', 'included clamp screw count'})
                                         | {'surface roughness, marked faces', 'surface roughness, unmarked faces'}
                                         | ({label} if actual is None else set()))
            self.assertGreater(len(seen), 20)

    def test_accessory_counts_and_each_split_thread_remain_cited_gaps(self):
        from vendors.misumi.scs.collar.src.catalog import split_samples, counterbored_samples
        from vendors.misumi.scs.collar.src.check import evaluate_mounting
        for family, codes, count, page in (
            ('split-standard', split_samples(), '2 count', 'US334 2019 US p.334'),
            ('counterbored', counterbored_samples(), '1 count', 'US337 2019 US p.337'),
        ):
            for code in codes:
                with self.subTest(code=code):
                    rows = {r[1]: r for r in evaluate_mounting(code, family, {}).rows}
                    row = rows['included clamp screw count']
                    self.assertEqual((row[0], row[2], row[3], row[5]), (GAP, count, '-', page))
                    labels = (['M clamp thread negative', 'M clamp thread positive']
                              if family == 'split-standard' else ['M clamp thread'])
                    for label in labels:
                        self.assertEqual(rows[label][0], GAP)
                        self.assertEqual(rows[label][5], page)
                    if family == 'split-standard':
                        self.assertNotIn('M clamp thread', rows)

    def test_printed_limits_and_third_hole_are_explicit(self):
        from vendors.misumi.scs.collar.src.check import mounting_requirements
        _, bounds, _ = mounting_requirements('SCSG6-8', 'counterbored')
        self.assertEqual(bounds['D'], (6.01, 6.05))
        self.assertEqual(bounds['Z'], (6, 8))
        self.assertEqual(bounds['d2 left'], (6.5, 6.5))
        self.assertEqual(bounds['d2 right'], (6.5, 6.5))
        self.assertNotIn('third hole offset', bounds)
        from vendors.misumi.scs.collar.src.catalog import counterbored_samples
        code = next(c for c in counterbored_samples() if c.startswith('SCSGT'))
        spec, bounds, _ = mounting_requirements(code, 'counterbored')
        self.assertEqual(bounds['third hole offset'], (float(spec['P']) / 2,) * 2)

    def test_conflicts_and_wrong_family_never_fall_back(self):
        from vendors.misumi.scs.collar.src.check import mounting_requirements
        with self.assertRaisesRegex(ValueError, 'CONFLICT'):
            mounting_requirements('SSCSG12-15', 'counterbored')
        with self.assertRaisesRegex(ValueError, 'family'):
            mounting_requirements('SCSP3-8', 'unknown')
        with self.assertRaisesRegex(ValueError, 'split standard rule'):
            mounting_requirements('SCSG6-8', 'split-standard')


class RemainingRequirements(unittest.TestCase):
    def test_every_size_rejects_missing_and_incorrect_observations(self):
        from vendors.misumi.scs.collar.src.catalog import through_samples, urethane_samples, shoulder_samples
        from vendors.misumi.scs.collar.src.check import remaining_requirements, evaluate_remaining
        for family, samples in [('through-holes', through_samples()),
                                ('urethane', urethane_samples()),
                                ('shoulder', shoulder_samples())]:
            seen = set()
            for code in samples:
                spec, bounds = remaining_requirements(code, family)
                key = tuple(sorted(bounds.items())) + (spec.get('mounting', ''),)
                if key in seen:
                    continue
                seen.add(key)
                good = {label: (lo + hi) / 2 for label, (lo, hi) in bounds.items()}
                for label, (lo, hi) in bounds.items():
                    for actual in (lo, hi, None, lo - .001, hi + .001):
                        rows = evaluate_remaining(code, family, dict(good, **{label: actual})).rows
                        if actual is None:
                            self.assertEqual(next(r[0] for r in rows if r[1] == label), GAP)
                        self.assertEqual([r[1] for r in rows if r[0] is False],
                                         [] if actual is None or actual in (lo, hi) else [label], (code, label, actual))
                        self.assertTrue(all(r[5] == spec['source'] + ' ' + spec['page'] for r in rows))
                        gaps = [r for r in rows if r[0] == GAP]
                        self.assertTrue(gaps)
                        self.assertTrue(all(r[3] == '-' and r[6].startswith('DECLARED GAP:') for r in gaps))
            self.assertGreater(len(seen), 20)

    def test_type_specific_deviations_and_selected_shoulder_width(self):
        from vendors.misumi.scs.collar.src.check import remaining_requirements
        _, scd = remaining_requirements('SCD3', 'urethane')
        _, pscd = remaining_requirements('PSCD3', 'urethane')
        self.assertEqual(scd['D'], (3.01, 3.08))
        self.assertEqual(pscd['D'], (3.01, 3.05))
        _, short = remaining_requirements('SCSBN3-5', 'shoulder')
        _, long = remaining_requirements('SCSLS3-5', 'shoulder')
        self.assertEqual(short['B'], (8.9, 9.1))
        self.assertEqual(long['B'], (11.9, 12.1))
        self.assertEqual(short['Ds'], (4.8, 5))
        self.assertEqual(short['screw axial position'], (4, 4))

    def test_conflicts_propagate_without_fallback(self):
        from vendors.misumi.scs.collar.src.check import remaining_requirements
        for code, family in [('SCSM18-12', 'through-holes'), ('SCD12', 'urethane'),
                             ('SCSNAW3-5', 'shoulder')]:
            with self.assertRaisesRegex(ValueError, 'CONFLICT'):
                remaining_requirements(code, family)
