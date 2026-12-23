"""MISUMI D cut compact collars: the printed values, the two code readers, the recipe rows and the check."""
import copy
import json
import math
from pathlib import Path
import re
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == "misumi.sdsj.d-cut-collar")
cat, checker = GEN.module("catalogue"), GEN.module("check")
READERS = rhai_reader.readers(GEN.dir)
TYPES = ("SDSJ", "PSDSJ", "SSCDSJ", "SDNJ", "PSDNJ", "SSCDNJ")

# 2019 US p.360, typed from the page: D, B, D1, M, d, R, H, M1, P, h, W, X, Y, Z
PRINTED = """
10 8 30 M3 3.4 3    12   M3 8  5   1.5 9    5 8-10
12 8 30 M3 3.4 3    12   M3 8  5   1.5 10   5 9-10
15 8 30 M3 3.4 3    12   M3 10 5   1.5 11   3 11
16 8 30 M3 3.4 3    12   M3 10 4.8 1.5 11.5 3 11
20 8 35 M3 3.4 3    15   M3 10 5   1.5 13   5 13
25 10 42 M4 4.5 3.75 18.5 M4 12 6  1.5 16.5 5 16.5
30 12 50 M5 5.5 4.5 22   M4 12 6   1.5 20   6 20
"""
COLUMNS = "D B D1 M d R H M1 P h W X Y Z".split()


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


def built(code, move=None):
    """What SolidCraft measures, worked out from the recipe's own features with the row and parameters the reader gives.
    `move` changes one row value first, to stand for a design that is wrong there."""
    design, _ = rhai_reader.read(GEN.dir, code)
    reply = READERS[design].parse(code)[0]
    commands = json.loads((GEN.dir / f"parametric/{design}/{design}.recipe.json").read_text())["commands"]
    of = lambda name: [c["params"] for c in commands if c["command"] == name]
    values = {p["name"]: p["expression"] for p in of("parameters.add")}
    row = next(p for p in of("config.row") if p["name"] == reply["configuration"])["values"]
    values.update({k.removeprefix("param:"): v for k, v in row.items() if k.startswith("param:")})
    numbers = {k: float(v) for k, v in values.items() if k not in ("part_type", "size_code")}
    numbers.update(move or {})
    at = lambda v: eval(v, {"__builtins__": {}}, numbers) if isinstance(v, str) else float(v)
    on = lambda name: not row.get("suppress:" + name, False)
    solids = {p["name"]: p for c in ("solid.cylinder", "solid.box", "solid.cone") for p in of(c)}
    outer, width, flat = numbers["outer_d"] / 2, numbers["width"], numbers["flat_h"]
    slit_name = "SeparateHalves" if design == "split-collar" else "ClampingSlit"
    slit = solids[slit_name]
    x0, x1 = at(slit["corner"][0]), at(slit["corner"][0]) + at(slit["length"])
    y0, y1 = at(slit["corner"][1]), at(slit["corner"][1]) + at(slit["width"])
    at_slit = math.sqrt(outer * outer - y1 * y1)
    box = lambda lo_y, hi_y, right: {"closed": True, "bbox": {"min": [-at_slit, lo_y, 0.0], "max": [right, hi_y, width]}}
    bodies = [box(y1, flat, at_slit), box(-outer, y0, at_slit)] if x1 >= outer else [box(-outer, flat, outer)]
    plane = lambda axis, x, y, z: {"plane_normal": [float(i == axis) for i in range(3)], "centroid": [x, y, z]}
    faces = [plane(1, 0, at(solids["DFlat"]["corner"][1]), width / 2),
             plane(1, -outer / 2, y1, width / 2), plane(1, -outer / 2, y0, width / 2),
             plane(1, min(x1, outer) * .9, y1, width / 2), plane(1, min(x1, outer) * .9, y0, width / 2)]
    if x1 < outer:
        faces.append(plane(0, x1, 0, width / 2))
    for name, p in solids.items():
        if "diameter" in p and "top_diameter" not in p and on(name) and name != "CollarBlank":
            axis = "XYZ".index(p["axis"])
            origin = [at(v) for v in p["base"]]
            faces.append({"cylinder": {"radius": at(p["diameter"]) / 2, "origin": origin,
                                       "axis": [float(i == axis) for i in range(3)]}})
            if name.startswith("ScrewSeat") and not name.startswith("ScrewSeatOpening"):
                faces.append(plane(1, origin[0], origin[1] + at(p["height"]), origin[2]))
        if name.startswith("ScrewSeatOpening"):
            z = at(p["corner"][2])
            x = at(p["corner"][0]) + at(p["length"]) / 2
            deep = at(p["corner"][1]) + at(p["width"]) / 2
            faces += [plane(2, x, deep, z), plane(2, x, deep, z + at(p["height"]))]
    threads = []
    for p in of("solid.thread"):
        if not on(p["name"]):
            continue
        hole = p["name"].replace("Tap", "TopHole" if p["extent"] == "length" else "Hole")
        hole = re.sub(r"x[0-9.]+(?=[LR]$)", "", hole)
        assert on(hole), (p["name"], hole)
        x = at(solids[hole]["base"][0])
        assert abs(float(solids[hole]["diameter"]) / 2 - cat.DRILLS[p["designation"]] / 2) < 1e-9
        length = p.get("length", at(solids[hole]["height"]))
        top = flat if p["extent"] == "length" else at(solids[hole]["height"]) - 1
        threads.append({"designation": p["designation"], "axis": [0.0, -1.0, 0.0], "axis_point": [x, top, width / 2],
                        "start": 0.0, "end": length if p["extent"] == "length" else top})
    bore, c = numbers["bore_d"] / 2, numbers["edge_c"]
    ring = lambda r, z: {"start": [r, 0, z], "mid": [0, r, z], "end": [-r, 0, z]}
    edges = [ring(r, z) for z, inward in ((0.0, c), (width, width - c))
             for r, z in ((outer - c, z), (outer, inward), (bore + c, z), (bore, inward))]
    return bodies, faces, edges, threads


