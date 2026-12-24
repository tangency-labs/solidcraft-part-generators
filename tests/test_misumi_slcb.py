"""MISUMI hexagonal posts: the printed values, the two code readers, the recipe rows and the check."""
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

GEN = next(g for g in registry.generators() if g.id == "misumi.slcb.hex-post")
cat, checker = GEN.module("catalogue"), GEN.module("check")
READERS = rhai_reader.readers(GEN.dir)
COMMANDS = {d: json.loads((GEN.dir / f"parametric/{d}/{d}.recipe.json").read_text())["commands"] for d in READERS}

# 2019 US pp.2208-2209, typed from the pages.
SMALL = {"4": ("5 6 7 8 9 10 15 20", "2", "5", "4.6"), "5": ("5 6 8 9 10 15 20", "2.6", "5", "5.8"),
         "5.5": ("5 6 7 8 9 10 11 12 13 14 15 16 17 18 20", "3", "6", "6.3")}
ALL_L = "15 20 25 30 35 40 45 50 60 70 80 90 100 110 120 130 140 150 200".split()
SELECTABLE = {"6": (15, 50, "3"), "7": (20, 150, "4"), "8": (20, 200, "5"), "10": (25, 200, "6"), "12": (25, 200, "6"),
              "13": (35, 200, "8"), "14": (35, 200, "8"), "17": (40, 200, "10"), "19": (50, 200, "12")}
C = {"5": "5.8", "6": "6.9", "7": "8.1", "8": "9.2", "10": "11.5", "12": "13.9", "13": "15.0", "14": "16.2", "17": "19.6", "19": "21.9",
     "24": "27.7", "27": "31.2", "30": "34.6", "32": "36.9"}
LENGTH = {"5": (8, 100, "2.6"), "6": (8, 100, "3"), "7": (10, 200, "4"), "8": (15, 250, "5"), "10": (25, 350, "6"), "12": (25, 500, "6"),
          "13": (30, 500, "8"), "14": (25, 600, "8"), "17": (40, 600, "10"), "19": (50, 600, "12"), "24": (50, 700, "16"),
          "27": (60, 800, "20"), "30": (60, 1000, "20"), "32": (75, 1000, "24")}
THREADS = {"5": (8, 100, "2", "2.6"), "6": (15, 100, "3", "4"), "7": (15, 200, "3", "5"), "8": (20, 250, "3", "6"), "10": (25, 350, "3", "8"),
           "12": (25, 500, "3", "8"), "13": (30, 500, "3", "10"), "14": (30, 600, "3", "10"), "17": (40, 600, "4", "12"),
           "19": (50, 600, "4", "16"), "24": (60, 700, "5", "20"), "27": (60, 800, "5", "20"), "30": (75, 1000, "5", "24"),
           "32": (75, 1000, "5", "24")}
SERIES = "2 2.6 3 4 5 6 8 10 12 16 20 24".split()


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


def formula(value, numbers):
    return eval(value, {"__builtins__": {}, "sqrt": math.sqrt}, numbers) if isinstance(value, str) else float(value)


def circle(x, r):
    return {"start": [x, r, 0], "mid": [x, -r, 0], "end": [x, r, 0]}


def bores_of(cuts, length):
    """The edges, floors and shoulders that coaxial bores leave in a post from x = 0 to `length`: cuts are (from, to, radius)."""
    stations = sorted({min(max(x, 0.0), length) for a, b, _ in cuts for x in (a, b)} | {0.0, length})
    at = lambda x: max((r for a, b, r in cuts if a - 1e-9 < x < b + 1e-9), default=0.0)
    middles = [(a + b) / 2 for a, b in zip(stations, stations[1:])]
    radii = [0.0, *map(at, middles), 0.0]
    circles, faces = [], []
    for x, before, after in zip(stations, radii, radii[1:]):
        if abs(before - after) < 1e-9:
            continue
        circles += [circle(x, r) for r in (before, after) if r]
        if 0 < x < length:
            faces.append((x, 1 if before < after else -1))      # material to the left of the face: it looks right
    return circles, faces


