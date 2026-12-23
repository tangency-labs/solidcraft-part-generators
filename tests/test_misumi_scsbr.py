"""MISUMI bearing fixing collars: the printed table, the two code readers, the recipe rows and the check."""
import copy
import json
from pathlib import Path
import re
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == "misumi.scsbr.bearing-fixing-collar")
cat, checker = GEN.module("catalogue"), GEN.module("check")
FOLDER = GEN.dir / "parametric/bearing-collar"
READER = rhai_reader.readers(GEN.dir)["bearing-collar"]
TYPES = "SCSBR SCSBS PSCSBR PSCSBS SSCSBR SSCSBS SCSRAW SCSSAW".split()

# 2019 US p.344, typed from the page. The dots are in the order of TYPES; "-" is a printed dash. D: Ds (* as printed), dots.
DOTS = """
3  *5 xxxxxx--  *6 xx--xx--
4  *6 xxxxxx--   7 xxxxxxxx
5  *7 xxxxxx--  *8 xxxxxx--
6  *8 xxxxxx--   9 xxxxxxxx
8  *11 xxxxxx--  12 xxxxxxxx
10  13 xxxxxxxx  14 xxxxxxxx  *16 xxxxxx--
12  *15 xxxxxx--  16 xxxxxxxx  18 xxxxxxxx
15  18 xxxxxxxx  19 xxxxxxxx  21 xxxxxxxx
17  20 -x-x----  21 -x-x-x-x  23 -x-x-x-x
20  *23 xxxxxx--  24 xxxxxxxx  27 xxxxxxxx
25  *28 xxxxxx--  29 xxxxxxxx  31 xxxxxxxx  32 xxxxxxxx
30  *33 xxxxxx--  *35 xxxxxx--  38 xxxxxxxx
35  *38 -x-x-x--  *41 -x-x-x--  *43 -x-x-x--
40  *43 -x---x--  *45 -x---x--  *48 -x-x-x--
"""
# 5 *8 is printed with dots under SCSRAW and SCSSAW, against the note "* marked sizes not available for SCSRAW or SCSSAW":
# the two printed statements disagree, so the aluminum types are not offered for it.
# D: B, B1, D1, set screw, length, b
SIZES = """
3  8    11   10 M3  3 7
4  8    11   12 M3  3 7
5  8    11   14 M4  3 7
6  8    11   15 M4  3 7
8  10   12.5 16 M4  3 8.5
10 10   12.5 18 M4  3 8.5
12 10   12.5 22 M5  4 8.5
15 10   12.5 25 M5  4 8.5
17 -    12.5 27 M5  4 8.5
20 12   15   32 M6  5 10
25 12   15   42 M6  5 10
30 15.5 19   45 M8  6 13
35 -    19   50 M8  6 13
40 -    21   60 M10 8 15
"""


def printed():
    """(D, Ds, starred, dots) of every printed row."""
    for line in DOTS.strip().splitlines():
        d, *rest = line.split()
        for ds, dots in zip(rest[::2], rest[1::2]):
            yield d, ds.lstrip("*"), ds.startswith("*"), dict(zip(TYPES, (c == "x" for c in dots)))


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READER.parse(code)[0]["properties"]["part_number"], None


def commands():
    return json.loads((FOLDER / "bearing-collar.recipe.json").read_text())["commands"]


