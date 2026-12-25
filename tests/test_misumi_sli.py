"""MISUMI slide blocks: the printed values, the two code readers, the recipe and the check."""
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

GEN = next(g for g in registry.generators() if g.id == "misumi.sli.slide-block")
cat, checker = GEN.module("catalogue"), GEN.module("check")

# 2019 US p.732, typed from the page.
RANGES = {"A": (50, 150), "B": (20, 80), "C": (5, 60), "T": (5, 15), "L": (50, 150)}
WALL = {3: .8, 4: .8, 5: .8, 6: 1, 8: 1, 10: 1}
BLOCK = "SLI-A120-B50-C20-T10-L100"


def built(code):
    return milled.built(rhai_reader, GEN, code)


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
        self.assertEqual({k: (int(r["min"]), int(r["max"])) for k, r in cat.RANGES.items()}, RANGES)
        self.assertEqual({int(k): float(r["b"]) for k, r in cat.LIMITS.items()}, WALL)
        self.assertEqual(cat.DRAWING, {"step_min": 5, "step_max": 60, "top_min": 20, "wide_c": 15, "wide_l": 100, "t_lower": -.1, "t_upper": -.05,
                                       "tap_factor": 2, "groove_depth": 1.5, "groove_min": 2, "groove_rest": 2})

    def test_every_range_ends_where_it_is_printed(self):
        size = {"A": 100, "B": 40, "C": 10, "T": 10, "L": 100}
        for letter, (low, high) in RANGES.items():
            for value in (low - 1, high + 1, 20.5):
                code = "SLI-" + "-".join(f"{k}{v}" for k, v in {**size, letter: value}.items())
                self.assertIn(f"{letter} must be {low} to {high} mm", self.same(code)[1] or "", code)

    def test_refusals_say_why(self):
        for code, text in (("SLI-A120-B80-C20-T15-L100", "B - T must be 5 to 60"), ("SLI-A120-B20-C20-T15-L100", None), ("SLI-A60-B50-C21-T10-L100", "A - 2C must be 20"),
                           ("SLI-A120-B50-C16-T10-L101", "L must be 100 mm or less"), ("SLI-A120-B50-C20-T10L100", f"did you mean {BLOCK}?"),
                           ("SLI-A120-B50-C20-T10", "ordering code")):
            if text:
                self.assertIn(text, self.same(code)[1] or "", code)
            else:
                self.assertIsNone(self.same(code)[1], code)
        for extra, text in (("ZC", "ZC is not printed for SLI"), ("SS15-M7", "M 7 is not listed"), ("SS15.5-M5", "SS must be a whole number"), ("SS0-M5", "SS must be a whole number"),
                            ("SS15", "SS is written SS<mm>-M<size>"), ("M5-SS15", "M is not printed"), ("SS15-M5-TM10-F10", "one alteration to a code"),
                            ("SS-M5", "SS is written"), ("TM-F10", "TM is written TM<mm>-F<mm>"), ("TM1-F10", "TM and F must be 2"), ("TM10-F1", "TM and F must be 2"),
                            ("TM30-F29", "TM + F must be 58"), ("JQ15-F20-Y12-G50-M6", "JQ is not modeled")):
            self.assertIn(text, self.same(f"{BLOCK}-{extra}")[1] or "", extra)

    def test_the_machining_limits(self):
        """Each pair: the last value that leaves the printed wall, and the next one, which does not."""
        for good, bad, text in (("SS4-M5", "SS3-M5", "below the hole"), ("SS46-M5", "SS47-M5", "above the hole"), ("SS6-M10", "SS5-M10", "less than 1 mm below"),
                                ("SQ24-Y15-G10-M5", "SQ23-Y15-G10-M5", "and the shoulder"), ("SQ57-Y15-G10-M5", "SQ58-Y15-G10-M5", "left and the right"),
                                ("SQ30-Y4-G10-M5", "SQ30-Y3-G10-M5", "below the lower"), ("SQ30-Y15-G6-M5", "SQ30-Y15-G5-M5", "lower and the upper"),
                                ("SQ30-Y15-G31-M5", "SQ30-Y15-G32-M5", "above the upper"), ("JD5-Y12-G30-M8", "JD4-Y12-G30-M8", "left edge"),
                                ("JD75-Y12-G30-M8", "JD76-Y12-G30-M8", "right edge"), ("JD40-Y5-G30-M8", "JD40-Y4-G30-M8", "front end"),
                                ("JD40-Y12-G9-M8", "JD40-Y12-G8-M8", "between the two holes"), ("JD40-Y12-G83-M8", "JD40-Y12-G84-M8", "rear end")):
            self.assertIsNone(self.same(f"{BLOCK}-{good}")[1], good)
            self.assertIn(text, self.same(f"{BLOCK}-{bad}")[1] or "", bad)
        small = "SLI-A60-B{}-C10-T10-L50-JD20-Y10-G30-M10"
        self.assertIsNone(self.same(small.format(21))[1])
        self.assertIn("below the holes", self.same(small.format(20))[1] or "")
        low = "SLI-A150-B30-C40-T15-L100-SQ{}-Y4-G{}-M3"                     # the upper holes below the shoulder: 15 - 4 - 9 leaves 2, less than 2.3
        self.assertIsNone(self.same(low.format(20, 8))[1])
        self.assertIn("between an upper hole and the shoulder", self.same(low.format(20, 9))[1] or "")
        self.assertIsNone(self.same(low.format(42, 9))[1])                   # past the corner of the shoulder: 2 across and 2 down


