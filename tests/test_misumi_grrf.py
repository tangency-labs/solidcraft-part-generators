"""MISUMI configurable L-gibs: the printed values, the two code readers, the recipe and the check."""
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

GEN = next(g for g in registry.generators() if g.id == "misumi.grrf.l-gib")
cat, checker = GEN.module("catalogue"), GEN.module("check")

# 2019 US p.730, typed from the page: B -> T, S (the note leaves S 5 for B 15), W, Y, d1, d2, h.
PRINTED = {"15": ("10 15", "5", 5, 5, 8, 4.5, 4.5), "20": ("15 20", "5 8 10", 5, 7, 9.5, 5.5, 5.5), "25": ("20 25", "8 10 15", 5, 10, 11, 6.5, 6.5),
           "30": ("25 30", "10 15", 8, 10, 14, 9, 9)}
# (B, largest A of GRRF, largest A of GRMZF, number of holes) by smallest A
LINES = [("15", 40, 99, 95, 2), ("15", 100, 120, 120, 2), ("20", 60, 99, 95, 2), ("20", 100, 200, 200, 3), ("25", 80, 129, 125, 2), ("25", 130, 179, 175, 3),
         ("25", 180, 250, 250, 4), ("30", 100, 149, 145, 2), ("30", 150, 199, 195, 3), ("30", 200, 250, 300, 4)]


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
        self.assertEqual({b: (r["T"].replace("|", " "), r["S"].replace("|", " "), *(float(r[c]) for c in ("W", "Y", "d1", "d2", "h")))
                          for b, r in cat.SIZES.items()}, PRINTED)
        rows = [(k.split("-"), r) for k, r in cat.RANGES.items()]
        steel, bronze = ([(k[1], int(r["A_min"]), int(r["A_max"]), int(r["holes"])) for k, r in rows if k[0] == group] for group in ("steel", "bronze"))
        self.assertEqual(steel, [(b, low, high, n) for b, low, high, _, n in LINES])
        self.assertEqual(bronze, [(b, low, high, n) for b, low, _, high, n in LINES])

    def test_every_length(self):
        """Every A from 30 to 310 is offered exactly where the two tables of the page offer it."""
        gaps = {*range(96, 100), *range(126, 130), *range(166, 170), *range(196, 200), *range(251, 255)}
        for typ in cat.TYPES:
            for b in PRINTED:
                for a in range(30, 311):
                    lines = [x for x in LINES if x[0] == b and x[1] <= a <= x[3 if typ == "GRMZF" else 2]]
                    wanted = bool(lines) and not (typ == "GRMZF" and a in gaps)
                    message = cat.problem(typ, f"{b}-{PRINTED[b][0].split()[0]}-{PRINTED[b][1].split()[0]}-{a}")
                    self.assertEqual("so the code ends with E to" in message, wanted, (typ, b, a, message))

    def test_refusals_say_why(self):
        for code, text in (("GRRF12.5-10-5-60-E8.0-F50.0", "B 12.5 mm is not listed"), ("GRRF20-25-5-100-E8.0-F50.0-G92.0", "T 25 mm is not listed for B 20"),
                           ("GRRF15-15-8-80-E6.0-F70.0", "S 8 mm is not listed for B 15"), ("GRRF15-10-5-121-E6.0-F110.0", "40 to 99, 100 to 120"),
                           ("GRRF20-15-5-60.5-E8.0-F52.0", "A 60.5 mm is not offered"), ("GRMZF15-10-5-97-E6.0-F89.0", "40 to 95, 100 to 120"),
                           ("GRMZF20-15-5-167-E8.0-F80.0-G150.0", "lies between the lengths GRMZF is offered in"), ("GRRF20-20-5-175-E8.0-F95.0", "A 175 has 3 holes"),
                           ("GRRF20-20-5-60-E8.0-F40.0-G52.0", "A 60 has 2 holes"), ("GRRF20-20-5-175-E7.5-F95.0-G160.0", "E must be 8 to 170 mm"),
                           ("GRRF20-20-5-175-E8.3-F95.0-G160.0", "in 0.5 mm steps"), ("GRMZF20-15-8-95-E8.0-F87.5", "F must be 18 to 87 mm"),
                           ("GRRF20-20-5-60-E8.0-F55.5", "runs out of the end"), ("GRRF20-20-5-175-E85.5-F95.0-G160.0", "at E and F run into each other"),
                           ("GRRF20-20-5-175", "A 175 has 3 holes"), ("GRRF20-20-5-175-E8.0F95.0-G160.0", "did you mean GRRF20-20-5-175-E8.0-F95.0-G160.0?"),
                           ("GRRF20-20-5-175-8.0-95.0-160.0", "ordering code")):
            self.assertIn(text, self.same(code)[1] or "", code)
        self.assertIsNone(self.same("GRRF20-20-5-60-E8.0-F55.0")[1])
        self.assertEqual(self.same("GRRF20-20-5-175-E8-F95-G160.5")[0], "GRRF20-20-5-175-E8.0-F95.0-G160.5")


class Shape(unittest.TestCase):
    def test_files_are_well_formed(self):
        for folder in (GEN.dir / "parametric").iterdir():
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [])

    def test_the_recipe_passes_its_check_for_every_code(self):
        for code in milled.codes(GEN, True):
            self.assertEqual(failures(code, built(code)), [], code)

    def test_a_mirrored_part_fails(self):
        for code in ("GRRF20-20-5-175-E8.0-F95.0-G160.0", "GRRMF30-25-15-199-E12.0-F90.0-G180.0"):
            self.assertIn("E hole: coaxial cylinders", failures(code, milled.mirrored(built(code), 0)), code)
            self.assertIn("E hole: coaxial cylinders", failures(code, milled.mirrored(built(code), 1)), code)
            self.assertIn("S back face to the wall of the relief", failures(code, milled.mirrored(built(code), 2)), code)

    def test_swapped_letters_fail(self):
        for code in ("GRRF25-20-10-180-E10.0-F60.0-G115.0-H170.0", "GRMZF30-30-15-300-E12.0-F100.0-G200.0-H288.0"):
            for pair in ("a b", "b t", "w y", "w s", "d1 d2", "d1 h", "y d1", "t s"):
                if code.startswith("GRMZF30-30") and pair == "b t":
                    continue                                                    # B and T are both 30 there
                self.assertNotEqual(failures(swapped(code, *pair.split()), built(code)), [], (code, pair))

    def test_moved_missing_and_extra_holes_fail(self):
        code = "GRRF20-20-5-175-E8.0-F95.0-G160.0"
        for places in ((8.5, 95, 160), (8, 95.5, 160), (8, 95, 159.5), (8, 95), (8, 50, 95, 160)):
            part = GEN.parse(code)
            part.places = places
            self.assertNotEqual(failures(part, built(code)), [], places)


if __name__ == "__main__":
    unittest.main()
