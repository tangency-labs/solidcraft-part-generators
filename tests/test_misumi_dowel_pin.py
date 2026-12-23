"""MISUMI dowel pins: the printed values, the two code readers, the recipe rows and the check."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == "misumi.msv.dowel-pin")
cat, checker = GEN.module("catalogue"), GEN.module("check")
READERS = rhai_reader.readers(GEN.dir)


def spread(text):
    """"2,3:1.0 4,5:1.5" -> {"2": "1.0", "3": "1.0", ...}"""
    return {d: value for part in text.split() for ds, value in [part.split(":")] for d in ds.split(",")}


def run(first, last, *extra):
    """The listed lengths from `first` to `last`: every 5 from 10 to 50, then every 10."""
    steps = [10, 15, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80]
    return sorted(set(extra) | {v for v in steps if first <= v <= last})


# 2019 US p.2450 and p.2451, typed from the page.
L1 = {"MSV": spread("2,3:1.0 4,5:1.5 6:2.0 8:2.5 10:3.0"),
      "MSVC": spread("1:0.4 1.5:0.6 2,3:1.0 4,5:1.5 6:2.0 8:2.5 10:3.0"),
      "MSTP": spread("5:1.5 6,8:2.0 10,12,13:2.5 16:3.0"), "MSTPC": spread("5:1.5 6,8:2.0 10,12,13:2.5"), "MSTPCS": spread("5:1.5 6,8:2.0"),
      "MST": spread("5:1.5 6,8:2.0 10,12,13:2.5 16,20:3.0"), "MSTM": spread("5:1.5 6,8:2.0 10,12,13:2.5 16,20:3.0"),
      "MSTMS": spread("5:1.5 6,8,10:2.0"), "THS": spread("6,8:2 10,12:2.5"), "THSS": spread("6,8:2 10,12:2.5")}
L2 = {"MSV": spread("2:0.2 3,4,5,6,8,10:0.5"), "MSVC": spread("1,1.5:0.1 2:0.2 3,4,5,6,8,10:0.5"),
      "MST": spread("5,6,8,10:0.5 12,13,16,20:1.0"), "MSTM": spread("5,6:0.3 8,10:0.5 12,13:1.0 16,20:1.5"),
      "MSTMS": spread("5,6:0.3 8,10:0.5"), "THS": spread("6:0.3 8,10:0.5 12:1.0"), "THSS": spread("6:0.3 8,10:0.5 12:1.0")}
TAPS = {"MSTP": "5:M3:6 6:M4:8 8:M5:8 10,12:M6:10 13,16:M8:15", "MSTPC": "5:M3:6 6:M4:8 8:M5:8 10:M6:10 12,13:M8:15",
        "MSTPCS": "5:M3:6 6:M4:8 8:M5:8", "MST": "5:M3:6 6:M4:8 8:M5:8 10,12:M6:10 13,16:M8:15 20:M10:18",
        "MSTM": "5:M3:6 6:M4:8 8:M5:8 10,12:M6:10 13,16:M8:15 20:M10:18", "MSTMS": "5:M3:6 6:M4:8 8:M5:8 10:M6:8",
        "THS": "6:M4:8 8:M5:8 10,12:M6:10", "THSS": "6:M4:8 8:M5:8 10,12:M6:10",
        "MTT": "8:M5:9 10,12:M6:10 13:M8:14 16:M10:16"}
P6 = "5,6:+0.020/+0.012 8,10:+0.024/+0.015 12,13,16:+0.029/+0.018 20:+0.035/+0.022"
M6 = "5,6:+0.012/+0.004 8,10:+0.015/+0.006 12,13,16:+0.018/+0.007 20:+0.021/+0.008"
TOLERANCES = {"MSV": "+0.002/0", "MSVC": "+0.002/0", "MSTP": "+0.010/+0.005", "MSTPC": "+0.010/+0.005", "MSTPCS": "+0.010/+0.005",
              "MTT": "+0.02/0", "MST": P6, "THS": "6:+0.020/+0.012 8,10:+0.024/+0.015 12:+0.029/+0.018",
              "THSS": "6:+0.020/+0.012 8,10:+0.024/+0.015 12:+0.029/+0.018", "MSTM": M6,
              "MSTMS": "5,6:+0.012/+0.004 8,10:+0.015/+0.006"}
SHORT = {"1": [5, 6, 8, 10], "1.5": [5, 6, 8, 10], "2": [5, 6, 8, 10]}
LENGTHS = {
    "MSV": {"2": [6, 8, 10], "3": run(10, 30, 8), "4": run(10, 30), "5": run(10, 30), "6": run(10, 30), "8": [20, 30, 40],
            "10": [30, 40, 50, 60]},
    "MSVC": {**SHORT, "3": run(10, 30, 6, 8), "4": run(10, 30, 8), "5": run(10, 30), "6": run(10, 30), "8": [20, 30, 40],
             "10": [30, 40, 50, 60]},
    "MSTP": {"5": run(10, 30), "6": run(10, 40, 50), "8": run(15, 80), "10": run(15, 80), "12": [20, 30, 40, 50, 60, 70, 80],
             "13": [40, 50, 60, 70, 80], "16": [40, 50, 60, 70]},
    "MSTPC": {"5": [10, 15, 20], "6": run(15, 30), "8": run(15, 40), "10": run(20, 60), "12": [30, 40, 50, 60], "13": [30, 40, 50, 60]},
    "MSTPCS": {"5": run(10, 30), "6": run(10, 40), "8": run(15, 50)},
    "MST": {"5": run(10, 30), "6": run(10, 40, 50), "8": run(15, 80), "10": run(15, 80), "12": [20, 30, 40, 50, 60, 70, 80],
            "13": [40, 50, 60, 70, 80], "16": [40, 50, 60, 70, 80], "20": [50, 60, 70, 80]},
    "MSTMS": {"5": [10, 15, 20], "6": run(10, 30), "8": run(15, 40), "10": run(20, 35)},
    "THS": {"6": run(15, 35), "8": run(15, 35), "10": run(20, 40), "12": run(20, 45)},
    "MTT": {"8": [30, 40], "10": [40, 50], "12": [40, 50], "13": [50, 60], "16": [60, 70]},
}
LENGTHS["MSTM"], LENGTHS["THSS"] = LENGTHS["MST"], LENGTHS["THS"]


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
    """What SolidCraft measures, made from the recipe's own profile and features with the row and parameters the reader gives."""
    design, _ = rhai_reader.read(GEN.dir, code)
    reply = READERS[design].parse(code)[0]
    commands = json.loads((GEN.dir / f"parametric/{design}/{design}.recipe.json").read_text())["commands"]
    of = lambda name: [c["params"] for c in commands if c["command"] == name]
    values = {p["name"]: p["expression"] for p in of("parameters.add")}
    row = next(p for p in of("config.row") if p["name"] == reply["configuration"])["values"]
    values.update({k.removeprefix("param:"): v for k, v in row.items() if k.startswith("param:")})
    values.update(reply["parameters"])
    numbers = {k: float(v) for k, v in values.items() if k not in ("part_type", "size_code")}
    at = lambda v: eval(v, {"__builtins__": {}}, numbers) if isinstance(v, str) else float(v)
    d, length = numbers["d"], numbers["length"]
    points = [(at(x), at(r)) for line in of("sketch.line") for x, r in line["points"]]
    if fillet := of("sketch.fillet"):
        radius = at(fillet[0]["radius"])
        corner = points.index((0.0, d / 2))
        points[corner:corner + 1] = [(0.0, d / 2 - radius), (radius, d / 2)]
    for arc in of("sketch.arc.three_point"):
        points += [(at(x), at(r)) for x, r in (arc["end"],)]
    xs, radii = [p[0] for p in points], [p[1] for p in points]
    circles = [(x, r) for x, r in points if r > 0]
    outer = max(radii)
    body = {"closed": True, "bbox": {"min": [min(xs), -outer, -outer], "max": [max(xs), outer, outer]}}
    cylinder = lambda r: {"cylinder": {"radius": r, "origin": [0, 0, 0], "axis": [1, 0, 0]}}
    faces = [] if design == "taper-pin" else [cylinder(d / 2)]
    names = {c["name"] for c in of("solid.box")}
    if "AirVent" in names:
        body["bbox"]["max"][2] = at(of("solid.box")[0]["corner"][2])
    threads = []
    if "ThroughHole" in {c["name"] for c in of("solid.cylinder")}:
        faces.append(cylinder(1.0))
        circles += [(length, 1.0)]
    on = [c for c in of("solid.cylinder") if c["name"].startswith("Bore") and not row[f"suppress:{c['name']}"]]
    for bore in on:
        tag = bore["name"][4:]
        thread = next(t for t in of("solid.thread") if t["name"] == "Thread" + tag)
        assert not row["suppress:Thread" + tag]
        radius, depth = bore["diameter"] / 2, bore["height"] - 1.0
        faces.append(cylinder(radius))
        circles += [(0.0, radius), (depth, radius)]
        threads.append({"designation": thread["designation"], "axis": [1, 0, 0], "axis_point": [-1, 0, 0], "start": 1.0,
                        "end": 1.0 + thread["length"]})
    assert len(on) <= 1
    edges = [{"start": [x, r, 0], "mid": [x, -r, 0], "end": [x, r, 0]} for x, r in circles]
    return {"bodies": [body]}, faces, edges, threads


