"""MISUMI grooved gibs: the printed values, the two code readers, the recipe and the check."""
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

GEN = next(g for g in registry.generators() if g.id == "misumi.sgra.gib")
cat, checker = GEN.module("catalogue"), GEN.module("check")

# 2019 US p.737, typed from the page: B -> A, S, W, T, X, Y, d1, d2, h, M, largest SC, d of NC.
PRINTED = {"40": ("40 50", "12", 16, 20, 7, 28, 9.5, 5.5, 5.5, 4, None, 5), "50": ("50 60", "15 20", 20, 30, 10, 36, 11, 6.5, 6.5, 5, 21, 6),
           "60": ("60 80 100", "15 20", 30, 30, 10, 46, 11, 6.5, 6.5, 5, 21, 6), "80": ("80 100 120", "20 25", 40, 40, 15, 60, 14, 9, 9, 6, 28, 8)}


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
        columns = ("W", "T", "X", "Y", "d1", "d2", "h", "M", "sc_max", "nc_d")
        self.assertEqual({b: (r["A"].replace("|", " "), r["S"].replace("|", " "), *(float(r[c]) if r[c] else None for c in columns))
                          for b, r in cat.SIZES.items()}, PRINTED)

    def test_refusals_say_why(self):
        for code, text in (("SGRA45-50-12", "B 45 mm is not listed"), ("SGRA40-60-12", "listed: 40, 50"), ("SGRB80-100-15", "S 15 mm is not listed for B 80"),
                           ("SGRA40-50-12-SC6", "SC is not applicable to B 40"), ("SGRA50-60-15-SC22", "SC must be 1 to 21 mm"),
                           ("SGRB80-100-25-SC29", "SC must be 1 to 28 mm"), ("SGRA50-60-15-SC", "SC is not printed for SGRA"),
                           ("SGRA50-60-15-SC0", "SC0 is not printed"), ("SGRB50-60-15-ZC", "ZC is not printed for SGRB"),
                           ("SGRA80-100-25-SC10-NC", "one alteration only, not SC10-NC"), ("SGRA50-6015", "did you mean SGRA50-60-15?"),
                           ("SGRA80-100-25SC10", "did you mean SGRA80-100-25-SC10?"), ("SGRB40-50", "ordering code"), ("SGRA50-60-15-SC6.5", "ordering code")):
            self.assertIn(text, self.same(code)[1] or "", code)

    def test_the_groove_is_drawn_inside_its_limits(self):
        for code, depth in (("SGRA40-50-12", 12.1), ("SGRB80-100-25", 25.1), ("SGRA80-100-25-SC10", 10), ("SGRA50-60-15-SC15", 15)):
            design = rhai_reader.read(GEN.dir, code)[0]
            self.assertAlmostEqual(rhai_reader.readers(GEN.dir)[design].parse(code)[0]["parameters"]["groove_s"], depth, 9, code)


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

    def test_a_part_turned_upside_down_fails(self):
        for code in ("SGRA40-50-12", "SGRB40-50-12", "SGRA80-120-25-NC"):
            self.assertIn("S grooved face to groove floor", failures(code, milled.mirrored(built(code), 2)), code)

    def test_holes_from_the_wrong_side_fail(self):
        """The groove stays, every hole is turned over: the counterbores and threads are then on the other side."""
        for code, row in (("SGRA40-50-12", "lower left hole: floor h above the back face"), ("SGRB40-50-12", "left groove hole: floor h below the groove floor")):
            reply = built(code)
            t = GEN.parse(code).t
            for face in reply[1]:
                x, y, z = face.get("centroid", (0, 0, 0))
                if face["surface_type"] == "plane" and abs(face["plane_normal"][2]) > .9 and abs(x - GEN.parse(code).a / 2) > 1:
                    face["plane_normal"], face["centroid"] = [0, 0, -face["plane_normal"][2]], [x, y, t - z]
            self.assertIn(row, failures(code, reply), code)

    def test_swapped_letters_fail(self):
        for code, pairs in (("SGRA40-50-12", ("a b", "w s", "x h", "y b", "d1 d2", "d1 h", "t w")), ("SGRB80-120-25", ("a b", "w s", "d1 d2", "d1 h", "x d1", "y b"))):
            for pair in pairs:
                self.assertNotEqual(failures(swapped(code, *pair.split()), built(code)), [], (code, pair))

    def test_another_gib_fails(self):
        for code, other in (("SGRA40-50-12", "SGRB40-50-12"), ("SGRA50-60-15", "SGRA50-60-20"), ("SGRA50-60-15", "SGRA50-60-15-NC"), ("SGRB50-60-15", "SGRB60-60-15"),
                            ("SGRA50-60-15", "SGRA50-60-20-SC15"), ("SGRB80-100-25", "SGRB80-100-25-SC10")):
            self.assertNotEqual(failures(code, built(other)), [], (code, other))
            self.assertNotEqual(failures(other, built(code)), [], (other, code))

    def test_values_without_a_number_are_gaps(self):
        rows = checker.evaluate(GEN.parse("SGRB60-60-20-NC"), *built("SGRB60-60-20-NC")).rows
        gaps = {r[1] for r in rows if r[0] == "GAP"}
        self.assertLessEqual({"lower dowel hole: place along A", "upper dowel hole: place along A", "lower left hole: tap drill bore diameter",
                              "2-R0.2 or less in the groove corners"}, gaps)


if __name__ == "__main__":
    unittest.main()
