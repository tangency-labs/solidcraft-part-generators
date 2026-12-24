"""MISUMI multi-layer slide plates: the printed values, the two code readers, the recipe and the check."""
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

GEN = next(g for g in registry.generators() if g.id == "misumi.grfz.slide-plate")
cat, checker = GEN.module("catalogue"), GEN.module("check")

# 2019 US p.736, typed from the page.
HOLES = {"N3": (3.5, 0, 0), "N4": (4.5, 0, 0), "N5": (5.5, 0, 0), "N6": (6.5, 0, 0), "N8": (9, 0, 0), "P3": (3.5, 7.5, 2)}
TYPES = {"GRFZ2H": (2, 1, 9, 491, 5, 95), "GRFZ4H": (2, 2, 9, 491, 9, 90), "GRFZ6H": (3, 2, 9, 245, 9, 90)}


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
        matches = tomllib.loads((GEN.dir / "generator.toml").read_text())["declares"]["matches"]
        for code in milled.codes(GEN, True):
            self.assertEqual(sum(bool(re.search(m["pattern"], code, re.I)) for m in matches), 1, code)
        for match in matches:
            pattern = re.compile(match["pattern"], re.I)
            for code in match["examples"]:
                self.assertRegex(code, pattern)
                self.assertEqual(rhai_reader.read(GEN.dir, code), (match["generator"], None))
            for code in match["negative_examples"]:
                self.assertNotRegex(code, pattern)

    def test_the_printed_table(self):
        self.assertEqual({k: tuple(float(r[c] or 0) for c in ("d", "d1", "h")) for k, r in cat.HOLES.items()}, HOLES)
        self.assertEqual({k: tuple(int(r[c]) for c in ("columns", "rows", "X_min", "X_max", "Y_min", "Y_max")) for k, r in cat.TYPES.items() if k != "GRFZ"}, TYPES)
        self.assertEqual({k: tuple(int(r[c]) for c in ("A_min", "A_max", "B_min", "B_max")) for k, r in cat.THICK.items()}, {"1": (40, 500, 40, 80), "2.5": (40, 500, 40, 100)})

    def test_the_position_rules(self):
        """Every whole X and Y of a few plates, against the two notes of the page written out."""
        for typ, a, b, screw in (("GRFZ2H", 60, 40, "N8"), ("GRFZ4H", 70, 50, "P3"), ("GRFZ6H", 90, 60, "N5"), ("GRFZ6H", 80, 40, "N4")):
            head = HOLES[screw][1] or HOLES[screw][0]
            columns, rows, low_x, high_x, low_y, high_y = TYPES[typ]
            most_x = a / 2 - head / 2 - 2.5 if columns == 3 else a - head - 5
            least_y, most_y = (head / 2 + 2.5, b - head / 2 - 2.5) if rows == 1 else (head + 5, b - head - 5)
            mid_x, mid_y = int(head) + 10, int((least_y + most_y) / 2)
            for x, y in [(v, mid_y) for v in range(1, a)] + [(mid_x, v) for v in range(1, b)]:
                right = head + 5 <= x <= most_x and low_x <= x <= high_x and least_y <= y <= most_y and low_y <= y <= high_y
                self.assertEqual(cat.problem(typ, f"{a}-{b}-2.5-X{x}-Y{y}-{screw}") == "", right, (typ, a, b, x, y, screw))

    def test_refusals_say_why(self):
        for code, text in (("GRFZ-39-39-1", "A must be 40 to 500 mm"), ("GRFZ-150-81-1", "B must be 40 to 80 mm in 1 mm steps for T 1"),
                           ("GRFZ-150-101-2.5", "B must be 40 to 100 mm"), ("GRFZ-50-60-1", "A must be B or more"), ("GRFZ-150-50-2", "listed: 1, 2.5"),
                           ("GRFZ-150.5-50-1", "in 1 mm steps"), ("GRFZ2H-100-50-1-X80-Y25-P3", "P3 is not listed for T 1"),
                           ("GRFZ2H-100-50-2.5-X80-Y25-P5", "P5 is not listed for T 2.5"), ("GRFZ2H-100-50-1-X90-Y25-N5", "X must be 10.5 to 89.5 mm"),
                           ("GRFZ2H-100-50-1-X80-Y5-N5", "Y must be 5.25 to 44.75 mm"), ("GRFZ4H-100-50-1-X80-Y40-N5", "Y must be 10.5 to 39.5 mm"),
                           ("GRFZ6H-150-80-1-X70-Y50-N5", "X must be 10.5 to 69.75 mm"), ("GRFZ6H-500-100-2.5-X246-Y50-N3", "X must be 9 to 245 mm"),
                           ("GRFZ2H-100-50-1", "ordering code"), ("GRFZ-100-50-1-X80-Y25-N5", "ordering code"),
                           ("GRFZ2H-100-50-1-X80Y25-N5", "did you mean GRFZ2H-100-50-1-X80-Y25-N5?")):
            self.assertIn(text, self.same(code)[1] or "", code)

    def test_the_thickness_is_drawn_inside_its_limits(self):
        for code, thick in (("GRFZ-150-50-1", .92), ("GRFZ-150-50-2.5", 2.42)):
            design = rhai_reader.read(GEN.dir, code)[0]
            self.assertAlmostEqual(rhai_reader.readers(GEN.dir)[design].parse(code)[0]["parameters"]["thick"], thick, 9, code)


