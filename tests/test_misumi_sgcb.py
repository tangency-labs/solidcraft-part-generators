"""MISUMI gib covers: the printed values, the two code readers, the recipe and the check."""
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

GEN = next(g for g in registry.generators() if g.id == "misumi.sgcb.gib-cover")
cat, checker = GEN.module("catalogue"), GEN.module("check")

# 2019 US p.737, typed from the page: B -> A, X, Y, N, then d1, d2, h of ZC.
PRINTED = {"40": ("40 50", 7, 28, 4.5, 8, 4.5, 4.5), "50": ("50 60", 10, 36, 5.5, 9.5, 5.5, 5.5),
           "60": ("60 80 100", 10, 46, 5.5, 9.5, 5.5, 5.5), "80": ("80 100 120", 15, 60, 6.5, 11, 6.5, 6.5)}


def built(code):
    return milled.built(rhai_reader, GEN, code)


def failures(part, reply):
    part = GEN.parse(part) if isinstance(part, str) else part
    return [r[1] for r in checker.evaluate(part, *reply[:2]).rows if r[0] is False]


class Codes(unittest.TestCase):
    def same(self, code):
        got = milled.python(GEN, code)
        self.assertEqual(milled.solidcraft(rhai_reader, GEN, code), got, code)
        return got

    def test_the_printed_table(self):
        self.assertEqual({b: (r["A"].replace("|", " "), *(float(r[c]) for c in ("X", "Y", "N", "zc_d1", "zc_d2", "zc_h"))) for b, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual({r["T"] for r in cat.SIZES.values()}, {"5|9|12"})

    def test_codes_txt_reads_the_same(self):
        for code in milled.codes(GEN, True):
            self.assertEqual(self.same(code), (code, None))
        self.assertEqual(len(milled.codes(GEN, True)), 50)
        for code in milled.codes(GEN, False):
            self.assertIsNone(self.same(code)[0], code)

    def test_refusals_say_why(self):
        for code, text in (("SGCB45-50-5", "B 45 mm is not listed"), ("SGCB40-60-5", "listed: 40, 50"), ("SGCB60-80-10", "T 10 mm is not listed for B 60"),
                           ("SGCB40-50-5-ZC", "ZC is not applicable to T 5"), ("SGCB40-50-9-NC", "NC is not printed for SGCB"),
                           ("SGCB40-50-9-ZC-ZC", "ZC-ZC is not printed"), ("SGCB40-509", "did you mean SGCB40-50-9?"),
                           ("SGCB50-60-9ZC", "did you mean SGCB50-60-9-ZC?"), ("SGCB40-050-9", "ordering code"), ("SGCB40-50", "ordering code")):
            self.assertIn(text, self.same(code)[1] or "", code)

    def test_other_spellings(self):
        for code, want in (("sgcb40-50-9-zc", "SGCB40-50-9-ZC"), ("SGCB 40-50-9", "SGCB40-50-9"), ("SGCB40-50.0-9", "SGCB40-50-9")):
            self.assertEqual(self.same(code), (want, None))

    def test_manifest_examples(self):
        for match in tomllib.loads((GEN.dir / "generator.toml").read_text())["declares"]["matches"]:
            pattern = re.compile(match["pattern"], re.I)
            for code in match["examples"] + milled.codes(GEN, True):
                self.assertRegex(code, pattern)
                self.assertEqual(rhai_reader.read(GEN.dir, code), (match["generator"], None))
            for code in match["negative_examples"]:
                self.assertNotRegex(code, pattern)


class Shape(unittest.TestCase):
    def test_files_are_well_formed(self):
        for folder in (GEN.dir / "parametric").iterdir():
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [])

    def test_the_recipe_passes_its_check_for_every_code(self):
        for code in milled.codes(GEN, True):
            self.assertEqual(failures(code, built(code)), [], code)

    def test_counterbores_on_the_back_fail(self):
        for code in ("SGCB40-50-9-ZC", "SGCB80-120-12-ZC"):
            self.assertIn("lower left hole: floor h below the front face", failures(code, milled.mirrored(built(code), 2)))

    def test_swapped_letters_fail(self):
        for code, pairs in (("SGCB40-50-5", (("a", "b"), ("x", "t"), ("x", "y"), ("hole", "t"))), ("SGCB60-100-9-ZC", (("a", "b"), ("x", "t"), ("b", "y")))):
            reply, part = built(code), GEN.parse(code)
            for one, two in pairs:
                wrong = copy.copy(part)
                setattr(wrong, one, getattr(part, two))
                setattr(wrong, two, getattr(part, one))
                self.assertNotEqual(failures(wrong, reply), [], (code, one, two))
        part = copy.copy(GEN.parse("SGCB40-50-9-ZC"))
        part.counterbore = part.counterbore[::-1]
        self.assertNotEqual(failures(part, built("SGCB40-50-9-ZC")), [])

    def test_another_cover_fails(self):
        for code, other in (("SGCB40-50-5", "SGCB40-50-9"), ("SGCB50-60-9", "SGCB60-60-9"), ("SGCB50-60-9", "SGCB50-60-9-ZC"), ("SGCB60-80-12", "SGCB80-80-12")):
            self.assertNotEqual(failures(code, built(other)), [])
            self.assertNotEqual(failures(other, built(code)), [])


if __name__ == "__main__":
    unittest.main()
