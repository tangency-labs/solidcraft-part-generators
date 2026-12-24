"""MISUMI configurable slide plates: the printed values, the two code readers, the recipe and the check."""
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

GEN = next(g for g in registry.generators() if g.id == "misumi.grpz.slide-plate")
cat, checker = GEN.module("catalogue"), GEN.module("check")

# 2019 US p.734, typed from the page. X by A, Y by B (only where the condition holds together).
TWO = [(50, 60, 30), (61, 80, 40), (81, 100, 60), (101, 120, 80), (121, 150, 100)]
X = {"GRPZ2H": TWO, "GRPZ2HA": TWO, "GRPZ2HB": TWO, "GRPZ3H": [(151, 180, 65), (181, 200, 80)],
     "GRPZ4H": [(80, 100, 60), (101, 120, 80), (121, 150, 100)], "GRPZ6H": [(150, 180, 65), (181, 200, 80)]}
Y = {"GRPZ2HA": [(50, 80, 30)], "GRPZ2HB": [(50, 80, 30)], "GRPZ4H": [(50, 80, 30), (81, 100, 60)], "GRPZ6H": [(100, 100, 60), (101, 120, 80)]}
B = {"GRPZ2H": (28, 80), "GRPZ3H": (28, 80), "GRPZ2HA": (50, 100), "GRPZ2HB": (50, 100), "GRPZ4H": (50, 100), "GRPZ6H": (100, 150)}
HOLES = {"P5": (5.5, 11.5, 3), "P6": (6.5, 13.5, 3.5), "Z6": (6.5, 11, 4.5), "Z8": (9, 14, 5.5)}
SCREWS = {"GRPZ3H": ("P6", "P6|Z8"), "GRPZ6H": ("P6", "P6|Z8")}


def built(code):
    """(inspect.measure, faces, edges) of the part as drawn."""
    part = milled.part(rhai_reader, GEN, code)
    return *part.reply()[:2], part.circles()


def turned(reply, k):
    """The same plate exchanged end for end along one axis."""
    measurement, faces, _ = milled.mirrored((*reply[:2], []), k)
    turn = sum(reply[0]["bodies"][0]["bbox"][end][k] for end in ("min", "max"))
    return measurement, faces, [{e: [turn - v if i == k else v for i, v in enumerate(p)] for e, p in edge.items()} for edge in reply[2]]


