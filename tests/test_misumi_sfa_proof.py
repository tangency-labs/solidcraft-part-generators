"""Proof hook of the stepped shaft on CALCULATED replies (tests/calculated_replies.py); CI records the real ones."""
import inspect
import os
import sys
import unittest

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
from calculated_replies import stepped_shaft
from proof_moves import letters, outside, overlay_box
from runtime import registry

CODE = "SFAA35-60-F44-P11-M8-N20"
PROOF = registry.find(CODE).module("proof")
NOT_PRINTED = ("end_m", "end_n")                                  # the depth of the tap drill bores: appearance, approximate
ONLY_A_LIMIT = ("p_end", "d_start", "d_end")                      # corner radius R and chamfer C: "or less"


class Proof(unittest.TestCase):
    def test_every_printed_letter_has_a_line_and_matches(self):
        self.assertEqual(letters(PROOF, CODE, stepped_shaft()), {"D", "P", "F", "L", "(Y)", "M", "N", "Mx2", "Nx2", "R", "C"})
        self.assertEqual(outside(PROOF, CODE, stepped_shaft()), [])
        self.assertEqual(overlay_box(PROOF, CODE, stepped_shaft()), (35, 35))

    def test_a_face_moved_by_a_tenth_fails(self):
        for name, p in inspect.signature(stepped_shaft).parameters.items():
            if name in NOT_PRINTED + ONLY_A_LIMIT:
                continue
            for by in (-1, 1) if name.startswith("size") else (-.1, .1):
                with self.subTest(face=name, by=by):
                    self.assertTrue(outside(PROOF, CODE, stepped_shaft(**{name: p.default + by})))

    def test_the_moved_face_fails_its_own_letter(self):
        for name, letter in (("d", "D"), ("p", "P"), ("x0", "F"), ("shoulder", "L"), ("x1", "(Y)"), ("thread_m", "Mx2"), ("thread_n", "Nx2"), ("bore_m", "M")):
            p = inspect.signature(stepped_shaft).parameters[name]
            self.assertIn(letter, [i.split(":")[0] for i in outside(PROOF, CODE, stepped_shaft(**{name: p.default + .1}))], name)

    def test_limits_are_measured_but_get_no_result(self):
        rows = {r["item"].split(",")[0]: r for r in PROOF.dimensions(CODE, {}, {}, stepped_shaft(p_end=-.3, d_end=59.5))}
        for item, limit, got in (("R: corner of step and shoulder", "0.5 or less", .3), ("C: outer edge of the plain end", "1 or less", .5)):
            self.assertEqual((rows[item]["printed"], round(rows[item]["ours"], 6)), (limit, got))

    def test_other_drawings_are_refused_by_name(self):
        for code in ("SFAH20-100-F25-P16-M10-T20", "SFAR20-300"):
            with self.assertRaisesRegex(ValueError, "p.254 only"):
                PROOF.drawing(code)


if __name__ == "__main__":
    unittest.main()
