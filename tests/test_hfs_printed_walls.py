"""MISUMI HFS extrusions: every printed wall, chamber, core and web is measured on the part's faces. The section of every profile passes at both shape
revisions, and each wall moved by 0.1 mm fails its own row. No SolidCraft needed: the faces are those of the section, as model.faces reports them."""
import math, os, re, sys, types, unittest
from unittest.mock import patch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "vendors", "misumi", "hfs", "extrusion")
sys.path.insert(0, ROOT)
sys.path.insert(0, GEN)
from tests import rhai_reader, shape_revision as rev
with patch.dict(sys.modules, {"pypdf": types.SimpleNamespace(PdfReader=None), "pypdf.generic": types.SimpleNamespace(ContentStream=None)}):
    from src import check, profiles as pr
from runtime.check import Rows
from runtime.table import read_csv

DESIGN = "vendors/misumi/hfs/extrusion/parametric/hfs-other-shapes"
CORRECTED = {"60120", "50100", "606030"}                 # the sizes whose released walls were not the printed ones (beyond 0.005)
# printed sizes with no inner wall of their own to add: the slot, core, leg and bore rows measure all their numbers (checked below)
COVERED = {"2020", "2040", "4080", "2525", "2550", "3030", "45A20", "60A20"}


def section(p):
    """The boundary of a profile's section: lines (L, p, q) and arcs (A, center, radius, ...)."""
    if p.free:
        return [s for lp in (pr.milled_free(p) if p.mill_axis else pr.free_of(p)).loops.values() for s in lp]
    out = list(pr.milled_outer(p)[1] if p.mill_axis else pr._outer_segs(p))
    for lp in pr.hollow_loops(p) + pr.pocket_loops(p) + pr.lobe_loops(p):
        out += lp
    out += pr.cross_loop(p)
    for cy in p.void_at if p.void else ():
        o = [v[:2] for v in pr.void_outline(p, cy)]
        out += [("L", a, b) for a, b in zip(o, o[1:] + o[:1])]
    return out


def recipe(key, revision):
    """The lines the recipe draws for a free section at a shape revision. A text such as `a1.end` is a point of an entity drawn before."""
    cmds = rev.at(rev.commands(DESIGN), revision)
    i = next(j for j, c in enumerate(cmds) if c["command"] == "sketch.create" and c["params"]["name"] == "Profile" + key)
    ends, count, out = {}, {"l": 0, "a": 0}, []

    def point(v):
        if isinstance(v, str):
            name, which = v.split(".")
            return ends[name][which == "end"]
        return tuple(float(x) for x in v)

    def add(kind, a, b):
        count[kind] += 1; ends[f"{kind}{count[kind]}"] = (a, b)

    for c in cmds[i + 1:]:
        p = c["params"]
        if c["command"] == "sketch.finish":
            return out
        if c["command"] == "sketch.line":
            q = [point(v) for v in p.get("points") or (p["start"], p["end"])]
            q += q[:1] if p.get("closed") else []
            for a, b in zip(q, q[1:]):
                add("l", a, b); out.append(("L", a, b))
        elif c["command"] == "sketch.arc.three_point":
            add("a", point(p["start"]), point(p["end"]))


def faces(segs):
    """What model.faces says of the side faces: normal and centroid of a plane, axis, origin and radius of a cylinder."""
    out = []
    for s in segs:
        if s[0] == "A":
            out.append({"cylinder": {"radius": s[2], "origin": [0.0, *s[1]], "axis": [1.0, 0.0, 0.0]}})
        elif math.dist(s[1], s[2]) > 1e-9:
            (y0, z0), (y1, z1) = s[1], s[2]; d = math.dist(s[1], s[2])
            out.append({"plane_normal": [0.0, (z1 - z0) / d, -(y1 - y0) / d], "centroid": [250.0, (y0 + y1) / 2, (z0 + z1) / 2]})
    return out


def rows(p, fs, revision=check.SHAPE_REVISION):
    R = Rows(); check.wall_rows(R, p, fs, revision)
    return R.rows


