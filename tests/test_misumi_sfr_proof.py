"""Proof hook of the D5 rotary shaft on CALCULATED replies (tests/calculated_replies.py); CI records the real ones."""
import inspect
import os
import sys
import unittest

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
from calculated_replies import flat_shaft
from proof_moves import letters, outside, overlay_box
from runtime import registry

CODE = "SFR5-60-FC1-G20"
PROOF = registry.find(CODE).module("proof")


class Proof(unittest.TestCase):
    def test_every_printed_letter_has_a_line_and_matches(self):
        self.assertEqual(letters(PROOF, CODE, flat_shaft()), {"L", "D", "C", "FC", "G", "H"})
        self.assertEqual(outside(PROOF, CODE, flat_shaft()), [])
        self.assertEqual(overlay_box(PROOF, CODE, flat_shaft()), (5, 5))

    def test_a_face_moved_by_a_tenth_fails(self):
        for name, p in inspect.signature(flat_shaft).parameters.items():
            for by in (-.1, .1):
                with self.subTest(face=name, by=by):
                    self.assertTrue(outside(PROOF, CODE, flat_shaft(**{name: p.default + by})))

    def test_the_moved_face_fails_its_own_letter(self):
        for name, letter in (("x1", "L"), ("d", "D"), ("disc1", "C"), ("start", "FC"), ("stop", "G"), ("flat", "H")):
            p = inspect.signature(flat_shaft).parameters[name]
            self.assertIn(letter, [i.split(":")[0] for i in outside(PROOF, CODE, flat_shaft(**{name: p.default + .1}))], name)


if __name__ == "__main__":
    unittest.main()