def failures(part, reply):
    part = GEN.parse(part) if isinstance(part, str) else part
    return [r[1] for r in checker.evaluate(part, *reply).rows if r[0] is False]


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
            if code == 'GRPZ-150-100-10-Z6':                                    # no layout: no design reads it, SolidCraft refuses in its own words
                self.assertEqual(milled.solidcraft(rhai_reader, GEN, code), (None, 'no template'))
                self.assertIsNone(milled.python(GEN, code)[0])
                continue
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
        def lines(rows, letter, column):
            out = {}
            for key, r in rows.items():
                out.setdefault(key.rpartition("-")[0], []).append((int(r[f"{letter}_min"]), int(r[f"{letter}_max"]), int(r[column])))
            return out
        self.assertEqual(lines(cat.X_PITCH, "A", "X"), X)
        self.assertEqual(lines(cat.Y_PITCH, "B", "Y"), Y)
        self.assertEqual({k: tuple(float(r[c]) for c in ("d", "d1", "h")) for k, r in cat.HOLES.items()}, HOLES)
        for typ, r in cat.TYPES.items():
            self.assertEqual((int(r["B_min"]), int(r["B_max"])), B[typ])
            self.assertEqual((r["screws_5"], r["screws_10"]), SCREWS.get(typ, ("P5", "P6|Z6")))

    def test_hole_places(self):
        for code, places in (("GRPZ2H-100-50-5-P5", {(20, 25), (80, 25)}), ("GRPZ3H-160-50-5-P6", {(15, 25), (80, 25), (145, 25)}),
                             ("GRPZ2HA-100-50-5-P5", {(20, 10), (80, 40)}), ("GRPZ2HB-100-50-5-P5", {(20, 40), (80, 10)}),
                             ("GRPZ4H-150-100-10-Z6", {(25, 20), (25, 80), (125, 20), (125, 80)}),
                             ("GRPZ6H-200-120-10-Z8", {(x, y) for x in (20, 100, 180) for y in (20, 100)})):
            self.assertEqual(set(GEN.parse(code).places), places, code)

    def test_refusals_say_why(self):
        for code, text in (("GRPZ2H-49-40-5-P5", "A must be 50 to 150 mm"), ("GRPZ3H-150-40-5-P6", "A must be 151 to 200 mm"),
                           ("GRPZ4H-79-50-5-P5", "A must be 80 to 150 mm"), ("GRPZ2H-100-27-5-P5", "B must be 28 to 80 mm"),
                           ("GRPZ2H-60-70-5-P5", "A must be B or more"), ("GRPZ2H-100.5-50-5-P5", "in 1 mm steps"), ("GRPZ2H-100-50.5-5-P5", "in 1 mm steps"),
                           ("GRPZ2H-100-50-8-P5", "T 8 mm is not listed"), ("GRPZ2H-100-50-5-P6", "P6 is not listed for GRPZ2H with T 5"),
                           ("GRPZ3H-160-50-10-Z6", "listed: P6, Z8"), ("GRPZ2HA-150-81-5-P5", "with B over 80 mm is not modeled"),
                           ("GRPZ6H-200-121-10-Z8", "with B over 120 mm is not modeled"), ("GRPZ4H-150-10010-Z6", "did you mean GRPZ4H-150-100-10-Z6?"),
                           ("GRPZ4H-150-100-10", "ordering code")):
            self.assertIn(text, self.same(code)[1] or "", code)


class Shape(unittest.TestCase):
    def test_files_are_well_formed(self):
        for folder in (GEN.dir / "parametric").iterdir():
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [])

    def test_the_recipe_passes_its_check_for_every_code(self):
        for code in milled.codes(GEN, True):
            self.assertEqual(failures(code, built(code)), [], code)

    def test_a_mirrored_plate_fails(self):
        """2HA and 2HB are mirror images: each must fail as the other."""
        for code, other in (("GRPZ2HA-100-60-5-P5", "GRPZ2HB-100-60-5-P5"), ("GRPZ2HA-80-60-10-Z6", "GRPZ2HB-80-60-10-Z6")):
            for one, two in ((code, other), (other, code)):
                self.assertIn("cylinders on no printed hole axis", failures(one, built(two)), (one, two))
                self.assertIn("cylinders on no printed hole axis", failures(one, turned(built(one), 0)), one)
                self.assertEqual(failures(one, turned(built(two), 0)), [], (one, two))

    def test_a_plate_turned_over_fails(self):
        for code in ("GRPZ2H-100-50-5-P5", "GRPZ4H-150-100-10-Z6"):
            self.assertTrue(any("circles by height" in name for name in failures(code, turned(built(code), 2))), code)

    def test_swapped_letters_fail(self):
        for code in ("GRPZ2H-100-50-5-P5", "GRPZ6H-200-120-10-Z8"):
            for pair in ("a b", "b t", "d d1", "d1 h", "d h", "t h"):
                self.assertNotEqual(failures(swapped(code, *pair.split()), built(code)), [], (code, pair))

    def test_another_plate_fails(self):
        for code, other in (("GRPZ2H-60-50-5-P5", "GRPZ2H-61-50-5-P5"), ("GRPZ4H-150-80-10-Z6", "GRPZ4H-150-80-10-P6"), ("GRPZ2H-100-50-5-P5", "GRPZ2HA-100-50-5-P5"),
                            ("GRPZ4H-150-100-10-P6", "GRPZ6H-150-100-10-P6")):
            self.assertNotEqual(failures(code, built(other)), [], (code, other))
            self.assertNotEqual(failures(other, built(code)), [], (other, code))


if __name__ == "__main__":
    unittest.main()
