"""Printed common requirements retain size applicability and source citations."""
import unittest
from runtime.check import GAP
from vendors.misumi.scs.collar.src.check import evaluate_remaining


class CommonRequirements(unittest.TestCase):
    def evidence(self, code, family):
        return {r[1]: r for r in evaluate_remaining(code, family, {}).rows}

    def test_chamfer_changes_at_printed_size_boundary(self):
        for family, small, large, page in (
            ('through-holes', 'SCSM25-15', 'SCSM30-15', '338'),
            ('shoulder', 'SCSBN25-28', 'SCSBN30-35', '347'),
        ):
            for code, expected in ((small, '0.5 mm'), (large, '1 mm')):
                with self.subTest(code=code):
                    row = self.evidence(code, family)['edge chamfer']
                    self.assertEqual(row[0], GAP)
                    self.assertEqual(row[2], expected)
                    self.assertIn('p.' + page, row[5])

    def test_urethane_hardness_and_chamfer_select_family_and_size(self):
        for code, hardness, chamfer in (
            ('SCD6', '70 Shore A', '0.5 mm'),
            ('SCD8', '90 Shore A', '0.5 mm'),
            ('SCD15', '90 Shore A', '1 mm'),
            ('SCDJ20-13', '70 Shore A', '0.5 mm'),
        ):
            rows = self.evidence(code, 'urethane')
            self.assertEqual(rows['damper hardness'][2], hardness)
            self.assertEqual(rows['edge chamfer'][2], chamfer)
            self.assertEqual(rows['allowable temperature'][2], '70 C')
            self.assertEqual(rows['damper hardness'][0], GAP)

    def test_roughness_and_accessories_have_separate_gap_rows(self):
        rows = self.evidence('SCSBN10-14', 'shoulder')
        for label, expected in [('surface roughness, marked faces', '6.3 um'),
                                ('surface roughness, unmarked faces', '25 um'),
                                ('included screws', '1 count')]:
            self.assertEqual(rows[label][0], GAP)
            self.assertEqual(rows[label][2], expected)
            self.assertIn('US347', rows[label][5])

    def test_every_catalog_size_has_one_applicable_chamfer(self):
        from vendors.misumi.scs.collar.src.catalog import (
            through_samples, shoulder_samples, urethane_samples)
        for family, samples in [('through-holes', through_samples()),
                                ('shoulder', shoulder_samples()),
                                ('urethane', urethane_samples())]:
            for code in samples:
                with self.subTest(code=code):
                    rows = evaluate_remaining(code, family, {}).rows
                    chamfers = [r for r in rows if r[1] == 'edge chamfer']
                    self.assertEqual(len(chamfers), 1)
                    self.assertEqual(chamfers[0][0], GAP)
                    self.assertRegex(chamfers[0][2], r'^\d+(\.\d+)? mm$')
                    self.assertIn('2019 US p.', chamfers[0][5])
