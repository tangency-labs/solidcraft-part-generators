"""Independent guide diameter checks reject a single changed dimension."""
import unittest
from test_ofb_design import evaluate


class GuideDiameter(unittest.TestCase):
    def test_guide_diameter_mutation_and_missing_surface(self):
        def row(guide):
            faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0],
                                   'radius': r}}
                     for r in ([2.508, 3.50525] + ([] if guide is None else [guide/2]))]
            return next(r for r in evaluate('MPBZU5-8', {}, faces).rows
                        if r[1] == 'inlet guide diameter deviation from nominal D')
        self.assertIs(row(6.96)[0], True)
        self.assertIs(row(6.92)[0], False)
        self.assertIs(row(None)[0], False)
