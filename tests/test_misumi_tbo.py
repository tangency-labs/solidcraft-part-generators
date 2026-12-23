"""MISUMI open end and long timing belts: the printed values, the two code readers, the recipe and the check."""
import copy
import json
import re
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == "misumi.tbo.timing-belt")
cat, checker = GEN.module("catalogue"), GEN.module("check")
READERS = rhai_reader.readers(GEN.dir)

# 2019 US p.1445 (open end) and p.1444 (long), typed from the page: belt type -> pitch, H (rubber), H (polyurethane), h, i, teeth.
OPEN = {"XL": (5.08, 2.25, 2.25, 1.25, 1.0, 30, 3937), "L": (9.525, 3.5, 3.5, 1.9, 1.6, 30, 2099), "H": (12.7, 4.3, 4.3, 2.3, 2.0, 45, 1574),
        "S3M": (3, 2.10, 2.00, 1.14, .96, 40, 6666), "S5M": (5, 3.61, 3.20, 1.91, 1.70, 50, 4000), "S8M": (8, 5.30, 5.00, 3.05, 2.25, 60, 2500),
        "P5M": (5, 3.6, 3.6, 1.81, None, 50, 4000), "P8M": (8, 5.5, 5.5, 2.9, None, 60, 2500), "T5": (5, 2.2, 2.2, 1.2, 1.0, 40, 4000),
        "T10": (10, 4.5, 4.5, 2.5, 2.0, 40, 2000), "AT5": (5, 2.7, 2.7, 1.2, 1.5, 40, 4000), "AT10": (10, 4.5, 4.5, 2.5, 2.0, 40, 2000)}
LONG = {"L": (9.525, 3.6, 1.91, 1.69, 74, 1049), "H": (12.7, 4.36, 2.29, 2.07, 56, 787), "S5M": (5, 3.31, 1.81, 1.5, 140, 2000),
        "S8M": (8, 5.3, 2.95, 2.35, 88, 1250), "T5": (5, 2.2, 1.2, 1.0, 140, 2000), "T10": (10, 4.5, 2.5, 2.0, 70, 1000),
        "AT5": (5, 2.7, 1.2, 1.5, 140, 2000), "AT10": (10, 4.5, 2.5, 2.0, 70, 1000)}
# belt type and width code: mm, then R = a rubber tension, U = a polyurethane tension, G = listed as a long belt
WIDTHS = """XL025 6.4 U, XL037 9.5 RU, XL050 12.7 RU, L050 12.7 RUG, L075 19.1 RUG, L100 25.4 UG, L150 38.1 G,
H075 19.1 UG, H100 25.4 UG, H150 38.1 UG, H200 50.8 UG, S3M060 6 U, S3M100 10 U, S3M150 15 U, S5M100 10 RUG, S5M150 15 RUG,
S5M250 25 UG, S8M150 15 UG, S8M250 25 RUG, S8M300 30 UG, S8M400 40 UG, P5M100 10 R, P5M150 15 R, P5M250 25 R, P8M150 15 R,
P8M250 25 R, T5100 10 UG, T5150 15 UG, T5200 20 UG, T5250 25 UG, T10150 15 UG, T10200 20 UG, T10250 25 UG, T10300 30 UG,
T10400 40 UG, T10500 50 UG, AT5100 10 UG, AT5150 15 UG, AT10150 15 UG, AT10200 20 UG, AT10250 25 UG"""


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]["properties"]["part_number"], None


def built(code):
    """The box SolidCraft measures, made from the recipe's profile and extrusion with the row and parameters the reader gives."""
    reply = READERS["tbo"].parse(code)[0]
    commands = json.loads((GEN.dir / "parametric/tbo/tbo.recipe.json").read_text())["commands"]
    of = lambda name: [c["params"] for c in commands if c["command"] == name]
    values = {p["name"]: p["expression"] for p in of("parameters.add")}
    row = next(p for p in of("config.row") if p["name"] == reply["configuration"])["values"]
    values.update({k.removeprefix("param:"): v for k, v in row.items()})
    values.update(reply["parameters"])
    at = lambda v: float(values.get(v, v))
    points = [(at(x), at(y)) for x, y in of("sketch.line")[0]["points"]]
    lo = [min(p[0] for p in points), min(p[1] for p in points), 0.0]
    hi = [max(p[0] for p in points), max(p[1] for p in points), at(of("solid.extrude")[0]["distance"])]
    return {"bodies": [{"closed": True, "bbox": {"min": lo, "max": hi}}]}


