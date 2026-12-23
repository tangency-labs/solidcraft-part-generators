"""MISUMI circular posts: the printed values, the two code readers, the recipe rows and the check."""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == "misumi.neth.circular-post")
cat, checker = GEN.module("catalogue"), GEN.module("check")
READERS = rhai_reader.readers(GEN.dir)

# 2019 US pp.2220-2221, typed from the pages: D: (L min, L max), F (and G), largest SC, W, l1, A.
SIZES = {5: (15, 100, 5, 25, 92, 4, 8, 1), 6: (15, 240, 5, 30, 232, 5, 8, 1), 8: (20, 320, 8, 40, 312, 7, 8, 1.6),
         10: (20, 510, 8, 45, 502, 8, 8, 2), 12: (25, 590, 10, 55, 580, 10, 10, 2.5), 15: (30, 680, 12, 60, 670, 13, 10, 3),
         20: (40, 650, 15, 75, 640, 17, 10, 3.5), 25: (55, 740, 20, 80, 730, 22, 10, 4), 30: (65, 820, 25, 90, 810, 27, 15, 5),
         35: (80, 900, 30, 100, 885, 30, 15, 6), 40: (80, 1000, 35, 110, 980, 36, 20, 6), 50: (80, 1000, 40, 120, 980, 41, 20, 6)}
M = {5: "2.6 3 4", 6: "3 4 5", 8: "3 4 5 6", 10: "3 4 5 6 8", 12: "4 5 6 8 10", 15: "5 6 8 10 12", 20: "5 6 8 10 12 16",
     25: "5 6 8 10 12 16 20", 30: "5 6 8 10 12 16 20 24", 35: "6 8 10 12 16 20 24", 40: "8 10 12 16 20 24", 50: "10 12 16 20 24"}
N = {5: "2.6 3", 6: "3 4", 8: "3 4 5", 10: "3 4 5 6", 12: "4 5 6 8", 15: "5 6 8 10", 20: "5 6 8 10 12", 25: "5 6 8 10 12 16",
     30: "5 6 8 10 12 16 20", 35: M[35], 40: M[40], 50: M[50]}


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
    """What SolidCraft measures, made from the recipe's own features with the row and parameters the reader gives."""
    design, _ = rhai_reader.read(GEN.dir, code)
    reply = READERS[design].parse(code)[0]
    commands = json.loads((GEN.dir / f"parametric/{design}/{design}.recipe.json").read_text())["commands"]
    of = lambda name: [c["params"] for c in commands if c["command"] == name]
    values = {p["name"]: p["expression"] for p in of("parameters.add")}
    row = next(p for p in of("config.row") if p["name"] == reply["configuration"])["values"]
    values.update({k.removeprefix("param:"): v for k, v in row.items() if k.startswith("param:")})
    values.update(reply["parameters"])
    numbers = {k: float(v) for k, v in values.items() if k != "part_type"}
    at = lambda v: eval(v, {"__builtins__": {}}, numbers) if isinstance(v, str) else float(v)
    on = lambda c: not row.get("suppress:" + c["name"], False)
    circles, faces, threads = [], [], []
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    cylinder = lambda r: faces.append({"cylinder": {"radius": r, "origin": [0, 0, 0], "axis": [1, 0, 0]}})
    for c in filter(on, of("solid.cylinder")):
        r, start = at(c["diameter"]) / 2, at(c["base"][0])
        end = start + at(c["height"])
        cylinder(r)
        circles += [(start, r), (end, r)]
        lo, hi = [min(lo[0], start), min(lo[1], -r), min(lo[2], -r)], [max(hi[0], end), max(hi[1], r), max(hi[2], r)]
    ring = [[at(x), at(y)] for c in of("sketch.line") if not c["closed"] for x, y in c["points"]]
    arc = of("sketch.arc.three_point")[0]
    assert ring[0] == [at(v) for v in arc["end"]] and ring[-1] == [at(v) for v in arc["start"]]
    circles += [(at(arc[k][0]), at(arc[k][1])) for k in ("start", "end")]
    name = None
    holes = {}
    for c in commands:
        if c["command"] == "sketch.create":
            name = c["params"]["name"]
        if c["command"] == "sketch.line" and c["params"]["closed"]:
            holes[name] = [[at(x), at(y)] for x, y in c["params"]["points"]]
    for c in filter(on, of("solid.revolve")):
        if c["sketch"] in holes:
            _, mouth, floor, _ = holes[c["sketch"]]
            assert c["operation"] == "cut" and mouth[1] == floor[1]
            cylinder(floor[1])
            circles += [(at("length"), floor[1]), (floor[0], floor[1])]
    edges = [{"start": [x, r, 0], "mid": [x, -r, 0], "end": [x, r, 0]} for x, r in circles]
    for c in filter(on, of("solid.box")):
        x, y = at(c["corner"][0]), at(c["corner"][1])
        inner = y if y > 0 else y + at(c["width"])
        end = x + at(c["length"])
        half = numbers["d"] / 2
        z = math.sqrt(half * half - inner * inner)
        faces.append({"plane_normal": [0, math.copysign(1, inner), 0], "centroid": [(x + end) / 2, inner, 0]})
        edges += [{"start": [x, inner, s * z], "end": [end, inner, s * z]} for s in (-1, 1)]
    for c in filter(on, of("solid.thread")):
        x, r, _ = c["faces"][0]["point"]
        length = None if c["extent"] == "full" else at(c["length"])
        if c["name"].startswith("ThreadM"):
            start, stop = -numbers["f_len"], -numbers["f_len"] + length
        elif c["name"].startswith("TapN"):
            start, stop = numbers["length"] - length, numbers["length"]
        else:
            stop = numbers["length"] + numbers["tip_len"]
            start = stop - length
        threads.append({"designation": c["designation"], "axis": [1, 0, 0], "axis_point": [0, 0, 0], "start": start, "end": stop})
    return [{"closed": True, "bbox": {"min": lo, "max": hi}}], faces, edges, threads