def built(code):
    """What SolidCraft would measure on the post of this code, worked out from the recipe, its row and the code reader's values."""
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    reply = READERS[design].parse(code)[0]
    commands = COMMANDS[design]
    of = lambda name: [c["params"] for c in commands if c["command"] == name]
    values = {p["name"]: p["expression"] for p in of("parameters.add")}
    row = next(p for p in of("config.row") if p["name"] == reply["configuration"])["values"]
    values.update({k.removeprefix("param:"): v for k, v in row.items() if k.startswith("param:")})
    values.update(reply["parameters"])
    numbers = {k: float(v) for k, v in values.items() if k not in ("part_type", "rest")}
    at = lambda v: formula(v, numbers)
    on = lambda c: not row.get("suppress:" + c["name"], False)
    points = [[at(y), at(z)] for y, z in of("sketch.line")[0]["points"]]
    length = at(of("solid.extrude")[0]["distance"])
    plane = lambda n, c: {"surface_type": "plane", "plane_normal": [float(v) for v in n], "centroid": [float(v) for v in c]}
    faces, edges, cuts, left = [], [], [], 0.0
    for (y1, z1), (y2, z2) in zip(points, points[1:] + points[:1]):
        y, z = (y1 + y2) / 2, (z1 + z2) / 2
        size = math.hypot(y, z)
        faces.append(plane([0, y / size, z / size], [length / 2, y, z]))
        edges += [{"start": [x, y1, z1], "mid": [x, y, z], "end": [x, y2, z2]} for x in (0, length)]
        edges.append({"start": [0, y1, z1], "mid": [length / 2, y1, z1], "end": [length, y1, z1]})
    faces += [plane([-1, 0, 0], [0, 0, 0]), plane([1, 0, 0], [length, 0, 0])]
    for c in filter(on, of("solid.cylinder")):
        start, r = at(c["base"][0]), at(c["diameter"]) / 2
        end = start + at(c["height"])
        if c["operation"] == "join":
            left = start
            assert abs(end) < 1e-9
            faces.append(plane([-1, 0, 0], [start, 0, 0]))
            edges += [circle(start, r), circle(end, r)]
        else:
            cuts.append((start, end, r))
    circles, inner = bores_of(cuts, length)
    edges += circles
    faces += [plane([side, 0, 0], [x, 0, 0]) for x, side in inner]
    threads = []
    for c in filter(on, of("solid.thread")):
        long = at(c["length"])
        if c["from"][0] > 0:
            start, stop = length - long, length
        else:
            start, stop = left, left + long
        threads.append({"designation": c["designation"], "axis": [1, 0, 0], "axis_point": [0, 0, 0], "start": start, "end": stop})
    lo = [left, min(p[0] for p in points), min(p[1] for p in points)]
    hi = [length, max(p[0] for p in points), max(p[1] for p in points)]
    return [{"name": "Post", "closed": True, "bbox": {"min": lo, "max": hi}}], faces, edges, threads


def moved(shape, move):
    """The same solid with every point and direction passed through `move`(vector, is a point)."""
    bodies, faces, edges, threads = copy.deepcopy(shape)
    box = bodies[0]["bbox"]
    ends = [move(box[k], True) for k in ("min", "max")]
    bodies[0]["bbox"] = {"min": [min(p) for p in zip(*ends)], "max": [max(p) for p in zip(*ends)]}
    for face in faces:
        face["plane_normal"], face["centroid"] = move(face["plane_normal"], False), move(face["centroid"], True)
    for edge in edges:
        for k in edge:
            edge[k] = move(edge[k], True)
    for t in threads:
        t["start"], t["end"] = (move([t[k], 0, 0], True)[0] for k in ("start", "end"))
    return bodies, faces, edges, threads


def mirrored(shape):
    """Left and right exchanged inside the same x range."""
    box = shape[0][0]["bbox"]
    turn = box["min"][0] + box["max"][0]
    return moved(shape, lambda p, point: [(turn if point else 0) - p[0], p[1], p[2]])


def failures(part, shape):
    part = GEN.parse(part) if isinstance(part, str) else part
    return [r[1] for r in checker.evaluate(part, *shape).rows if r[0] is False]


def listed(valid):
    lines = [(line.startswith("!"), line.lstrip("!").split("#")[0].strip()) for line in (GEN.dir / "codes.txt").read_text().splitlines()]
    return [code for refused, code in lines if code and refused != valid]