def mirrored(axis, shape):
    bodies, faces, edges, threads = copy.deepcopy(shape)
    for body in bodies:
        box = body["bbox"]
        box["min"][axis], box["max"][axis] = -box["max"][axis], -box["min"][axis]
    for face in faces:
        point = face["centroid"] if "centroid" in face else face["cylinder"]["origin"]
        point[axis] = -point[axis]
    for thread in threads:
        thread["axis_point"][axis] = -thread["axis_point"][axis]
        thread["axis"][axis] = -thread["axis"][axis]
    return bodies, faces, edges, threads


def failures(code, shape, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *shape).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_the_size_table(self):
        want = [line.split() for line in PRINTED.strip().splitlines()]
        got = [[cat.SIZES[line[0]][c] for c in COLUMNS] for line in want]
        self.assertEqual(got, want)
        self.assertEqual(list(cat.SIZES), [line[0] for line in want])

    def test_drawing_notes(self):
        self.assertEqual([cat.chamfer_of(d) for d in (10, 25, 30)], [0.5, 0.5, 1])
        self.assertAlmostEqual(GEN.parse("SDSJ10-8").bore, 10.03)
        self.assertEqual((GEN.parse("SDSJ10-8").z, GEN.parse("SDSJ12-8").z, GEN.parse("SDNJ10-8").z), (8, 9, 0))

    def test_types(self):
        finish = {"SDSJ": "black oxide", "SDNJ": "black oxide", "PSDSJ": "electroless nickel plating",
                  "PSDNJ": "electroless nickel plating", "SSCDSJ": "none", "SSCDNJ": "none"}
        self.assertEqual({k: r["surface"] for k, r in cat.TYPES.items()}, finish)
        self.assertEqual({k: r["material"].split()[0] for k, r in cat.TYPES.items()},
                         {k: "304" if k.startswith("SSC") else "1045" for k in TYPES})


