"""MISUMI oil free gibs: the printed values, the two code readers, the recipe and the check."""
import copy
import re
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import milled_recipe as milled, rhai_reader

GEN = next(g for g in registry.generators() if g.id == "misumi.sgrmz.gib")
cat, checker = GEN.module("catalogue"), GEN.module("check")

# 2019 US p.731, typed from the page: B -> T, A, X, Y, d1, d2, h, the A with three holes.
PRINTED = {"15": (10, "40 60 80 100 120", 5, 5, 8, 4.5, 4.5, "120"), "20": (15, "60 80 100 120 150 200", 7, 7, 9.5, 5.5, 5.5, "150 200"),
           "25": (20, "80 100 120 150 200", 10, 10, 11, 6.5, 6.5, "150 200"), "30": (25, "80 100 120 150 200", 10, 10, 14, 9, 9, "150 200")}


def built(code):
    return milled.built(rhai_reader, GEN, code)


def failures(part, reply):
    part = GEN.parse(part) if isinstance(part, str) else part
    return [r[1] for r in checker.evaluate(part, *reply[:2]).rows if r[0] is False]


def swapped(code, one, two):
    part = GEN.parse(code)
    wrong = copy.copy(part)
    setattr(wrong, one, getattr(part, two))
    setattr(wrong, two, getattr(part, one))
    return wrong


class Codes(unittest.TestCase):
    def same(self, code):
        got = milled.python(GEN, code)
        self.assertEqual(milled.solidcraft(rhai_reader, GEN, code), got, code)
        return got

    def test_codes_txt_reads_the_same(self):
        for code in milled.codes(GEN, True):
            self.assertEqual(self.same(code), (code, None))
        for code in milled.codes(GEN, False):
            self.assertIsNone(self.same(code)[0], code)

    def test_manifest_examples(self):
        for match in tomllib.loads((GEN.dir / "generator.toml").read_text())["declares"]["matches"]:
            pattern = re.compile(match["pattern"], re.I)
            for code in match["examples"] + milled.codes(GEN, True):
                self.assertRegex(code, pattern)
                self.assertEqual(rhai_reader.read(GEN.dir, code), (match["generator"], None))
            for code in match["negative_examples"]:
                self.assertNotRegex(code, pattern)

    def test_the_printed_table(self):
        self.assertEqual({b: (float(r["T"]), r["A"].replace("|", " "), *(float(r[c]) for c in ("X", "Y", "d1", "d2", "h")), r["three"].replace("|", " "))
                          for b, r in cat.SIZES.items()}, PRINTED)
        every = [f"SGRMZ{b}-{r[0]}-{a}" for b, r in PRINTED.items() for a in r[1].split()]
        self.assertEqual(milled.codes(GEN, True), every)

    def test_refusals_say_why(self):
        for code, text in (("SGRMZ40-25-100", "B 40 mm is not listed"), ("SGRMZ20-10-100", "T 10 mm is not listed for B 20"),
                           ("SGRMZ15-10-150", "A 150 mm is not listed for B 15"), ("SGRMZ25-20-60", "listed: 80, 100, 120, 150, 200"),
                           ("SGRMZ20-120-15", "T 120 mm is not listed"), ("SGRMZ20-15120", "did you mean SGRMZ20-15-120?"),
                           ("SGRMZ20-15", "ordering code"), ("SGRMZ20-15-120-SC5", "ordering code")):
            self.assertIn(text, self.same(code)[1] or "", code)


class Shape(unittest.TestCase):
    def test_files_are_well_formed(self):
        for folder in (GEN.dir / "parametric").iterdir():
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [])

    def test_the_recipe_passes_its_check_for_every_code(self):
        for code in milled.codes(GEN, True):
            self.assertEqual(failures(code, built(code)), [], code)

    def test_a_mirrored_part_fails(self):
        for code in ("SGRMZ15-10-120", "SGRMZ20-15-120"):
            self.assertIn("left hole: coaxial cylinders", failures(code, milled.mirrored(built(code), 1)), code)
            self.assertIn("left hole: floor h below the front face, axis Y below the upper edge", failures(code, milled.mirrored(built(code), 2)), code)

    def test_swapped_letters_fail(self):
        for code in ("SGRMZ15-10-120", "SGRMZ20-15-100", "SGRMZ30-25-200"):
            for pair in ("a b", "b t", "d1 d2", "d1 h", "x d1", "y d1", "t a"):
                self.assertNotEqual(failures(swapped(code, *pair.split()), built(code)), [], (code, pair))

    def test_a_missing_or_extra_hole_fails(self):
        for code, holes in (("SGRMZ20-15-150", 2), ("SGRMZ20-15-120", 3)):
            part = GEN.parse(code)
            part.holes = holes
            self.assertNotEqual(failures(part, built(code)), [], code)


if __name__ == "__main__":
    unittest.main()