def picked(f, p, n):
    """Is this face a piece of the wall face at p, square to n?"""
    c = f.get("centroid")
    return bool(c) and abs(abs(f["plane_normal"][1] * n[0] + f["plane_normal"][2] * n[1]) - 1) < 1e-6 and \
        abs((c[1] - p[0]) * n[0] + (c[2] - p[1]) * n[1]) < 0.6 and abs((c[2] - p[1]) * n[0] - (c[1] - p[0]) * n[1]) < 4.5


def line(r):
    """A straight row of data/shape.csv: its point nearest the origin and its normal."""
    a, b = math.radians(float(r["a"])), float(r["b"])
    return (b * math.cos(a), b * math.sin(a)), (math.cos(a), math.sin(a))


def at_a_printed_face(key, ln):
    """Is this line one of the two faces of a wall row, square to the row's dimension?"""
    at, n = ln
    for what, a, b, *_ in check.PRINTED_WALLS[key]:
        d = math.dist(a, b)
        if abs(abs((b[0] - a[0]) * n[0] + (b[1] - a[1]) * n[1]) / d - 1) < 1e-6 and \
                any(abs((q[0] - at[0]) * n[0] + (q[1] - at[1]) * n[1]) < 1e-6 for q in (a, b)):
            return True
    return False