def built(code, move=None):
    """What SolidCraft measures, worked out from the recipe's features with the row the reader gives. `move` changes one row value
    first, to stand for a design that is wrong there."""
    reply = READER.parse(code)[0]
    of = lambda name: [c["params"] for c in commands() if c["command"] == name]
    values = {p["name"]: p["expression"] for p in of("parameters.add")}
    row = next(p for p in of("config.row") if p["name"] == reply["configuration"])["values"]
    values.update({k.removeprefix("param:"): v for k, v in row.items() if k.startswith("param:")})
    numbers = {k: float(v) for k, v in values.items() if k not in ("part_type", "lock")}
    numbers.update(move or {})
    at = lambda v: eval(v.replace(" mm", ""), {"__builtins__": {}}, numbers) if isinstance(v, str) else float(v)
    solids = {p["name"]: p for c in ("solid.cylinder", "solid.cone") for p in of(c)}
    on = lambda name: not row.get("suppress:" + name, False)
    outer, shoulder = numbers["outer_d"] / 2, numbers["shoulder_d"] / 2
    bore, c, body, full = numbers["bore_d"] / 2, numbers["edge_c"], numbers["body_w"], numbers["full_w"]
    bodies = [{"name": "Collar", "closed": True, "bbox": {"min": [-outer, -outer, 0.0], "max": [outer, outer, full]}}]
    faces = [{"surface_type": "cylinder", "cylinder": {"radius": at(solids[n]["diameter"]) / 2, "origin": [0, 0, 0],
              "axis": [0, 0, 1]}} for n in ("CollarBlank", "Shoulder", "ShaftBore")]
    faces += [{"surface_type": "plane", "plane_normal": [0, 0, 1], "centroid": [0, 0, z]} for z in (0.0, body, full)]
    ring = lambda r, z: {"start": [r, 0, z], "mid": [0, r, z], "end": [-r, 0, z]}
    edges = [ring(outer - c, 0), ring(outer, c), ring(outer - c, body), ring(outer, body - c), ring(shoulder, body),
             ring(shoulder, full), ring(bore + c, 0), ring(bore, c), ring(bore + c, full), ring(bore, full - c)]
    threads = []
    for p in of("solid.thread"):
        if not on(p["name"]):
            continue
        hole = solids[p["name"].replace("Tap", "Hole")]
        assert on(hole["name"]), (code, hole["name"])
        assert abs(float(hole["diameter"]) / 2 - cat.DRILLS[p["designation"]] / 2) < 1e-9
        axis = [float(hole["axis"] == a) for a in "XYZ"]
        base = [at(v) for v in hole["base"]]
        threads.append({"designation": p["designation"], "axis": axis, "axis_point": base,
                        "start": bore, "end": outer})
    return bodies, faces, edges, threads


def mirrored(axis, shape):
    bodies, faces, edges, threads = copy.deepcopy(shape)
    for body in bodies:
        box = body["bbox"]
        box["min"][axis], box["max"][axis] = -box["max"][axis], -box["min"][axis]
    for face in faces:
        if "centroid" in face:
            face["centroid"][axis] = -face["centroid"][axis]
    for edge in edges:
        for point in edge.values():
            point[axis] = -point[axis]
    for thread in threads:
        thread["axis_point"][axis] = -thread["axis_point"][axis]
        thread["axis"][axis] = -thread["axis"][axis]
    return bodies, faces, edges, threads


def failures(code, shape, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *shape).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_the_dots(self):
        want = {(d, ds): (star, dots) for d, ds, star, dots in printed()}
        got = {(r["D"], r["Ds"]): (r["star"] == "yes", {t: r[t] == "yes" for t in TYPES}) for r in cat.SIZES.values()}
        self.assertEqual(got, want)
        self.assertEqual(len(want), 38)

    def test_the_size_columns(self):
        want = {line.split()[0]: line.split()[1:] for line in SIZES.strip().splitlines()}
        for row in cat.SIZES.values():
            got = [row["B"] or "-", row["B1"], row["D1"], row["M"], row["L"], row["b"]]
            expected = list(want[row["D"]])
            if row["key"] == "10-16":
                expected[2] = "20"            # its own D1 cell
            self.assertEqual(got, expected, row["key"])

    def test_drawing_notes(self):
        self.assertEqual([cat.chamfer_of(d) for d in (3, 25, 30, 40)], [0.5, 0.5, 1, 1])
        self.assertAlmostEqual(GEN.parse("SCSBS10-13").bore, 10.03)
        self.assertEqual((GEN.parse("SCSBR12-18").width, GEN.parse("SCSBS12-18").width), (10, 12.5))
        self.assertEqual(GEN.parse("SCSSAW17-21").width, 12.5)

    def test_types(self):
        finish = ["black oxide"] * 2 + ["electroless nickel plating"] * 2 + ["none"] * 2 + ["clear anodize"] * 2
        self.assertEqual([cat.TYPES[t]["surface"] for t in TYPES], finish)
        self.assertEqual([cat.TYPES[t]["material"].split()[0] for t in TYPES], ["1045"] * 4 + ["304"] * 2 + ["2000"] * 2)
        self.assertEqual([cat.TYPES[t]["shoulder"] for t in TYPES], ["short", "long"] * 4)