def mirrored(measurement, faces, edges, threads):
    """The same pin turned end for end inside the same x range."""
    measurement, edges, threads = copy.deepcopy((measurement, edges, threads))
    box = measurement["bodies"][0]["bbox"]
    total = box["max"][0]
    for edge in edges:
        for point in edge.values():
            point[0] = total - point[0]
    for thread in threads:
        thread["axis_point"], thread["axis"] = [total - thread["axis_point"][0], 0, 0], [-1, 0, 0]
    return measurement, faces, edges, threads


def failures(code, shape):
    return [r[1] for r in checker.evaluate(GEN.parse(code), *shape).rows if r[0] is False]


def valid_codes():
    lines = (GEN.dir / "codes.txt").read_text().splitlines()
    return [line.strip() for line in lines if line.strip() and line[0] not in "#!"]


class Printed(unittest.TestCase):
    def test_every_size_and_length(self):
        rows = list(cat.SIZES.values())
        self.assertEqual({t: {r["D"]: [int(v) for v in r["lengths"].split("|")] for r in rows if r["type"] == t} for t in LENGTHS}, LENGTHS)
        self.assertEqual(sum(len(v) for v in LENGTHS.values()), len(rows))

    def test_chamfer_lengths_threads_and_limits(self):
        rows = list(cat.SIZES.values())
        for column, printed in (("l1", L1), ("l2", L2)):
            self.assertEqual({t: {r["D"]: r[column] for r in rows if r["type"] == t and r[column]} for t in printed}, printed)
            self.assertEqual({r["type"] for r in rows if r[column]}, set(printed))
        for typ, text in TAPS.items():
            want = {d: (m, l) for part in text.split() for ds, m, l in [part.split(":")] for d in ds.split(",")}
            got = {r["D"]: (cat.thread_of(r).split("x")[0], r["l_cell"].lstrip("*")) for r in rows if r["type"] == typ}
            self.assertEqual(got, want, typ)
        for typ, text in TOLERANCES.items():
            got = {r["D"]: cat.tolerance_of(r) for r in rows if r["type"] == typ}
            self.assertEqual(got, spread(text) if ":" in text else dict.fromkeys(got, text), typ)

    def test_the_footnote_thread_depth(self):
        for code, depth in (("MSTP6-10", 6), ("MSTP6-15", 8), ("MST6-10", 6), ("MSTM6-10", 6), ("MSTMS6-10", 6), ("MSTMS6-15", 8),
                            ("MSTP5-10", 6), ("MSTP8-15", 8)):
            self.assertEqual(GEN.parse(code).depth, depth, code)

    def test_the_scaled_chamfer(self):
        for code, radial in (("MSTM5-10", .1), ("MST5-10", .3), ("MST12-20", .6), ("MSTM16-40", .9), ("THS6-15", .1),
                             ("THS8-15", .2), ("THSS12-20", .5)):
            self.assertEqual(GEN.parse(code).l2_radial, radial, code)