def mirrored(bodies, faces, edges, threads):
    """The same post turned end for end inside the same x range."""
    bodies, faces, edges, threads = copy.deepcopy((bodies, faces, edges, threads))
    box = bodies[0]["bbox"]
    turn = box["min"][0] + box["max"][0]
    for edge in edges:
        for point in edge.values():
            point[0] = turn - point[0]
    for face in faces:
        if "centroid" in face:
            face["centroid"][0] = turn - face["centroid"][0]
    for thread in threads:
        thread["start"], thread["end"] = turn - thread["end"], turn - thread["start"]
    return bodies, faces, edges, threads


def failures(part, shape):
    part = GEN.parse(part) if isinstance(part, str) else part
    return [r[1] for r in checker.evaluate(part, *shape).rows if r[0] is False]


def valid_codes():
    lines = (GEN.dir / "codes.txt").read_text().splitlines()
    return [line.strip() for line in lines if line.strip() and line[0] not in "#!"]


class Printed(unittest.TestCase):
    def test_the_size_tables(self):
        columns = ("l_min", "l_max", "f_min", "f_max", "sc_max", "w", "l1", "a")
        for table, n in ((cat.SIZES, N), (cat.PSIZES, None)):
            self.assertEqual({int(d): tuple(float(r[c]) for c in columns) for d, r in table.items()}, SIZES)
            self.assertEqual({int(d): r["m"].replace("|", " ") for d, r in table.items()}, M)
            self.assertEqual({int(d): r["l_step"] for d, r in table.items()},
                             {d: "0.5" if d in (5, 35, 40, 50) else "0.1" for d in SIZES})
            if n:
                self.assertEqual({int(d): r["n"].replace("|", " ") for d, r in table.items()}, n)
        for r in cat.PSIZES.values():
            self.assertEqual((r["g_min"], r["g_max"]), (r["f_min"], r["f_max"]))

    def test_the_types(self):
        names = {kind: sorted(t for t, r in cat.TYPES.items() if r["kind"] == kind) for kind in "HLP"}
        self.assertEqual(names["H"], sorted("NETH NETHS ETKH ETKHS PETH PETHS SETH SETHS".split()))
        self.assertEqual(names["L"], sorted("NETL NETLS ETKL ETKLS PETL PETLS SETL SETLS".split()))
        self.assertEqual(names["P"], sorted("NETPS ETKPS PETP PETPS SETP SETPS".split()))
        self.assertEqual(sorted(t for t, r in cat.TYPES.items() if r["large"] == "yes"),
                         sorted("NETHS ETKHS PETHS NETLS ETKLS PETLS NETPS ETKPS PETPS".split()))