def failures(part, shape):
    part = GEN.parse(part) if isinstance(part, str) else part
    return [r[1] for r in checker.evaluate(part, shape).rows if r[0] is False]


def good():
    return [line for line in (GEN.dir / "codes.txt").read_text().splitlines() if line and line[0] not in "#!"]


class Printed(unittest.TestCase):
    def test_profiles_and_teeth(self):
        rows = cat.PROFILES
        self.assertEqual(sorted(rows), sorted([f"open-{b}" for b in OPEN] + [f"long-{b}" for b in LONG]))
        for belt, (pitch, H, H_pu, h, i, low, high) in OPEN.items():
            r = rows[f"open-{belt}"]
            self.assertEqual((float(r["pitch"]), float(r["H"]), float(r["H_pu"] or r["H"]), float(r["h"]), float(r["i"]) if r["i"] else None,
                              int(r["teeth_min"]), int(r["teeth_max"])), (pitch, H, H_pu, h, i, low, high), belt)
        for belt, want in LONG.items():
            r = rows[f"long-{belt}"]
            self.assertEqual((float(r["pitch"]), float(r["H"]), float(r["h"]), float(r["i"]), int(r["teeth_min"]), int(r["teeth_max"])), want, belt)

    def test_h_and_i_add_up_to_the_thickness(self):
        for key, r in cat.PROFILES.items():
            for suffix in ("", "_pu"):
                if r["H" + suffix] and r["i" + suffix]:
                    self.assertAlmostEqual(float(r["h" + suffix]) + float(r["i" + suffix]), float(r["H" + suffix]), 6, key)

    def test_widths(self):
        want = {}
        for item in WIDTHS.replace("\n", " ").split(","):
            key, mm, marks = item.split()
            want[key] = (float(mm), "R" in marks, "U" in marks, "G" in marks)
        got = {k: (float(r["width_mm"]), r["rubber"] == "yes", r["polyurethane"] == "yes", r["long"] == "yes") for k, r in cat.WIDTHS.items()}
        self.assertEqual(got, want)

    def test_lined_belt_types(self):
        self.assertEqual({k: v["belts"] for k, v in cat.TYPES.items() if v["series"] == "long"},
                         {"LTBJ": "L|H|S5M|S8M|T5|T10|AT5|AT10", "LTBN": "L|H|T10", "LTBR": "T5|T10"})