class Readers(unittest.TestCase):
    def test_every_printed_code_and_no_other(self):
        for key, row in cat.SIZES.items():
            for length in row["lengths"].split("|"):
                code = f"{key}-{length}"
                want = (None if code in cat.UNCLEAR else code)
                self.assertEqual(python(code)[0], want, code)
                self.assertEqual(solidcraft(code)[0], want, code)

    def test_refusals_say_the_same(self):
        for code, text in (("MSV7-10", "D 7 mm is not listed for MSV"), ("MSV2-15", "listed: 6, 8, 10"),
                           ("MSTPCS6-10", "is left out"), ("MSV26", "did you mean MSV2-6?"), ("MSTM520", "did you mean MSTM5-20?"),
                           ("MSTP06-10", "D 06 mm is not listed"), ("THS13-30", "p.2451"), ("MTT8-35", "listed: 30, 40"),
                           ("MSV2-6.0", "ordering code")):
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertIn(text, python(code)[1], code)

    def test_one_separator_and_lower_case(self):
        for code in ("msv 2-6", "MTT-10-50"):
            self.assertEqual(python(code), solidcraft(code))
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
    def test_recipes_are_well_formed(self):
        for folder in (GEN.dir / "parametric").iterdir():
            self.assertEqual(recipe_static.check(folder), [], folder.name)
            self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [], folder.name)

    def test_the_recipe_passes_its_check_for_every_code(self):
        for code in valid_codes():
            self.assertEqual(failures(code, built(code)), [], code)

    def test_turned_end_for_end_fails(self):
        for code in ("MSV2-6", "MSVC10-30", "MSTP8-30", "MST12-30", "MSTM5-10", "THS8-20", "MTT10-50"):
            self.assertNotEqual(failures(code, mirrored(*built(code))), [], code)

    def test_swapped_chamfers_fail(self):
        for code in ("MSV2-6", "MST12-30", "THSS12-20"):
            part = GEN.parse(code)
            measurement, faces, edges, threads = built(code)
            swapped = copy.copy(part)
            swapped.l1, swapped.l2 = part.l2, part.l1
            rows = checker.evaluate(swapped, measurement, faces, edges, threads).rows
            self.assertTrue(any(r[0] is False and "chamfer" in r[1] for r in rows), code)

    def test_wrong_depth_flat_and_thread_fail(self):
        shape = built("MSTP8-30")
        part = GEN.parse("MSTP8-30")
        for name, value in (("depth", part.depth + 2), ("thread", "M4x0.7"), ("d", 9.0)):
            wrong = copy.copy(part)
            setattr(wrong, name, value)
            self.assertTrue(any(r[0] is False for r in checker.evaluate(wrong, *shape).rows), name)
        wrong = copy.copy(part)
        wrong.drill = 3.3                          # the tap drill is not printed: a GAP row, never counted
        self.assertEqual([r[1] for r in checker.evaluate(wrong, *shape).rows if r[0] is False], [])
        no_flat = copy.deepcopy(shape)
        no_flat[0]["bodies"][0]["bbox"]["max"][2] = part.d / 2
        self.assertIn("D less the air vent flat (Z)", failures("MSTP8-30", no_flat))


if __name__ == "__main__":
    unittest.main()