class Printed(unittest.TestCase):
    def test_the_small_posts(self):
        self.assertEqual({b: (r["lengths"].replace("|", " "), r["M"], r["depth"], r["C"]) for b, r in cat.SIZES["small"].items()}, SMALL)
        self.assertEqual({k: r["depth"] for k, r in cat.SHORT_STUD.items()}, {"5": "3", "6": "4"})

    def test_the_selectable_lengths(self):
        want = {b: ("|".join(x for x in ALL_L if lo <= int(x) <= hi), m, C[b]) for b, (lo, hi, m) in SELECTABLE.items()}
        self.assertEqual({b: (r["lengths"], r["M"], r["C"]) for b, r in cat.SIZES["selectable"].items()}, want)

    def test_the_configurable_sizes(self):
        self.assertEqual({b: (int(r["l_min"]), int(r["l_max"]), r["M"]) for b, r in cat.SIZES["length"].items()}, LENGTH)
        want = {b: (lo, hi, "|".join(SERIES[SERIES.index(first):SERIES.index(last) + 1])) for b, (lo, hi, first, last) in THREADS.items()}
        self.assertEqual({b: (int(r["l_min"]), int(r["l_max"]), r["threads"]) for b, r in cat.SIZES["threads"].items()}, want)
        for form in ("length", "threads"):
            self.assertEqual({b: r["C"] for b, r in cat.SIZES[form].items()}, C)

    def test_c_is_the_corner_distance_of_b(self):
        for form, table in cat.SIZES.items():
            for b, r in table.items():
                self.assertAlmostEqual(float(r["C"]), 2 * float(b) / math.sqrt(3), delta=.06, msg=(form, b))

    def test_the_types(self):
        names = {}
        for t, r in cat.TYPES.items():
            names.setdefault(r["form"], []).append(t)
        self.assertEqual({k: " ".join(v) for k, v in names.items()}, {
            "small": "SLCB BSLCB PSLCB", "stud": "SLCG BSLCG PSLCG", "selectable": "LSBRK PLSBRK SLSBRK",
            "length": "NLSFB LSFB PLSFB BLSFB SLSBFA ALSFB", "threads": "NLSBF LSBF PLSBF BLSBF SLSBF ALSBF"})
        for t, r in cat.TYPES.items():
            for column, form in (("threads_type", "threads"), ("configurable_type", "length")):
                if r[column]:
                    other = cat.TYPES[r[column]]
                    self.assertEqual((other["form"], other["material"], other["surface"]), (form, r["material"], r["surface"]), t)