class Readers(unittest.TestCase):
    def test_every_type_and_size(self):
        for d, ds, _, dots in printed():
            for typ in TYPES:
                for lock in ("", "-YC"):
                    code = f"{typ}{d}-{ds}{lock}"
                    offered = dots[typ] and not (lock and typ in ("SCSRAW", "SCSSAW"))
                    self.assertEqual(python(code)[0], code if offered else None, code)
                    self.assertEqual(python(code), solidcraft(code), code)

    def test_refusals_say_why_and_name_the_right_code(self):
        for code, text in (("SCSBS9-12", "D 9 mm is not listed"), ("SCSBS8-10", "listed: 11, 12"),
                           ("SCSBR17-20", "offered for this size: SCSBS17-20, PSCSBS17-20"),
                           ("PSCSBR3-6", "prints a dash"), ("SSCSBS17-20", "prints a dash"), ("PSCSBS40-45", "prints a dash"),
                           ("SCSRAW3-5", "marked *"), ("SCSRAW5-8", "marked *"), ("SCSSAW5-8", "marked *"), ("SCSSAW30-33", "marked *"), ("SCSRAW4-7-YC", "order SCSRAW4-7"),
                           ("SCSBS12", "offered: SCSBS12-15, SCSBS12-16, SCSBS12-18"), ("SCSBS1218", "did you mean SCSBS12-18?"),
                           ("SCSBS12-18-XY", "ordering code"), ("SCSBS12-18YC", "did you mean SCSBS12-18-YC?")):
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertIsNone(python(code)[0], code)
            self.assertIn(text, python(code)[1], code)

    def test_one_separator_and_lower_case(self):
        for code in ("scsbs 12-18", "SCSBS-12-18", "scsbs20-23-yc"):
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertIsNotNone(python(code)[0], code)

    def test_the_row_and_the_fields_come_back(self):
        for code in ("SCSBR12-18", "SCSBS12-18", "SCSBS20-23-YC", "SCSSAW4-7"):
            reply = READER.parse(code)[0]
            self.assertEqual(reply["configuration"][-1], "S" if GEN.parse(code).shoulder == "short" else "L", code)
            fields = READER.call("fields", reply["configuration"], reply["parameters"])
            self.assertEqual(READER.call("resolve", fields)["properties"]["part_number"], code)

    def test_manifest_examples(self):
        for match in tomllib.loads((GEN.dir / "generator.toml").read_text())["declares"]["matches"]:
            for code in match["examples"]:
                self.assertRegex(code, re.compile(match["pattern"], re.I))
                self.assertEqual(rhai_reader.read(GEN.dir, code), (match["generator"], None), code)
            for code in match["negative_examples"]:
                self.assertNotRegex(code, re.compile(match["pattern"], re.I))


