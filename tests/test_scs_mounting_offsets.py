"""Independent hole positions must retain the centered catalog pitch pattern."""
import unittest

from runtime.check import GAP
from vendors.misumi.scs.collar.src.catalog import counterbored_samples, through_samples
from vendors.misumi.scs.collar.src.check import (
    cylinder_observations, evaluate_mounting, evaluate_remaining,
    mounting_requirements, remaining_requirements,
)


class MountingOffsets(unittest.TestCase):
    @staticmethod
    def faces(pitch, radii, shift=0):
        return [dict(cylinder=dict(radius=r, origin=[sign * pitch / 2 + shift, 0, 97],
                                   axis=[0, 0, -1]))
                for sign in (-1, 1) for r in radii]

    def rows(self, code, family, observations):
        evaluate = evaluate_mounting if family == 'counterbored' else evaluate_remaining
        return {r[1]: r for r in evaluate(code, family, observations).rows}

    def test_all_supported_mounting_sizes(self):
        for family, codes, requirements in (
            ('counterbored', counterbored_samples(), mounting_requirements),
            ('through-holes', through_samples(), remaining_requirements),
        ):
            for code in codes:
                with self.subTest(code=code):
                    spec, bounds, *_ = requirements(code, family)
                    if family == 'through-holes' and 'through' not in spec['mounting']:
                        continue
                    pitch = float(spec['P'])
                    radii = ([float(spec['d1']) / 2, float(spec['d2']) / 2]
                             if family == 'counterbored' else [float(spec['S']) / 2])
                    faces = self.faces(pitch, radii)
                    observed = cylinder_observations(faces, family)
                    rows = self.rows(code, family, observed)
                    for side in ('left', 'right'):
                        label = 'mounting offset ' + side
                        self.assertEqual(bounds[label], (pitch / 2, pitch / 2))
                        self.assertEqual(observed[label], pitch / 2)
                        self.assertIs(rows[label][0], True)
                        self.assertIn(spec['source'], rows[label][5])
                    # A rigid translation preserves pitch but breaks both locations.
                    shifted = cylinder_observations(self.faces(pitch, radii, .5), family)
                    rows = self.rows(code, family, shifted)
                    self.assertIs(rows['P'][0], True)
                    for side in ('left', 'right'):
                        self.assertIs(rows['mounting offset ' + side][0], False)

    def test_ambiguous_or_missing_stations_remain_gaps(self):
        for family, code, radii in (
            ('counterbored', 'SCSG10-10', [2, 3]),
            ('through-holes', 'SCSM10-10', [2]),
        ):
            faces = self.faces(20, radii)
            # Remove a station, or add an extra distinct radius at each station.
            for incomplete in (faces[:len(radii)], faces + self.faces(20, [4])):
                rows = self.rows(code, family, cylinder_observations(incomplete, family))
                for side in ('left', 'right'):
                    self.assertEqual(rows['mounting offset ' + side][0], False)