class Readers(unittest.TestCase):
    def test_every_d_and_b(self):
        for typ in TYPES:
            for line in PRINTED.strip().splitlines():
                d, b = line.split()[:2]
                for width in ("8", "10", "12"):
                    code = f"{typ}{d}-{width}"
                    self.assertEqual(python(code)[0], code if width == b else None, code)
                    self.assertEqual(python(code), solidcraft(code), code)

    def test_refusals_say_the_same(self):
        for code, text in (("SDSJ11-8", "D 11 mm is not listed"), ("SDNJ25-8", "listed: 10"), ("SDSJ16", "did you mean SDSJ16-8?"),
                           ("SSCDNJ3012", "did you mean SSCDNJ30-12?"), ("SDNJ10-8-A", "ordering code")):
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertIn(text, python(code)[1], code)

    def test_one_separator_and_lower_case(self):
        for code in ("sdnj 10-8", "SDSJ-16-8"):
            self.assertEqual(python(code), solidcraft(code))
            self.assertIsNotNone(python(code)[0], code)

    def test_manifest_examples(self):
        for match in tomllib.loads((GEN.dir / "generator.toml").read_text())["declares"]["matches"]:
            for code in match["examples"]:
                self.assertRegex(code, re.compile(match["pattern"], re.I))
                self.assertEqual(rhai_reader.read(GEN.dir, code), (match["generator"], None), code)
            for code in match["negative_examples"]:
                self.assertNotRegex(code, re.compile(match["pattern"], re.I))


class Shape(unittest.TestCase):
    def test_recipes_are_well_formed(self):
        for folder in (GEN.dir / "parametric").iterdir():
            self.assertEqual(recipe_static.check(folder), [], folder.name)
            self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [], folder.name)

    def test_the_recipe_passes_its_check_for_every_size_and_form(self):
        for line in PRINTED.strip().splitlines():
            for typ in ("SDSJ", "SDNJ"):
                code = f"{typ}{line.split()[0]}-{line.split()[1]}"
                self.assertEqual(failures(code, built(code)), [], code)

    def test_mirror_images_fail(self):
        for code in ("SDSJ10-8", "SDSJ30-12"):
            self.assertNotEqual(failures(code, mirrored(0, built(code))), [], code)
        for code in ("SDSJ16-8", "SDNJ16-8", "SDNJ30-12"):
            self.assertNotEqual(failures(code, mirrored(1, built(code))), [], code)

    def test_swapped_letters_fail(self):
        for code, one, two in (("SDSJ16-8", "x", "y"), ("SDNJ16-8", "x", "h_flat"), ("SDSJ25-10", "h", "r"), ("SDSJ10-8", "p", "x"),
                               ("SDSJ16-8", "x", "z")):
            part = copy.copy(GEN.parse(code))
            setattr(part, one, getattr(GEN.parse(code), two))
            setattr(part, two, getattr(GEN.parse(code), one))
            self.assertNotEqual(failures(code, built(code), part), [], (code, one, two))

    def test_thread_positions_count_and_the_unprinted_drill_does_not(self):
        bodies, faces, edges, threads = built("SDNJ16-8")
        moved = copy.deepcopy(threads)
        moved[0]["axis_point"][2] += .5
        self.assertTrue(any(n.endswith("at B/2") for n in failures("SDNJ16-8", (bodies, faces, edges, moved))))
        self.assertTrue(failures("SDNJ16-8", (bodies, faces, edges, threads[1:])))
        other = copy.deepcopy(faces)                         # another tap drill: not printed, so never counted
        for face in other:
            if "cylinder" in face and abs(face["cylinder"]["radius"] - 1.25) < 1e-9:
                face["cylinder"]["radius"] = 1.3
        self.assertNotEqual(other, faces)
        self.assertEqual(failures("SDNJ16-8", (bodies, other, edges, threads)), [])

    def test_a_wrong_design_value_fails(self):
        for code, name, value in (("SDSJ16-8", "seat_y", 5), ("SDSJ16-8", "pitch_p", 8), ("SDNJ20-8", "flat_h", 12),
                                  ("SDSJ10-8", "relief_z", 10), ("SDNJ30-12", "edge_c", .5)):
            self.assertNotEqual(failures(code, built(code, {name: value})), [], (code, name))


if __name__ == "__main__":
    unittest.main()
