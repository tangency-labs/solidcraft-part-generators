"""MISUMI L-gibs: the printed values, the two code readers, the recipe and the check."""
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

GEN = next(g for g in registry.generators() if g.id == "misumi.grr.l-gib")
cat, checker = GEN.module("catalogue"), GEN.module("check")

# 2019 US p.729, typed from the page: B -> A, S, W, T, X, Y, d1, d2, h, d3, the A with three holes.
PRINTED = {"12.5": ("30 40 60 80 100 120", "5", 3.5, 10, 5, 4.5, 8, 4.5, 4.5, 3, "120"),
           "15": ("40 60 80 100 120 150", "5", 5, 10, 5, 5, 8, 4.5, 4.5, 4, "120 150"),
           "20": ("60 80 100 120 150 200", "8 10", 5, 15, 7, 7, 9.5, 5.5, 5.5, 5, "150 200"),
           "25": ("80 100 120 150 200 250", "10 12 15", 5, 20, 10, 10, 11, 6.5, 6.5, 6, "150 200 250"),
           "30": ("80 100 120 150 200 300", "12 15 20", 8, 25, 10, 10, 14, 9, 9, 8, "150 200 300")}
PITCH = {30: 8, 40: 12, 60: 24, 80: 30, 100: 40, 120: 60, 150: 90, 200: 140, 250: 190, 300: 240}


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
        columns = ("W", "T", "X", "Y", "d1", "d2", "h", "d3")
        self.assertEqual({b: (r["A"].replace("|", " "), r["S"].replace("|", " "), *(float(r[c]) for c in columns), r["three"].replace("|", " "))
                          for b, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual({int(a): float(r["l"]) for a, r in cat.PITCH.items()}, PITCH)

    def test_the_types_each_size_is_offered_in(self):
        none = {"GRMZ": {"12.5"}, "GRRP": {"12.5", "15-150", "25-250", "30-300"}}
        for typ in cat.TYPES:
            for b, r in PRINTED.items():
                for a in r[0].split():
                    offered = not {b, f"{b}-{a}"} & none.get(typ, set())
                    self.assertEqual(self.same(f"{typ}{b}-{a}-{r[1].split()[0]}")[1] is None, offered, (typ, b, a))

    def test_refusals_say_why(self):
        for code, text in (("GRR18-60-5", "B 18 mm is not listed"), ("GRR12.5-150-5", "A 150 mm is not listed for B 12.5"), ("GRR20-60-5", "listed: 8, 10"),
                           ("GRMZ12.5-60-5", "GRMZ is not offered in B 12.5"), ("GRRP15-150-5", "GRRP is not offered in B 15 with A 150"),
                           ("GRR20-100-8-SC14", "SC must be 1 to 13 mm"), ("GRR20-100-8-SC0", "SC0 is not printed"),
                           ("GRR20-100-8-SC", "SC is not printed for GRR"), ("GRR20-100-8-NC", "NC is not printed for GRR"),
                           ("GRR20-100-8-SC5-SC6", "SC5-SC6 is not printed"), ("GRRMG30-150-20", "near code: GRRM30-150-20"), ("GRR20-1008", "did you mean GRR20-100-8?"),
                           ("GRR20-100-8SC5", "did you mean GRR20-100-8-SC5?"), ("GRR20-100", "ordering code"), ("GRR20-100-8-SC5.5", "ordering code")):
            self.assertIn(text, self.same(code)[1] or "", code)
        self.assertNotIn("near code", self.same("GRRMG30-150-5")[1])

    def test_the_relief_is_drawn_inside_its_limits(self):
        for code, depth in (("GRR20-100-10", 10.035), ("GRMZ30-300-20", 20.035), ("GRRP20-100-10", 10), ("GRR20-100-8-SC5", 5)):
            design = rhai_reader.read(GEN.dir, code)[0]
            self.assertAlmostEqual(rhai_reader.readers(GEN.dir)[design].parse(code)[0]["parameters"]["relief_s"], depth, 9, code)


class Shape(unittest.TestCase):
    def test_files_are_well_formed(self):
        for folder in (GEN.dir / "parametric").iterdir():
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [])

    def test_the_recipe_passes_its_check_for_every_code(self):
        for code in milled.codes(GEN, True):
            self.assertEqual(failures(code, built(code)), [], code)

    def test_a_mirrored_part_fails(self):
        for code in ("GRR12.5-120-5", "GRRN20-100-10", "GRRP30-200-12"):
            self.assertIn("left hole: coaxial cylinders", failures(code, milled.mirrored(built(code), 1)), code)
            self.assertIn("left hole: floor h below the front face, axis Y below the upper edge", failures(code, milled.mirrored(built(code), 2)), code)
            self.assertIn("S back face to the wall of the relief", failures(code, milled.mirrored(built(code), 2)), code)

    def test_swapped_letters_fail(self):
        for code in ("GRR12.5-120-5", "GRRMN25-250-15", "GRMZ30-80-12"):
            for pair in ("a b", "b t", "w y", "w s", "d1 d2", "d1 h", "x d1", "y d1", "t s"):
                self.assertNotEqual(failures(swapped(code, *pair.split()), built(code)), [], (code, pair))
        self.assertNotEqual(failures(swapped("GRRN20-100-10", "dowel", "d2"), built("GRRN20-100-10")), [])
        self.assertNotEqual(failures(swapped("GRRN20-100-10", "dowel", "pitch"), built("GRRN20-100-10")), [])

    def test_another_gib_fails(self):
        for code, other in (("GRR20-100-8", "GRRN20-100-8"), ("GRR20-100-8", "GRR20-100-10"), ("GRR20-100-8", "GRR20-100-8-SC5"), ("GRR20-100-8", "GRRP20-100-8")):
            self.assertNotEqual(failures(code, built(other)), [], (code, other))
            self.assertNotEqual(failures(other, built(code)), [], (other, code))

    def test_a_missing_or_extra_hole_fails(self):
        for code, holes in (("GRR20-150-8", 2), ("GRR20-120-8", 3)):
            part = GEN.parse(code)
            part.holes = holes
            self.assertNotEqual(failures(part, built(code)), [], code)


if __name__ == "__main__":
    unittest.main()
