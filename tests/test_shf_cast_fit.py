"""Printed SHA rounds/chamfers must leave positive shared edge lengths."""
import unittest
from test_shf_proof import load


class CastFitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        package = load().__package__
        cls.holder = __import__(package+'.holder', fromlist=['holder'])
        cls.fit = __import__(package+'.cast_fit', fromlist=['cast_fit'])

    def test_every_printed_size_has_room_for_edge_treatments(self):
        for family, sizes in (('standard', self.holder.CAST_STANDARD_SIZES),
                              ('wide', self.holder.CAST_WIDE_SIZES)):
            for size, spec in sizes.items():
                with self.subTest(family=family, size=size):
                    margins = self.fit.margins(family, spec)
                    self.assertEqual(len(margins), 6)
                    self.assertTrue(all(v > 0 for v in margins.values()), margins)

    def test_tangent_and_overlapping_rounds_are_detected(self):
        spec = dict(self.holder.CAST_STANDARD_SIZES['10'])
        for width, expected in [('2', 0), ('1.5', -.5)]:
            with self.subTest(width=width):
                self.assertEqual(self.fit.margins('standard', dict(spec, T=width))
                                 ['side foot top'], expected)

    def test_round_and_chamfer_share_lower_stem(self):
        spec = dict(self.holder.CAST_STANDARD_SIZES['10'])
        # S=6, H=8 leaves exactly the R1+C1 tangent lengths, no straight edge.
        self.assertEqual(self.fit.margins('standard', dict(spec, H='8'))
                         ['side lower stem'], 0)
        self.assertLess(self.fit.margins('standard', dict(spec, H='7.5'))
                        ['side lower stem'], 0)

    def test_slit_removes_top_edge_length(self):
        spec = dict(self.holder.CAST_STANDARD_SIZES['10'])
        self.assertEqual(self.fit.margins('standard', dict(spec, L2='4', C='2'))
                         ['front top jaw'], 0)

    def test_nonfinite_and_nonpositive_inputs_are_rejected(self):
        spec = dict(self.holder.CAST_STANDARD_SIZES['10'])
        for key in ('L2', 'C', 'H1', 'H', 'S', 'T'):
            for value in ('nan', 'inf', '0', '-1'):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    self.fit.margins('standard', dict(spec, **{key: value}))
