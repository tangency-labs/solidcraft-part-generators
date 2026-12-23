"""MISUMI TBN and TUN timing belts: the printed dots and lengths, the two code readers, the recipe and the check."""
import collections
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == "misumi.tbn.timing-belt")
cat, checker = GEN.module("catalogue"), GEN.module("check")
READERS = rhai_reader.readers(GEN.dir)

# 2019 US p.1435, table Type L, read from the page: belt number, teeth, TBN 050/075/100 (one mark), TBN 150, TUN 050/075/100 (one mark).
L_TABLE = """109 29 y n n, 124 33 y n y, 135 36 y y n, 150 40 y y y, 165 44 y n y, 187 50 y n y, 210 56 y y y, 225 60 y y y,
240 64 y y y, 255 68 y y y, 270 72 y y y, 277 74 y y n, 285 76 y n y, 300 80 y y y, 320 85 y y y, 322 86 y y y, 334 89 y n n,
337 90 y n n, 345 92 y y y, 360 96 y y n, 367 98 y y y, 375 100 y y n, 382 102 y y n, 390 104 y y y, 394 105 y y n, 420 112 y y y,
427 114 y y n, 450 120 y y y, 480 128 y y y, 510 136 y y y, 525 140 y n n, 540 144 y n y, 548 146 y n n, 581 155 y n n,
600 160 y n y, 630 168 y y n, 653 174 y y n, 660 176 y n n, 697 186 y n n, 731 195 y y n"""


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
    design, _ = rhai_reader.read(GEN.dir, code)
    reply = READERS[design].parse(code)[0]
    commands = json.loads((GEN.dir / f"parametric/{design}/{design}.recipe.json").read_text())["commands"]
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


def accepted():
    for key, row in cat.BELTS.items():
        for maker in ("TBN", "TUN"):
            for width in cat.widths_of(row, maker):
                if cat.offered(maker, int(row["belt_no"]), row["family"], width):
                    yield f"{maker}{key}-{width}"


class Printed(unittest.TestCase):
    def test_how_many_of_each(self):
        self.assertEqual(collections.Counter(r["family"] for r in cat.BELTS.values()), {"MXL": 164, "XL": 99, "L": 40, "H": 56})
        dots = collections.Counter((r["family"], maker, w) for r in cat.BELTS.values() for maker in ("TBN", "TUN") for w in cat.widths_of(r, maker))
        self.assertEqual(sum(dots.values()), 1734)
        self.assertEqual(len(list(accepted())), 1635)
        self.assertEqual((dots["MXL", "TBN", "050"], dots["MXL", "TUN", "037"], dots["XL", "TUN", "031"], dots["L", "TBN", "150"],
                          dots["H", "TBN", "200"]), (98, 68, 56, 26, 45))

    def test_the_l_table(self):
        rows = [line.split() for line in L_TABLE.replace("\n", " ").split(",")]
        self.assertEqual(len(rows), 40)
        for number, teeth, narrow, wide, tun in rows:
            row = cat.BELTS[number + "L"]
            want = (["050", "075", "100"] if narrow == "y" else []) + (["150"] if wide == "y" else [])
            self.assertEqual((row["teeth"], cat.widths_of(row, "TBN"), cat.widths_of(row, "TUN")),
                             (teeth, want, ["050", "075", "100"] if tun == "y" else []), number)

    def test_cells_read_from_the_page(self):
        for belt, tbn, tun in (("45MXL", "019|025|037", "none"), ("77MXL", "019|025|037", "025|037"), ("78MXL", "019|025|037", "025"),
                               ("79MXL", "019|025|037", "none"), ("89MXL", "none", "025"), ("90MXL", "019|025|037|050", "025"),
                               ("400MXL", "019|025|037|050", "none"), ("194XL", "019|025|037", "none"),
                               ("564XL", "019|025|037|050", "none"), ("630XL", "019|025|037|050", "none")):
            self.assertEqual((cat.BELTS[belt]["tbn"], cat.BELTS[belt]["tun"]), (tbn, tun), belt)

    def test_length_is_teeth_times_pitch(self):
        wrong = [k for k, r in cat.BELTS.items()
                 if abs(int(r["teeth"]) * float(cat.TYPES["TBN-" + r["family"]]["pitch"]) - float(r["length"])) > .0101]
        self.assertEqual(wrong, ["487MXL", "240H"])