class Readers(unittest.TestCase):
    def test_codes_txt_reads_the_same(self):
        for line in (GEN.dir / "codes.txt").read_text().splitlines():
            code = line.lstrip("!").split("#")[0].strip()
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertEqual(python(code)[0] is None, line.startswith("!"), code)

    def test_refusals_say_why(self):
        for code, text in (("NETP12-100-F20-G20-M8-N8", "this material is NETPS"), ("ETKP12-100", "this material is ETKPS"),
                           ("SETH35-200-F40-M8-N8", "starting with N, E or P"), ("NETH13-100-F20-M8-N6", "D 13 mm is not listed"),
                           ("NETH12-24-F20-M8-N8", "25 to 590"), ("NETH15-31.9-F20-M8-N10", "N x 3 + 2 = 32"),
                           ("NETH5-20.1-F10-M3-N3", "0.5 mm steps"), ("NETH12-100-F56-M8-N6", "F must be 10 to 55"),
                           ("PETP12-100-F20-G60-M8-N8", "G must be 10 to 55"), ("NETH12-100-F20-M12-N6", "listed: 4, 5, 6, 8, 10"),
                           ("NETH12-100-F20-M8-N10", "listed: 4, 5, 6, 8"), ("NETHS12-100-F20-M8-N6", "SC is missing"),
                           ("NETH12-100-F20-SC10-M8-N6", "type with flats is NETHS"), ("NETHS12-100-F20-SC91-M8-N6", "L - 10"),
                           ("NETHS6-20-F10-SC10-M4-N4", "W - N"), ("PETP12-100-F20-M8-N8", "G is missing"),
                           ("NETH12-100-F20-G20-M8-N6", "takes no G"), ("NETH12-100-F20-M8-N6-FC", "alteration FC"),
                           ("NETH12100-F20-M8-N6", "did you mean NETH12-100-F20-M8-N6?"), ("NETH12-100", "ordering code")):
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertIn(text, python(code)[1], code)

    def test_the_page_examples_and_one_separator(self):
        for code in ("ETKH15-210.5-F40-M6-N8", "ETKLS12-300-F40-SC150-M5-N8", "NETPS12-300-F40-G20-SC150-M8-N8",
                     "neth 12-100-f30-m8-n6", "NETH12-100.0-F30.0-M8-N6"):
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
    def test_recipes_are_well_formed(self):
        for folder in (GEN.dir / "parametric").iterdir():
            self.assertEqual(recipe_static.check(folder), [], folder.name)
            self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [], folder.name)

    def test_the_recipe_passes_its_check_for_every_code(self):
        for code in valid_codes():
            self.assertEqual(failures(code, built(code)), [], code)

    def test_turned_end_for_end_fails(self):
        for code in ("NETH12-100-F30-M8-N6", "NETLS12-100-F30-SC20-M8-N8", "NETPS12-100-F30-G30-SC45-M8-N8"):
            self.assertNotEqual(failures(code, mirrored(*built(code))), [], code)

    def test_swapped_letters_fail(self):
        for code, pairs in (("NETHS12-100-F30-SC20-M8-N6", (("f", "length"), ("m", "n"), ("sc", "a"), ("w", "d"), ("sc", "flat_length"))),
                            ("NETPS12-100-F30-G20-SC5-M8-N6", (("f", "tip"), ("m", "n"), ("sc", "flat_length")))):
            shape, part = built(code), GEN.parse(code)
            for one, two in pairs:
                wrong = copy.copy(part)
                setattr(wrong, one, getattr(part, two))
                setattr(wrong, two, getattr(part, one))
                self.assertNotEqual(failures(wrong, shape), [], (code, one, two))

    def test_wrong_values_fail(self):
        shape, part = built("NETHS12-100-F30-SC20-M8-N6"), GEN.parse("NETHS12-100-F30-SC20-M8-N6")
        for name, value in (("a", 4.0), ("drill_depth", 14.0), ("flats", False), ("sc", 30.0)):
            wrong = copy.copy(part)
            setattr(wrong, name, value)
            self.assertNotEqual(failures(wrong, shape), [], name)
        wrong = copy.copy(part)
        wrong.drill = 4.2                          # the tap drill is not printed: a GAP row, never counted
        self.assertEqual(failures(wrong, shape), [])
        bodies, faces, edges, threads = copy.deepcopy(shape)
        max(threads, key=lambda t: t["end"])["start"] += 1          # the printed thread depth, N x 2
        self.assertIn("N thread, right: starts", failures(part, (bodies, faces, edges, threads)))

    def test_stud_threads_state_their_length(self):
        # M and N studs of one size lie on one cylinder surface, where SolidCraft 0.55 and 0.57 run a "full" thread over both
        recipe = json.loads((GEN.dir / "parametric/stud-post/stud-post.recipe.json").read_text())["commands"]
        for command in recipe:
            if command["command"] == "solid.thread":
                self.assertEqual(command["params"]["extent"], "length", command["params"]["name"])


if __name__ == "__main__":
    unittest.main()