class Readers(unittest.TestCase):
    def test_codes_txt_reads_the_same(self):
        for valid in (True, False):
            for code in listed(valid):
                self.assertEqual(python(code), solidcraft(code), code)
                self.assertEqual(python(code)[0], code if valid else None, code)

    def test_refusals_say_why(self):
        for code, text in (
                ("SLCB6-10", "B 6 mm is not listed"), ("BSLCB4-10", "only as SLCB and SLCG"), ("PSLCG5-10", "has B 5.5 only"),
                ("SLCB5-7", "listed: 5, 6, 8, 9, 10, 15, 20"), ("SLCG5.5-19", "17, 18, 20"), ("SLCB5-10-LKC", "no alteration is printed for SLCB"),
                ("SLCB5.5-12-M3-N3", "its thread is M3 for B 5.5"), ("LSBRK13-100.5", "it is offered as LSFB13-100.5"),
                ("SLSBRK13-100.5", "it is offered as SLSBFA13-100.5"), ("LSBRK7-201", "150"), ("LSBRK13-100-LKC", "configurable L it is LSFB"),
                ("LSBRK6-48-M3-N3", "chosen threads it is LSBF"), ("LSFB6-7.5", "8 to 100 mm"), ("LSFB6-42.3", "0.1 mm steps with LKC"),
                ("LSFB6-42.35-LKC", "0.1 mm steps with LKC"), ("ALSFB5-50", "not available in aluminum"), ("ALSBF5-50-M2-N2", "not available in aluminum"),
                ("LSFB10-200.5-LVC", "up to 200 mm"), ("LSFB10-150-LKC-LVC", "one alteration only"), ("LSFB10-150-ZC", "alteration ZC is not printed"),
                ("LSBF10-200", "with a fixed thread it is LSFB"), ("LSBF10-200-N4", "both needed"), ("LSBF6-15-M4-N4", "M x 2 + N x 2 = 16 mm"),
                ("LSBF10-200-M10-N6", "M 10 is not listed for B 10"), ("LSBF17-100-M4-N3", "N 3 is not listed for B 17"),
                ("LSBF5-50-MD2-ND2", "not available for B 5"), ("LSBF10-29.5-MD4-ND6", "M x 3 + N x 3 = 30 mm, with MD or ND"),
                ("LSBF10-25.5-M4-ND6", "M x 2 + N x 3 = 26 mm, with MD or ND"), ("LSBF10-25.5-MD6-N4", "M x 3 + N x 2 = 26 mm"), ("SLSFB10-100", "printed as SLSBFA"), ("NLSBRK10-100", "NLSFB"), ("BLSBRK10-100", "BLSFB"),
                ("ALSBRK10-100", "ALSFB"), ("LSFB648", "did you mean LSFB6-48?"), ("LSBF10-200-M4N6", "did you mean LSBF10-200-M4-N6?"),
                ("LSBF10-200-N6-M4", "ordering code"), ("LSFB06-48", "ordering code"), ("SLCG5", "ordering code")):
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertIn(text, python(code)[1] or "", code)

    def test_the_limits_are_offered(self):
        for code in ("LSBF6-16-M4-N4", "LSBF10-30-MD4-ND6", "LSFB10-200-LVC", "LSFB6-8", "LSFB6-100", "SLCB5.5-20", "LSBF10-30-MD4-N6"):
            self.assertEqual(python(code), (code, None))
            self.assertEqual(solidcraft(code), (code, None))

    def test_md_or_nd_deepens_its_own_end_only(self):
        """p.2209: the alteration changes M (or N) to three diameters; the other end keeps two."""
        for code, depths, meets in (("LSBF10-26-M4-ND6", (8, 18), True), ("LSBF10-29.5-MD4-N6", (12, 12), False),
                                    ("LSBF10-26-MD6-N4", (18, 8), True)):
            self.assertEqual(python(code), (code, None))
            self.assertEqual(solidcraft(code), (code, None))
            part = GEN.parse(code)
            self.assertEqual((part.m_depth, part.n_depth, part.meets), (*depths, meets), code)
            self.assertEqual(failures(code, built(code)), [], code)
            self.assertNotEqual(failures(code, mirrored(built(code))), [], code)

    def test_the_page_examples_and_other_spellings(self):
        for code, want in (("BSLCB 5.5-12", "BSLCB5.5-12"), ("SLCG 5-20", "SLCG5-20"), ("LSBRK13-100", "LSBRK13-100"), ("LSFB6-48", "LSFB6-48"),
                           ("LSBF10-200-M4-N6", "LSBF10-200-M4-N6"), ("LSFB6-42-LKC", "LSFB6-42-LKC"), ("lsbf10-200-m4-n6-lkc", "LSBF10-200-M4-N6-LKC"),
                           ("LSBF10-200-MD6-ND6", "LSBF10-200-MD6-ND6"), ("LSFB6-48.0", "LSFB6-48"), ("LSBRK13-100.0", "LSBRK13-100")):
            self.assertEqual(python(code), (want, None))
            self.assertEqual(solidcraft(code), (want, None))

    def test_every_size_at_its_limits_reads_the_same(self):
        for typ, info in cat.TYPES.items():
            for b, r in cat.SIZES[info["form"]].items():
                ends = r["lengths"].split("|") if "lengths" in r else [r["l_min"], r["l_max"]]
                for length in (ends[0], ends[-1], str(int(ends[-1]) + 1), str(int(ends[0]) - 1)):
                    tail = "-M{0}-N{0}".format(r["threads"].split("|")[0]) if info["form"] == "threads" else ""
                    code = f"{typ}{b}-{length}{tail}"
                    self.assertEqual(python(code), solidcraft(code), code)

    def test_manifest_examples(self):
        for match in tomllib.loads((GEN.dir / "generator.toml").read_text())["declares"]["matches"]:
            pattern = re.compile(match["pattern"], re.I)
            for code in match["examples"]:
                self.assertRegex(code, pattern)
                self.assertEqual(rhai_reader.read(GEN.dir, code), (match["generator"], None), code)
            for code in match["negative_examples"]:
                self.assertNotRegex(code, pattern)
            for code in listed(True):
                design = rhai_reader.read(GEN.dir, code)[0]
                self.assertEqual(bool(pattern.match(code)), design == match["generator"], code)

    def test_the_stated_tolerance(self):
        for code, want in (("SLCB4-5", "0.1"), ("LSFB12-300", "0.1"), ("LSFB12-300.5", "0.3"), ("LSFB24-700", "0.4"), ("LSFB12-300-LKC", "0.05"),
                           ("LSFB12-400-LKC", "0.1"), ("LSFB24-700-LKC", "0.15"), ("LSFB12-300.2-LKC", None), ("LSBRK13-100", "0.1")):
            design = rhai_reader.read(GEN.dir, code)[0]
            got = READERS[design].parse(code)[0]["properties"].get("l_tolerance")
            self.assertEqual(got, want and f"+/-{want} mm", code)


