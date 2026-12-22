"""Proof hook of the L-shaped bearing with housing on CALCULATED replies (tests/calculated_replies.py); CI records the real ones."""
import inspect
import os
import sys
import unittest

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
from calculated_replies import l_shaped_housing
from proof_moves import letters, outside, overlay_box
from runtime import registry

CODE = "BGLF6000ZZ-30-KKC"
PROOF = registry.find(CODE).module("proof")
NOT_PRINTED = ("ring_far", "ring1", "groove")                     # groove width and depth, ring thickness: appearance, approximate


class Proof(unittest.TestCase):
    def test_every_printed_letter_has_a_line_and_matches(self):
        self.assertEqual(letters(PROOF, CODE, l_shaped_housing()),
                         {"2", "B", "T", "dh", "D", "d", "S", "W1", "W", "d1", "L", "L1", "h", "H", "KKC"})
        self.assertEqual(outside(PROOF, CODE, l_shaped_housing()), [])
        self.assertEqual(overlay_box(PROOF, CODE, l_shaped_housing()), (38, 47))

    def test_a_face_moved_by_a_tenth_fails(self):
        for name, p in inspect.signature(l_shaped_housing).parameters.items():
            if name in NOT_PRINTED:
                continue
            for by in (-.1, .1):
                with self.subTest(face=name, by=by):
                    self.assertTrue(outside(PROOF, CODE, l_shaped_housing(**{name: p.default + by})))

    def test_the_moved_face_fails_its_own_letter(self):
        for name, letter in (("front", "T"), ("seat", "2"), ("ring0", "B"), ("dh", "dh"), ("D", "D"), ("bearing_d", "d"), ("foot_top", "S"),
                             ("hole_x2", "W1"), ("foot", "W"), ("hole_d1", "d1"), ("right", "L"), ("hole_y2", "L1"), ("seat_z", "h"), ("top", "H"),
                             ("low2", "KKC")):
            p = inspect.signature(l_shaped_housing).parameters[name]
            self.assertIn(letter, [i.split(":")[0] for i in outside(PROOF, CODE, l_shaped_housing(**{name: p.default + .1}))], name)

    def test_codes_the_drawing_does_not_show(self):
        for code, why in (("BGBK6000ZZ-30", "p.991 only"), ("BGLK6000ZZ-30-NA", "not in the housing")):
            with self.assertRaisesRegex(ValueError, why):
                PROOF.drawing(code)


if __name__ == "__main__":
    unittest.main()
