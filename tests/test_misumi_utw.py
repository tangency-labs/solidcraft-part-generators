"""MISUMI oil free slide plates, 5 mm: the printed values, the two code readers, the recipe and the check."""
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

GEN = next(g for g in registry.generators() if g.id == "misumi.utw.slide-plate")
cat, checker = GEN.module("catalogue"), GEN.module("check")

# 2019 US p.735, typed from the page: W -> (L, holes, l); l1 by W.
PRINTED = {28: [(50, 2, 20), (75, 2, 45), (100, 2, 70), (150, 3, 60)],
           38: [(50, 2, 20), (75, 2, 45), (100, 2, 70), (150, 3, 60)],
           48: [(75, 2, 45), (100, 2, 70), (125, 2, 95), (150, 3, 60)],
           75: [(75, 4, 45), (100, 4, 70), (125, 4, 95), (150, 6, 60)],
           100: [(100, 4, 70), (125, 4, 95), (150, 6, 60)]}
ROWS = {75: 45, 100: 70}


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
            got.setdefault(int(r["W"]), []).append((int(r["L"]), int(r["holes"]), int(r["l"])))
            self.assertEqual(r["l1"], str(ROWS.get(int(r["W"]), "")))
        self.assertEqual(got, PRINTED)
        self.assertEqual(milled.codes(GEN, True), [f"UTW{w}-{row[0]}" for w, rows in PRINTED.items() for row in rows])

    def test_the_holes_fill_the_plate(self):
        for code in milled.codes(GEN, True):
            part = GEN.parse(code)
            self.assertEqual((part.xs[0], part.l - part.xs[-1]), (15, 15), code)
            self.assertAlmostEqual(part.ys[0] + part.ys[-1], part.w, 9, code)
            self.assertEqual(part.t, (part.d1 - part.d) / 2)                 # 90 degrees

    def test_refusals_say_why(self):
        for code, text in (("UTW50-100", "W 50 mm is not listed"), ("UTW28-125", "L 125 mm is not listed for W 28"), ("UTW48-50", "listed: 75, 100, 125, 150"),
                           ("UTW75100", "did you mean UTW75-100?"), ("UTW75", "ordering code"), ("UTW75-100-5", "ordering code")):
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
        for code in ("UTW28-50", "UTW100-150"):
            wrong = failures(code, turned(built(code), 2))
            self.assertIn("R1 lower edge of the face with the screw heads", wrong, code)
            self.assertIn("C0.5 lower edge of the other face", wrong, code)
            self.assertTrue(any("circles by height" in name for name in wrong), code)

    def test_swapped_letters_fail(self):
        for code in ("UTW28-50", "UTW75-150"):
            for pair in ("l w", "d d1", "d1 t", "thick t", "xs ys"):
                self.assertNotEqual(failures(swapped(code, *pair.split()), built(code)), [], (code, pair))

    def test_another_plate_fails(self):
        for code, other in (("UTW28-50", "UTW38-50"), ("UTW48-100", "UTW48-125"), ("UTW75-100", "UTW100-100"), ("UTW75-75", "UTW48-75")):
            self.assertNotEqual(failures(code, built(other)), [], (code, other))
            self.assertNotEqual(failures(other, built(code)), [], (other, code))

    def test_a_missing_hole_fails(self):
        for code, xs, ys in (("UTW28-150", 2, 1), ("UTW75-150", 3, 1)):
            part = GEN.parse(code)
            part.xs, part.ys = part.xs[:xs], part.ys[:ys]
            self.assertIn("cylinders on no printed hole axis", failures(part, built(code)), code)


if __name__ == "__main__":
    unittest.main()
