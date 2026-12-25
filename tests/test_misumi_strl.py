"""MISUMI oil free slide plates: the printed values, the two code readers, the recipe and the check."""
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

GEN = next(g for g in registry.generators() if g.id == "misumi.strl.slide-plate")
cat, checker = GEN.module("catalogue"), GEN.module("check")

# 2019 US p.733, typed from the page: W -> (L, holes[, X, l1]).
W20 = [(30, 1), (40, 2, 10, 20), (50, 2, 10, 30), (60, 2, 10, 40), (80, 2, 10, 60), (100, 3, 10, 40), (120, 3, 10, 50), (150, 3, 10, 65),
       (200, 4, 10, 60), (250, 5, 13, 56), (300, 5, 14, 68)]
PRINTED = {20: W20, 30: W20,
           40: [(40, 1), (60, 2, 10, 40), (80, 2, 10, 60), (100, 3, 12, 38), (120, 3, 12, 48), (150, 3, 12, 63), (200, 4, 13, 58),
                (250, 5, 13, 56), (300, 5, 14, 68)],
           50: [(50, 1), (60, 2, 10, 40), (80, 2, 10, 60), (100, 3, 13, 37), (120, 3, 13, 47), (150, 3, 13, 62), (200, 4, 13, 58),
                (250, 5, 13, 56), (300, 5, 14, 68)],
           60: [(60, 2, 10, 40), (80, 2, 10, 60), (100, 3, 13, 37), (120, 3, 13, 47), (150, 3, 13, 62), (200, 4, 13, 58), (250, 5, 13, 56),
                (300, 5, 14, 68)],
           80: [(80, 4, 10, 60), (100, 4, 13, 74), (120, 6, 13, 47), (150, 6, 13, 62), (200, 6, 13, 87), (250, 8, 14, 74), (300, 10, 14, 68)]}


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
        got = {}
        for r in cat.LAYOUT.values():
            row = (int(r["L"]), int(r["holes"]), *(int(r[c]) for c in ("X", "l1") if r[c]))
            got.setdefault(int(r["W"]), []).append(row)
            self.assertEqual((r["Y"], r["l2"], int(r["holes"])), ("20", "40", 2 * int(r["columns"])) if r["W"] == "80" else ("", "", int(r["columns"])))
        self.assertEqual(got, PRINTED)

    def test_every_type_and_size(self):
        for typ in cat.TYPES:
            for w, rows in PRINTED.items():
                for length, *_ in rows:
                    offered = typ in ("STRL", "STRLU") or w == 20 and typ == "STRLUP" or typ == "STRLT" and w <= 30 and length <= 60
                    self.assertEqual(self.same(f"{typ}{w}-{length}")[1] is None, offered, (typ, w, length))

    def test_the_holes_fill_the_plate(self):
        for code in milled.codes(GEN, True):
            part = GEN.parse(code)
            self.assertAlmostEqual(part.xs[0] + part.xs[-1], part.l, 9, code)
            self.assertAlmostEqual(part.ys[0] + part.ys[-1], part.w, 9, code)

    def test_every_countersink_is_90_degrees(self):
        for key, r in cat.HOLES.items():
            if cat.TYPES[key.split("-")[0]]["head"] == "countersink":
                self.assertAlmostEqual((float(r["d1"]) - float(r["d"])) / 2, float(r["t"]), 9, key)

    def test_refusals_say_why(self):
        for code, text in (("STRL25-100", "W 25 mm is not listed"), ("STRL20-90", "L 90 mm is not listed for W 20"), ("STRL60-50", "listed: 60, 80"),
                           ("STRLUP30-100", "STRLUP is not offered in W 30"), ("STRLT40-60", "STRLT is not offered in W 40"),
                           ("STRLT20-80", "STRLT is not offered in L 80"), ("STRLU30150", "did you mean STRLU30-150?"), ("STRL20", "ordering code"),
                           ("STRL20-100-5", "ordering code")):
            self.assertIn(text, self.same(code)[1] or "", code)


class Shape(unittest.TestCase):
    def test_files_are_well_formed(self):
        for folder in (GEN.dir / "parametric").iterdir():
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [])

    def test_the_recipe_passes_its_check_for_every_code(self):
        for code in milled.codes(GEN, True):
            self.assertEqual(failures(code, built(code)), [], code)

    def test_a_plate_turned_over_fails(self):
        for code in ("STRL20-100", "STRLU30-30", "STRLT20-60", "STRLU80-300"):
            wrong = failures(code, turned(built(code), 2))
            self.assertIn("R1 lower edge of the face with the screw heads", wrong, code)
            self.assertIn("C1 lower edge of the other face", wrong, code)
            self.assertTrue(any("circles by height" in name for name in wrong), code)

    def test_swapped_letters_fail(self):
        for code in ("STRL30-120", "STRLU40-80", "STRLT20-50"):
            for pair in ("l w", "d d1", "d1 t", "thick t", "xs ys"):
                self.assertNotEqual(failures(swapped(code, *pair.split()), built(code)), [], (code, pair))

    def test_another_plate_fails(self):
        for code, other in (("STRL20-100", "STRLUP20-100"), ("STRLU20-100", "STRLUP20-100"), ("STRLU20-60", "STRLT20-60"), ("STRL50-60", "STRL60-60"),
                            ("STRL40-150", "STRL50-150"), ("STRL20-40", "STRL20-50")):
            self.assertNotEqual(failures(code, built(other)), [], (code, other))
            self.assertNotEqual(failures(other, built(code)), [], (other, code))

    def test_a_missing_hole_fails(self):
        for code, xs, ys in (("STRL20-300", 4, 1), ("STRLU80-300", 5, 1), ("STRLU80-80", 1, 2)):
            part = GEN.parse(code)
            part.xs, part.ys = part.xs[:xs], part.ys[:ys]
            self.assertIn("cylinders on no printed hole axis", failures(part, built(code)), code)


if __name__ == "__main__":
    unittest.main()