class PrintedWalls(unittest.TestCase):
    def test_every_profile_passes(self):
        for k, p in pr.P.items():
            with self.subTest(profile=k):
                got = rows(p, faces(section(p)))
                self.assertEqual([r[:5] for r in got if r[0] is not True], [])
                self.assertEqual(len({r[1] for r in got}), len(got), "two rows with one name")
                self.assertEqual(not got, p.skey in COVERED)

    def test_the_recipe_passes_at_both_revisions(self):
        """New input has the revision the code reader passes; a saved part without the parameter has the recipe's default 1 and keeps the released walls."""
        cmds = rev.commands(DESIGN)
        default = next(int(c["params"]["expression"]) for c in cmds if c["command"] == "parameters.add" and c["params"]["name"] == "shape_revision")
        reader = rhai_reader.readers(GEN)["hfs-other-shapes"]
        passed = int(reader.parse("HFS6-50100-500")[0]["parameters"]["shape_revision"])
        self.assertEqual((default, passed), (1, check.SHAPE_REVISION))
        for k, p in pr.P.items():
            if not p.free or p.mill_axis or k == "R2020":                             # the R2020's one printed wall lies between arcs
                continue
            for r in (default, passed):
                with self.subTest(profile=k, revision=r):
                    self.assertEqual([x[:5] for x in rows(p, faces(recipe(k, r)), r) if x[0] is not True], [])

    def test_the_released_walls_are_not_the_printed_ones(self):
        self.assertEqual({k for k, _ in check.RELEASED_WALLS}, CORRECTED)
        for k in CORRECTED:
            names = {what for q, what in check.RELEASED_WALLS if q == k}
            self.assertEqual({r[1] for r in rows(pr.P[k], faces(recipe(k, 1))) if r[0] is False}, names, k)        # a released wall is no new part's wall
            self.assertEqual({r[1] for r in rows(pr.P[k], faces(recipe(k, 2)), 1) if r[0] is False}, names, k)     # and the other way round
            self.assertTrue(all("the catalog prints" in r[6] for r in rows(pr.P[k], faces(recipe(k, 1)), 1) if r[1] in names))

    def test_each_wall_moved_by_a_tenth_fails_its_row(self):
        """Every piece of both faces of every wall, 0.1 mm either way, at the newest revision and at revision 1."""
        for k, p in pr.P.items():
            sets = [(faces(section(p)), check.SHAPE_REVISION)]
            if k in CORRECTED:
                sets.append((faces(recipe(k, 1)), 1))
            for fs, r in sets:
                for what, a, b, *_ in check.PRINTED_WALLS.get(p.skey, []):
                    d = math.dist(a, b); n = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
                    for end in (a, b):
                        pieces = [i for i, f in enumerate(fs) if picked(f, end, n)]
                        self.assertTrue(pieces, (k, what))
                        for i in pieces:
                            for by in (-0.1, 0.1):
                                with self.subTest(profile=k, revision=r, wall=what, by=by):
                                    c = fs[i]["centroid"]
                                    moved = fs[:i] + [{**fs[i], "centroid": [c[0], c[1] + by * n[0], c[2] + by * n[1]]}] + fs[i + 1:]
                                    self.assertIs(next(x[0] for x in rows(p, moved, r) if x[1] == what), False)

    def test_the_pocket_arc_of_an_efs6_chamber_is_not_a_wall(self):
        """SolidCraft reports the R1.8 pocket in a chamber's roof and floor with a normal square to the wall and a centroid off it: 9.3915 from the
        chamber's center on 0.69.1 (the arc's own centroid), 9.1786 on 0.55.0 and 0.57.0 (the height of its ends), against the wall at 9."""
        p = pr.P["E30300"]; fs = faces(section(p))
        arcs = [f["cylinder"] for f in fs if "cylinder" in f and abs(f["cylinder"]["radius"] - 1.8) < 1e-6]
        self.assertEqual(len(arcs), 18)                                        # nine chambers 30 apart, a pocket up and down
        for by in (0.1786, 0.3915):
            pockets = []
            for c in arcs:
                z = c["origin"][2]; mid = 30 * round(z / 30); side = math.copysign(1.0, z - mid)
                pockets.append({"cylinder": c, "plane_normal": [0.0, 0.0, 1.0], "centroid": [250.0, 0.0, mid + side * (9.0 + by)]})
            self.assertEqual([r[1] for r in rows(p, fs + pockets) if r[0] is False], [])

    def test_a_missing_face_fails(self):
        fs = faces(section(pr.P["50100"]))
        gone = [f for f in fs if not picked(f, (1.0, 7.0), (0.0, 1.0))]
        self.assertEqual([r[1] for r in rows(pr.P["50100"], gone) if r[0] is False], ["central chamber, narrow middle"])

    def test_the_arc_wall_moved_by_a_tenth_fails(self):
        p = pr.P["R2020"]; fs = faces(section(p))
        for i, f in enumerate(fs):
            if "cylinder" in f and round(f["cylinder"]["radius"], 3) in (14.0, 15.0):
                for dr, dy in ((0.1, 0.0), (-0.1, 0.0), (0.0, 0.1)):
                    c = f["cylinder"]
                    moved = fs[:i] + [{"cylinder": {**c, "radius": c["radius"] + dr, "origin": [0.0, c["origin"][1] + dy, c["origin"][2]]}}] + fs[i + 1:]
                    self.assertEqual([r[0] for r in rows(p, moved)], [False], (f, dr, dy))

    def test_each_boss_of_the_60120_is_measured(self):
        """Eight bosses: the flat web's area and center and the inner side walls. A web end, or a side wall, moved by 0.1 fails the bosses it bounds."""
        p = pr.P["60120"]; at = check.web_faces_60120(p); fs = faces(section(p)); L = 500.0
        web = [next(i for i, f in enumerate(fs) if "centroid" in f and abs(f["centroid"][2] - z) < 1e-6 and abs(f["centroid"][1]) < 1e-6) for z in at]
        self.assertEqual(len(at), 4)

        def bosses(fs, areas):
            R = Rows(); check.boss_rows(R, p, fs, areas, L)
            return [r[0] for r in R.rows]
        self.assertEqual(bosses(fs, [18.0 * L] * 4), [True] * 8)
        for k in range(4):
            for side, sx in enumerate((1, -1)):
                for by in (-0.1, 0.1):                                                 # one end of one web face moved: its center moves by half of it
                    c = fs[web[k]]["centroid"]
                    moved = fs[:web[k]] + [{**fs[web[k]], "centroid": [c[0], c[1] + sx * by / 2, c[2]]}] + fs[web[k] + 1:]
                    self.assertEqual(bosses(moved, [(18.0 + (by if i == k else 0.0)) * L for i in range(4)]), [i != 2 * k + side for i in range(8)])
        walls = [i for i, f in enumerate(fs) if "centroid" in f and abs(abs(f["centroid"][1]) - 19.0) < 1e-6 and abs(f["plane_normal"][1]) > 0.999 and abs(f["centroid"][2]) < 21]
        self.assertEqual(len(walls), 8)
        for i in walls:
            c = fs[i]["centroid"]
            self.assertIn(False, bosses(fs[:i] + [{**fs[i], "centroid": [c[0], c[1] + 0.1, c[2]]}] + fs[i + 1:], [18.0 * L] * 4))

    def test_the_three_walls_the_second_reader_found(self):
        got = {k: {(r[2], r[3], r[5]) for r in rows(pr.P[k], faces(section(pr.P[k])))} for k in ("50100", "100100")}
        self.assertIn(("14", "14.0000", "S36 p.579 '14'"), got["50100"])
        self.assertIn(("5", "5.0000", "S36 p.579 '5'"), got["50100"])
        self.assertIn(("5", "5.0000", "S36 p.579 '5'"), got["100100"])

    def test_the_web_is_cited_as_printed_only_where_its_drawing_prints_it(self):
        """2014 p.2-573 to 2-579 and 2019 US p.2724 to 2731: the inclined 2 stands on the 3090 and the 6090 drawings only."""
        web = [r for r in read_csv(pr.DATA / "shape.csv") if r["kind"] == "F" and r["b"] == "web" and pr.P[r["profile"]].series == 6]
        self.assertEqual({r["profile"] for r in web if r["status"] == "labelled"}, {"3090", "6090"})
        self.assertEqual(sum(r["status"] == "measured" for r in web), 54)

    def test_every_row_names_its_page_and_its_number(self):
        for k, ws in [*check.PRINTED_WALLS.items(), *((k, [w]) for k, w in check.PRINTED_ARC_WALLS.items())]:
            for w in ws:
                printed, src = w[-2:]
                self.assertRegex(src, r"^S\d+ p\.\d+", (k, w[0]))
                self.assertIn(f"'{printed:g}'", src, (k, w[0]))

    def test_every_wall_line_marked_as_printed_is_an_end_of_a_row(self):
        """Each straight inner boundary that data/shape.csv calls labeled is one of the two faces of a wall row, or of the core 8 row of the 404020 shapes.
        The mirror image of such a face counts when its note says so: the catalog prints a number once and draws the same wall on the other sides."""
        for r in read_csv(pr.DATA / "shape.csv"):
            if r["loop"] == "outer" or r["kind"] != "L" or r["status"] != "labelled":
                continue
            if r["profile"].endswith("404020") and float(r["a"]) == 0:
                continue                                                           # free_probes: slot floor to cavity wall, printed 8
            if at_a_printed_face(r["profile"], line(r)):
                continue
            self.assertIn("drawn the same here", r["note"], (r["profile"], r["loop"], r["seq"]))
            (y, z), (c, s) = line(r)
            images = [((y * i, z * j), (c * i, s * j)) for i in (1, -1) for j in (1, -1)]
            if r["profile"] == "6060":                                             # square: the same on all four sides
                images += [(q[::-1], n[::-1]) for q, n in images]
            self.assertTrue(any(at_a_printed_face(r["profile"], im) for im in images), (r["profile"], r["loop"], r["seq"]))

    def test_no_boundary_at_a_printed_number_is_called_measured(self):
        """The other way round: a line at an end of a wall row, the web of the 3090 and 6090, and an arc of a printed bore are cited as printed."""
        bores = {k: {b[2] / 2 for b in p.loop_bores} for k, p in pr.P.items()}
        bores["5050"] = {3.4}; bores["R2020"] = {1.65}                             # the printed O6.8 and O3.3, drawn as part of a loop
        seen = {"L": 0, "F": 0, "C": 0}
        for r in read_csv(pr.DATA / "shape.csv"):
            k = r["profile"]
            if r["loop"] == "outer":
                continue
            printed = (r["kind"] == "L" and k in check.PRINTED_WALLS and at_a_printed_face(k, line(r))) or \
                (r["kind"] == "F" and k in ("3090", "6090")) or (r["kind"] == "C" and float(r["c"]) in bores[k])
            if printed:
                seen[r["kind"]] += 1
                self.assertEqual(r["status"], "labelled", (k, r["loop"], r["seq"], r["note"]))
        self.assertEqual((seen["F"], seen["C"]), (20, 29))
        self.assertGreater(seen["L"], 40)


if __name__ == "__main__":
    unittest.main()