class Shape(unittest.TestCase):
    def test_recipes_are_well_formed(self):
        for folder in (GEN.dir / "parametric").iterdir():
            self.assertEqual(recipe_static.check(folder), [], folder.name)
            self.assertEqual(rhai_static.check((folder / "generator.rhai").read_text()), [], folder.name)

    def test_the_recipe_passes_its_check_for_every_code(self):
        for code in listed(True):
            self.assertEqual(failures(code, built(code)), [], code)

    def test_the_mirror_image_fails(self):
        for code in ("SLCG5.5-12", "SLCG5-20", "LSBF10-200-M4-N6", "LSBF5-40-M2.6-N2", "LSBF10-25-M3-N5", "LSBF10-200-MD4-N4"):
            self.assertNotEqual(failures(code, mirrored(built(code))), [], code)

    def test_a_hexagon_turned_by_30_degrees_fails(self):
        for code in ("SLCG5.5-12", "LSFB6-48"):
            self.assertIn("B/2, axis to the +Y flat", failures(code, moved(built(code), lambda p, _: [p[0], -p[2], p[1]])))

    def test_swapped_letters_fail(self):
        for code, pairs in (("LSBF10-200-M4-N6", (("b", "length"), ("b", "c"), ("m", "n"), ("m_depth", "n_depth"))),
                            ("SLCG5.5-12", (("stud", "length"), ("b", "c"), ("stud", "b"), ("n_depth", "length")))):
            shape, part = built(code), GEN.parse(code)
            for one, two in pairs:
                wrong = copy.copy(part)
                setattr(wrong, one, getattr(part, two))
                setattr(wrong, two, getattr(part, one))
                self.assertNotEqual(failures(wrong, shape), [], (code, one, two))

    def test_another_post_fails(self):
        for code, other in (("LSFB6-48", "LSFB6-48.5"), ("LSFB6-12", "LSFB6-12.5"), ("SLCG5-6", "SLCG5-8"), ("LSFB10-50", "LSFB12-50"),
                            ("LSBF10-60-MD4-ND6", "LSBF10-60-M4-N6"), ("LSBF5-40-M2-N2.6", "LSBF5-40-M2-N2"), ("SLCB5-20", "SLCG5-20"),
                            ("LSBF13-60-M8-N10", "LSBF13-60-M10-N10")):
            self.assertNotEqual(failures(code, built(other)), [], code)
            self.assertNotEqual(failures(other, built(code)), [], other)

    def test_the_short_stud_posts_follow_the_note(self):
        for code, depth in (("SLCG4-5", 3), ("SLCG5.5-5", 3), ("SLCG5.5-6", 4), ("SLCG4-7", 5), ("SLCG5.5-7", 6), ("SLCG5-8", 5)):
            part = GEN.parse(code)
            self.assertEqual((part.stud, part.n_depth, part.m_depth), (depth, depth, 0), code)
            self.assertEqual(built(code)[0][0]["bbox"]["min"][0], -depth, code)

    def test_open_from_end_to_end_when_the_depths_meet(self):
        for code, meets in (("LSFB6-12", True), ("LSFB6-12.5", False), ("SLCB5.5-12", True), ("SLCB5.5-13", False), ("LSBRK8-20", True),
                            ("LSBF10-25-M5-N5", False), ("LSBF13-36-M8-N10", True), ("LSBF13-54-MD8-ND10", True)):
            self.assertEqual(GEN.parse(code).meets, meets, code)
        for code in ("LSBF13-36-M8-N10", "LSBF13-36-M10-N8"):       # the smaller bore opens into the larger one
            self.assertEqual(failures(code, built(code)), [])
            params = READERS["slcb-tapped-post"].parse(code)[0]["parameters"]
            low, high = sorted((params["bore_m"] - params["tap_m"], params["bore_n"] - params["tap_n"]))
            self.assertEqual((low, high), (0, 1), code)

    def test_unprinted_values_are_gaps(self):
        rows = checker.evaluate(GEN.parse("SLCG5-20"), *built("SLCG5-20")).rows
        gaps = {r[1] for r in rows if r[0] == "GAP"}
        self.assertEqual(gaps, {"tap drill diameter", "drill beyond the thread depth", "end chamfers of the hexagon", "chamfer at the stud tip",
                                "neck under the stud thread", "M2.6 thread, no thread feature"})

    def test_a_thread_too_far_from_the_hexagon_fails(self):
        shape, part = built("SLCG5.5-12"), GEN.parse("SLCG5.5-12")
        shape[3][0]["end"] -= .5
        self.assertEqual(failures(part, shape), ["stud thread, left: ends at most 1 mm from the hexagon"])

    def test_the_saved_post_takes_every_row(self):
        """A row is switched to on the B the recipe ends with: a bore wider than that breaks the flats and loses the tapped face."""
        for design, commands in COMMANDS.items():
            final = {c["params"]["name"]: c["params"]["expression"] for c in commands if c["command"] in ("parameters.add", "parameters.change")}
            drills = [float(v) for c in commands if c["command"] == "config.row"
                      for k, v in c["params"]["values"].items() if k.startswith("param:drill_")]
            self.assertLess(max(drills, default=0), float(final["b"]), design)
            self.assertEqual(final["rest"].split("-")[0], final["b"], design)

    def test_every_thread_is_picked_on_a_wall_of_its_own_size(self):
        """Replays the recipe: at each solid.thread the picked point lies on the bore or stud that exists there, of that thread's drill."""
        for design, commands in COMMANDS.items():
            numbers, features, off, count = {}, {}, set(), 0
            for c in commands:
                p = c["params"]
                if c["command"] in ("parameters.add", "parameters.change") and p["name"] not in ("part_type", "rest"):
                    numbers[p["name"]] = float(p["expression"])
                    if "drill_m" in numbers:
                        widest = max(v for k, v in numbers.items() if k.startswith("drill_"))
                        self.assertLess(widest, numbers["b"], (design, "a bore wider than the post on the way to a thread", dict(numbers)))
                elif c["command"] == "solid.cylinder":
                    features[p["name"]] = p
                elif c["command"] == "timeline.suppress":
                    (off.add if p["suppressed"] else off.discard)(p["feature"])
                elif c["command"] == "solid.thread":
                    x, r, z = p["faces"][0]["point"]
                    self.assertTrue(all(isinstance(v, (int, float)) for v in (x, r, z, *p["from"])), p["name"])
                    size = float(p["designation"][1:])
                    self.assertEqual(numbers["thread_n" if p["name"].startswith("TapN") else "thread_m"], size)
                    walls = []
                    for name, f in features.items():
                        start = formula(f["base"][0], numbers)
                        if name not in off and start < x < start + formula(f["height"], numbers) and abs(formula(f["diameter"], numbers) / 2 - r) < 1e-9:
                            walls.append(name)
                    self.assertEqual(len(walls), 1, (p["name"], walls))
                    self.assertGreater(abs(p["from"][0]), 1000)
                    self.assertEqual(p["from"][0] > 0, walls[0] in ("BoreN", "BoreRight"), p["name"])
                    self.assertEqual(p["extent"], "length")
                    count += 1
            self.assertEqual(count, 33 if design == "slcb-tapped-post" else 4)


if __name__ == "__main__":
    unittest.main()