class Shape(unittest.TestCase):
    def test_files_are_well_formed(self):
        for folder in (GEN.dir / "parametric").iterdir():
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [])

    def test_the_recipe_passes_its_check_for_every_code(self):
        for code in milled.codes(GEN, True):
            self.assertEqual(failures(code, built(code)), [], code)

    def test_every_thread_is_picked_on_the_wall_of_its_own_bore(self):
        taps = {f"M{k}": float(r["drill"]) for k, r in cat._load("taps.csv").items()}
        for recipe in GEN.dir.glob("parametric/*/*.recipe.json"):
            for name, walls, wanted, bore, _ in milled.thread_picks(recipe):
                self.assertEqual((walls, bore), ([wanted], taps[name.split("_")[2]]), name)

    def test_a_turned_block_fails(self):
        for code, axis, text in ((f"{BLOCK}-SS15-M5", 1, "SS thread in the front end: thread to"), (f"{BLOCK}-SQ30-Y15-G10-M5", 1, "SQ lower left thread in the front end: thread to"),
                                 (f"{BLOCK}-JD30-Y12-G30-M8", 0, "JD front thread in the top: thread"), (f"{BLOCK}-JD40-Y12-G30-M8", 1, "JD front thread in the top: thread"),
                                 (BLOCK, 2, "T bottom to the shoulders"), (f"{BLOCK}-TM10-F10", 2, "faces toward -Z: groove floors")):
            self.assertIn(text, failures(code, milled.mirrored(built(code), axis)), (code, axis))

    def test_swapped_letters_fail(self):
        for pair in ("a b", "b l", "c t", "a l", "b t"):
            self.assertNotEqual(failures(swapped(BLOCK, *pair.split()), built(BLOCK)), [], pair)
        for extra, pairs in (("SQ30-Y15-G10-M5", ("SQ Y", "Y G", "SQ G")), ("JD40-Y12-G30-M8", ("JD Y", "Y G", "JD G")), ("TM12-F10", ("TM F",)), ("SS15-M5", ("SS M",))):
            for one, two in (pair.split() for pair in pairs):
                part = GEN.parse(f"{BLOCK}-{extra}")
                part.values = {**part.values, one: part.values[two], two: part.values[one]}
                if part.values.get("M", 5) not in WALL:
                    part.values["M"] = 10.0
                self.assertNotEqual(failures(part, built(f"{BLOCK}-{extra}")), [], (extra, one, two))

    def test_another_block_fails(self):
        for one, two in (("", "-SS15-M5"), ("", "-TM10-F10"), ("-SS15-M5", "-SS16-M5"), ("-SS15-M5", "-SS15-M6"), ("-JD40-Y12-G30-M8", "-JD40-Y12-G31-M8")):
            self.assertNotEqual(failures(BLOCK + one, built(BLOCK + two)), [], (one, two))
            self.assertNotEqual(failures(BLOCK + two, built(BLOCK + one)), [], (two, one))


if __name__ == "__main__":
    unittest.main()