class Readers(unittest.TestCase):
    def test_every_type_belt_width_and_both_ends_of_the_teeth_range(self):
        for maker, kind in cat.TYPES.items():
            for belt in kind["belts"].split("|"):
                row = cat.PROFILES[f"{kind['series']}-{belt}"]
                for width in cat.widths_of(belt, kind["column"]):
                    for teeth in (row["teeth_min"], row["teeth_max"]):
                        code = f"{maker}-{belt}{width}-{teeth}"
                        self.assertEqual(python(code), (code, None), code)
                        self.assertEqual(solidcraft(code), (code, None), code)
                    for teeth in (int(row["teeth_min"]) - 1, int(row["teeth_max"]) + 1):
                        code = f"{maker}-{belt}{width}-{teeth}"
                        self.assertIn("teeth", python(code)[1], code)
                        self.assertEqual(python(code), solidcraft(code), code)

    def test_codes_txt(self):
        for line in (GEN.dir / "codes.txt").read_text().splitlines():
            code = line.lstrip("!").split("#")[0].strip()
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertEqual(python(code)[0] is None, line.startswith("!"), code)

    def test_refusals_say_why(self):
        for code, text in (("TBOG-H100-100", "no rubber tension for"), ("TBOG-XL025-100", "no rubber tension for"),
                           ("HTBOG-S3M060-100", "no rubber tension for"), ("TBO-S3M060-100", "did you mean HTBO-S3M060-100?"),
                           ("HTBO-XL050-100", "did you mean TBO-XL050-100?"), ("TBOG-T5100-100", "TBOG is not offered for T5"),
                           ("LTBN-T5100-200", "LTBN is not offered for T5"), ("LTBR-H200-300", "LTBR is not offered for H"),
                           ("TBO-L150-100", "L has no width 150"), ("TBO-H100-44", "takes 45 to 1574 teeth"),
                           ("LTBJ-H100-788", "takes 56 to 787 teeth"), ("TBOH100-1100", "did you mean TBO-H100-1100?"),
                           ("LTBJ-AT5150800", "did you mean LTBJ-AT5150-800?"), ("TBO H100-1100", "did you mean TBO-H100-1100?"),
                           ("TBO-H100", "ordering code"), ("TBO-H100-0100", "ordering code")):
            self.assertIsNone(python(code)[0], code)
            self.assertIn(text, python(code)[1], code)
            self.assertEqual(python(code), solidcraft(code), code)

    def test_the_dash_and_the_contradicting_example_are_named(self):
        for code, text in (("TBOG-H100-100", "it prints a rubber unit mass for H"), ("HTBOG-S5M250-100", "the page prints no rubber tension"),
                           ("LTBR-H200-300", "part number example LTBR-H200-300 on that page disagrees")):
            self.assertIn(text, python(code)[1], code)
            self.assertEqual(python(code), solidcraft(code), code)
        self.assertNotIn("unit mass", python("TBOG-L100-100")[1])

    def test_overall_length_and_thickness(self):
        for code, length, height in (("TBO-H100-1100", 13970.0, 4.3), ("HTBOG-S5M100-500", 2500.0, 3.61), ("HTBO-S5M100-500", 2500.0, 3.2),
                                     ("LTBJ-S5M100-500", 2500.0, 3.31), ("TBO-L075-100", 952.5, 3.5), ("LTBJ-L075-100", 952.5, 3.6)):
            reply = READERS["tbo"].parse(code)[0]
            part = GEN.parse(code)
            self.assertEqual((part.length, part.H), (length, height), code)
            self.assertAlmostEqual(reply["parameters"]["belt_len"], length, 6, code)
            self.assertEqual(reply["parameters"]["belt_h"], height, code)

    def test_manifest_examples(self):
        for match in tomllib.loads((GEN.dir / "generator.toml").read_text())["declares"]["matches"]:
            for code in match["examples"]:
                self.assertRegex(code, re.compile(match["pattern"], re.I))
                self.assertEqual(rhai_reader.read(GEN.dir, code), (match["generator"], None), code)
            for code in match["negative_examples"]:
                self.assertNotRegex(code, re.compile(match["pattern"], re.I))


class Shape(unittest.TestCase):
    def test_the_recipe_is_well_formed(self):
        folder = GEN.dir / "parametric/tbo"
        self.assertEqual(recipe_static.check(folder), [])
        self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [])

    def test_the_recipe_passes_its_check(self):
        for code in good():
            self.assertEqual(failures(code, built(code)), [], code)

    def test_swapped_letters_and_the_mirror_image_fail(self):
        code = "TBO-H100-100"
        shape, part = built(code), GEN.parse(code)
        wrong = copy.copy(part)
        wrong.H, wrong.width = part.width, part.H
        self.assertNotEqual(failures(wrong, shape), [])
        for one in ("H", "width", "pitch"):
            wrong = copy.copy(part)
            setattr(wrong, one, getattr(part, one) * 1.1)
            self.assertNotEqual(failures(wrong, shape), [], one)
        for axis in range(3):
            turned = copy.deepcopy(shape)
            box = turned["bodies"][0]["bbox"]
            box["min"][axis], box["max"][axis] = -box["max"][axis], -box["min"][axis]
            self.assertNotEqual(failures(part, turned), [], axis)


if __name__ == "__main__":
    unittest.main()
