"""Printed p.332 accessory and finish requirements must survive length checks."""
import unittest

from runtime.check import GAP
from vendors.misumi.scs.collar.src.catalog import slit_samples
from vendors.misumi.scs.collar.src.check import evaluate, requirements


class SlitCommonRequirements(unittest.TestCase):
    def test_every_supported_size_retains_unmeasurable_requirements(self):
        for code in slit_samples():
            with self.subTest(code=code):
                _, bounds, _ = requirements(code)
                observations = {label: (low + high) / 2
                                for label, (low, high) in bounds.items()}
                rows = {row[1]: row for row in evaluate(code, observations).rows}
                for label, expected in (
                    ('included clamp screw count', '1 count'),
                    ('surface roughness, marked faces', '6.3 um'),
                    ('surface roughness, unmarked faces', '25 um'),
                ):
                    row = rows[label]
                    self.assertEqual(row[0], GAP)
                    self.assertEqual(row[2], expected)
                    self.assertEqual(row[5], 'US332 2019 US p.332')
                    self.assertIn('DECLARED GAP', row[6])


class MountingFinishRequirements(unittest.TestCase):
    def test_every_supported_size_retains_finish_gaps(self):
        from vendors.misumi.scs.collar.src.catalog import split_samples, counterbored_samples
        from vendors.misumi.scs.collar.src.check import mounting_requirements, evaluate_mounting
        for family, samples, page in (
            ('split-standard', split_samples(), 334),
            ('counterbored', counterbored_samples(), 337),
        ):
            for code in samples:
                with self.subTest(family=family, code=code):
                    _, bounds, _ = mounting_requirements(code, family)
                    observations = {label: (low + high) / 2
                                    for label, (low, high) in bounds.items()}
                    # Even supplied finish numbers cannot substitute for a
                    # missing surface-finish measurement adapter.
                    observations['surface roughness, marked faces'] = 6.3
                    observations['surface roughness, unmarked faces'] = 25
                    rows = {row[1]: row for row in
                            evaluate_mounting(code, family, observations).rows}
                    for label, expected in (
                        ('surface roughness, marked faces', '6.3 um'),
                        ('surface roughness, unmarked faces', '25 um'),
                    ):
                        row = rows[label]
                        self.assertEqual(row[0], GAP)
                        self.assertEqual(row[2], expected)
                        self.assertEqual(row[5], f'US{page} 2019 US p.{page}')
                        self.assertIn('DECLARED GAP', row[6])