class Shape(unittest.TestCase):
    def test_files_are_well_formed(self):
        for folder in (GEN.dir / "parametric").iterdir():
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [])

    def test_the_recipe_passes_its_check_for_every_code(self):
        for code in milled.codes(GEN, True):
            self.assertEqual(failures(code, built(code)), [], code)

    def test_a_turned_plate_fails(self):
        self.assertNotEqual(failures("GRFZ2H-120-60-1-X100-Y20-N4", turned(built("GRFZ2H-120-60-1-X100-Y20-N4"), 1)), [])
        for code in ("GRFZ2H-100-50-2.5-X80-Y25-P3", "GRFZ6H-150-80-2.5-X60-Y50-P3"):
            self.assertIn("hole 1 of row 1: circles by height, any countersink in the front face", failures(code, turned(built(code), 2)), code)

    def test_swapped_letters_fail(self):
        for code in ("GRFZ-150-50-1", "GRFZ4H-150-80-2.5-X120-Y67-P3"):
            self.assertNotEqual(failures(swapped(code, "a", "b"), built(code)), [], code)
            self.assertNotEqual(failures(swapped(code, "b", "t"), built(code)), [], code)
        for pair in ("d d1", "d1 h", "d h", "xs ys"):
            self.assertNotEqual(failures(swapped("GRFZ4H-150-80-2.5-X120-Y67-P3", *pair.split()), built("GRFZ4H-150-80-2.5-X120-Y67-P3")), [], pair)

    def test_another_plate_fails(self):
        for code, other in (("GRFZ-150-50-1", "GRFZ-150-50-2.5"), ("GRFZ-100-50-1", "GRFZ2H-100-50-1-X80-Y25-N5"),
                            ("GRFZ2H-100-50-1-X80-Y25-N5", "GRFZ2H-100-50-1-X80-Y26-N5"), ("GRFZ2H-100-50-2.5-X80-Y25-N3", "GRFZ2H-100-50-2.5-X80-Y25-P3"),
                            ("GRFZ4H-150-80-1-X50-Y50-N5", "GRFZ6H-150-80-1-X50-Y50-N5")):
            self.assertNotEqual(failures(code, built(other)), [], (code, other))
            self.assertNotEqual(failures(other, built(code)), [], (other, code))


if __name__ == "__main__":
    unittest.main()