class Readers(unittest.TestCase):
    def test_every_offered_code_in_python(self):
        for code in accepted():
            self.assertEqual(python(code), (code, None), code)

    def test_both_readers_agree_on_a_sample_and_codes_txt(self):
        for code in list(accepted())[::29]:
            self.assertEqual(solidcraft(code), (code, None), code)
        for line in (GEN.dir / "codes.txt").read_text().splitlines():
            code = line.lstrip("!").split("#")[0].strip()
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertEqual(python(code)[0] is None, line.startswith("!"), code)

    def test_refusals_say_why(self):
        for code, text in (("TUN225H-075", "not offered for H"), ("TUN210L-150", "TUN L has no width 150"),
                           ("TBN210L-025", "has no width 025"), ("TBN46MXL-025", "TBN45MXL-025, TBN48MXL-025"),
                           ("TBN194XL-050", "a dot and a dash"), ("TBN60XL-019", "no width in mm"), ("TBN61XL-019", "no width in mm"),
                           ("TBN2000XL-025", "nearest offered: TBN860XL-025"),
                           ("TUN400MXL-025", "no dot"), ("TUN564XL-031", "widths printed for it: none"),
                           ("TBN109L-150", "nearest offered: TBN135L-150"), ("TBN45MXL-050", "TBN90MXL-050"),
                           ("TBN210MXL025", "did you mean TBN210MXL-025?"), ("TBN210MXL-25", "has no width 25"),
                           ("TBN210-025", "ordering code"), ("TBN0210MXL-025", "ordering code")):
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertIsNone(python(code)[0], code)
            self.assertIn(text, python(code)[1], code)

    def test_two_lengths_are_teeth_times_pitch(self):
        for code, length, printed in (("TBN487MXL-025", 989.584, 989.56), ("TBN240H-100", 609.6, 609.50)):
            self.assertEqual((python(code), solidcraft(code)), ((code, None), (code, None)), code)
            part = GEN.parse(code)
            self.assertEqual((part.length, part.printed), (length, printed), code)
            reply = READERS["tbn-tun"].parse(code)[0]
            self.assertEqual(reply["parameters"]["belt_len"], length, code)
            self.assertIn(f"{printed:.2f}", reply["properties"]["description"], code)
            self.assertEqual(failures(code, built(code)), [], code)
            short = built(code)
            short["bodies"][0]["bbox"]["max"][0] = printed
            self.assertIn("L belt circumference length (X)", failures(code, short), code)

    def test_the_page_examples_and_one_separator(self):
        for code in ("TBN210MXL-025", "TUN210L-050", "tbn 210mxl-025"):
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertIsNotNone(python(code)[0], code)

    def test_manifest_examples(self):
        import re, tomllib
        for match in tomllib.loads((GEN.dir / "generator.toml").read_text())["declares"]["matches"]:
            for code in match["examples"]:
                self.assertRegex(code, re.compile(match["pattern"], re.I))
                self.assertEqual(rhai_reader.read(GEN.dir, code), (match["generator"], None), code)
            for code in match["negative_examples"]:
                self.assertNotRegex(code, re.compile(match["pattern"], re.I))


class Shape(unittest.TestCase):
    def test_the_recipe_is_well_formed(self):
        folder = GEN.dir / "parametric/tbn-tun"
        self.assertEqual(recipe_static.check(folder), [])
        self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [])

    def test_the_recipe_passes_its_check(self):
        for line in (GEN.dir / "codes.txt").read_text().splitlines():
            if line and line[0] not in "#!":
                self.assertEqual(failures(line, built(line)), [], line)

    def test_swapped_letters_and_the_mirror_image_fail(self):
        shape, part = built("TUN77MXL-037"), GEN.parse("TUN77MXL-037")
        for one, two in (("H", "width"), ("H", "length"), ("width", "length")):
            wrong = copy.copy(part)
            setattr(wrong, one, getattr(part, two))
            setattr(wrong, two, getattr(part, one))
            self.assertNotEqual(failures(wrong, shape), [], (one, two))
        for axis in range(3):
            turned = copy.deepcopy(shape)
            box = turned["bodies"][0]["bbox"]
            box["min"][axis], box["max"][axis] = -box["max"][axis], -box["min"][axis]
            self.assertNotEqual(failures(part, turned), [], axis)

    def test_rubber_thickness_on_polyurethane_fails(self):
        wrong = copy.copy(GEN.parse("TUN77MXL-037"))
        wrong.H = 1.11
        self.assertIn("H total thickness (Y)", failures(wrong, built("TUN77MXL-037")))


if __name__ == "__main__":
    unittest.main()
