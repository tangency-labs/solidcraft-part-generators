"""Catalog-based feasibility of opposing thin-wall end rounds; no CAD build."""
import unittest
from decimal import Decimal

from test_ofb_design import SIZES, ROOT
from ofb_design_src.end_details import thin_wall_round_clearance


class ThinWallEndClearance(unittest.TestCase):
    def test_midpoint_policy_conflicts_with_smallest_printed_wall(self):
        spec = SIZES['MPBZU', '5']
        self.assertEqual(thin_wall_round_clearance(spec), {
            'barrel_end_mm': Decimal('-0.00275'),
            'guide_end_mm': Decimal('-0.028'),
        })

    def test_every_listed_thin_wall_size_and_code(self):
        audited = set()
        for (kind, size), spec in SIZES.items():
            if kind != 'MPBZU':
                continue
            midpoint = thin_wall_round_clearance(spec)
            minimum = thin_wall_round_clearance(spec, use_midpoints=False)
            for length in spec['lengths_mm'].split('|'):
                code = kind + size + '-' + length
                audited.add(code)
                with self.subTest(code=code):
                    # Smaller catalog radii leave a positive planar land at
                    # both ends without changing any main fit dimension.
                    self.assertTrue(all(v > 0 for v in minimum.values()))
                    if size in ('5', '6', '8', '10'):
                        self.assertTrue(all(v < 0 for v in midpoint.values()))
                    else:
                        self.assertTrue(all(v > 0 for v in midpoint.values()))
        codes = ROOT.joinpath('codes.txt').read_text().splitlines()
        self.assertTrue({c for c in codes if c.startswith('MPBZU')} <= audited)
        self.assertTrue(audited)

    def test_cannot_apply_thin_wall_audit_to_other_topologies(self):
        with self.assertRaises(ValueError):
            thin_wall_round_clearance(SIZES['MPBZ', '5'])