class Shape(unittest.TestCase):
    def codes(self):
        return [line.split()[0] for line in (GEN.dir / "codes.txt").read_text().splitlines() if line[:1] in ("P", "S")]

    def test_the_recipe_is_well_formed(self):
        self.assertEqual(recipe_static.check(FOLDER), [])
        self.assertEqual(rhai_static.check((FOLDER / "generator.rhai").read_text()), [])

    def test_every_row_passes_its_check(self):
        rows = set()
        for code in self.codes():
            rows.add(READER.parse(code)[0]["configuration"])
            self.assertEqual(failures(code, built(code)), [], code)
        self.assertEqual(rows, {c["params"]["name"] for c in commands() if c["command"] == "config.row"})

    def test_a_thread_is_picked_on_the_wall_of_its_own_hole(self):
        defaults = {c["params"]["name"]: c["params"]["expression"] for c in commands() if c["command"] == "parameters.add"}
        half, bore, outer = float(defaults["body_w"]) / 2, float(defaults["bore_d"]) / 2, float(defaults["outer_d"]) / 2
        for c in commands():
            if c["command"] != "solid.thread":
                continue
            x, y, z = c["params"]["faces"][0]["point"]
            drill = cat.DRILLS[c["params"]["designation"]]
            self.assertAlmostEqual(z - half, drill / 2, msg=c["params"]["name"])
            self.assertTrue(bore < max(x, y) < outer and min(x, y) == 0 and z < 2 * half - 1, c["params"]["name"])

    def test_mirror_images_fail(self):
        for code in ("SCSBR3-5", "SCSBS12-18", "SCSBS40-48"):
            self.assertNotEqual(failures(code, mirrored(2, built(code))), [], code)
            for axis in (0, 1):      # two radial holes mirrored across the axis are the same part, turned
                self.assertEqual(failures(code, mirrored(axis, built(code))), [], (code, axis))

    def test_swapped_letters_fail(self):
        for code, one, two in (("SCSBS12-18", "ds", "d1"), ("SCSBR12-18", "body", "width"), ("SCSBS12-18", "ds", "bore")):
            part = copy.copy(GEN.parse(code))
            setattr(part, one, getattr(GEN.parse(code), two))
            setattr(part, two, getattr(GEN.parse(code), one))
            self.assertNotEqual(failures(code, built(code), part), [], (code, one, two))

    def test_the_short_shoulder_is_not_the_long_one(self):
        self.assertNotEqual(failures("SCSBR12-18", built("SCSBS12-18")), [])
        self.assertNotEqual(failures("SCSBS12-18", built("SCSBR12-18")), [])

    def test_a_wrong_design_value_fails(self):
        for name, value in (("bore_d", 12), ("outer_d", 25), ("shoulder_d", 16), ("body_w", 10), ("full_w", 15), ("edge_c", 1)):
            self.assertNotEqual(failures("SCSBS12-18", built("SCSBS12-18", {name: value})), [], name)

    def test_threads(self):
        bodies, faces, edges, threads = built("SCSBS12-18")
        shape = lambda t: (bodies, faces, edges, t)
        self.assertTrue(failures("SCSBS12-18", shape(threads[:1])))
        for change in (lambda t: t.update(designation="M4"), lambda t: t["axis_point"].__setitem__(2, 5.0),
                       lambda t: t["axis_point"].__setitem__(1, 1.0), lambda t: t.update(end=t["end"] - 2),
                       lambda t: t.update(axis=[0.6, 0.0, 0.8]), lambda t: t.update(threads[1])):
            moved = copy.deepcopy(threads)
            change(moved[0])
            self.assertTrue(failures("SCSBS12-18", shape(moved)))

    def test_the_drawn_angle_is_a_gap_not_a_pass(self):
        bodies, faces, edges, threads = built("SCSBS12-18")
        threads[0].update(axis=[-0.5, -0.75 ** 0.5, 0.0])         # any two radial holes: no angle is printed
        rows = checker.evaluate(GEN.parse("SCSBS12-18"), bodies, faces, edges, threads).rows
        self.assertEqual([r[1] for r in rows if r[0] is False], [])
        angle = [r for r in rows if "between the set screws" in r[1]]
        self.assertEqual([r[0] for r in angle], [checker.GAP])

    def test_a_face_just_below_zero_is_at_zero(self):
        # SolidCraft 0.55 and 0.57 report -1e-17 for the back face
        faces = [{"surface_type": "plane", "plane_normal": [0, 0, 1], "centroid": [0, 0, z]} for z in (-1e-17, 7)]
        self.assertEqual(GEN.module("check").flats(faces), '0 7')

    def test_only_planes_are_flats(self):
        bodies, faces, edges, threads = built("SCSBS12-18")
        unnamed = {"plane_normal": [0, 0, 1], "centroid": [0, 0, 3.0]}       # no surface_type: not known to be a plane
        self.assertEqual(failures("SCSBS12-18", (bodies, faces + [unnamed], edges, threads)), [])


if __name__ == "__main__":
    unittest.main()
