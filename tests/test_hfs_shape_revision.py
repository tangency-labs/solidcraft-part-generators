"""MISUMI HFS extrusions, shape revision 2 (0.20.0): a saved part keeps the released shape, a new one gets the printed slot-floor grooves and walls, and the
recipe draws what the checker expects from the data. No SolidCraft needed (tools/rebuild-check proves the same on saved designs)."""
import math, os, re, sys, types, unittest
from unittest.mock import patch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "vendors", "misumi", "hfs", "extrusion")
sys.path.insert(0, ROOT)
sys.path.insert(0, GEN)
from tests import rhai_reader, shape_revision as rev
with patch.dict(sys.modules, {"pypdf": types.SimpleNamespace(PdfReader=None), "pypdf.generic": types.SimpleNamespace(ContentStream=None)}):
    from src import check, common, ext, free, profiles as pr, proof
from runtime import spelling
from runtime.check import Rows
from runtime.table import read_csv

DESIGN = "vendors/misumi/hfs/extrusion/parametric/hfs-other-shapes"
LAST = "E30300"                                                                    # the last configuration row of the released recipe
RELEASED = "7dd2e012f83e952d665988c253b22c25140d5ea506c2c353fdc524168aff40c1"       # the recipe of 0.17.3 to 0.19.2
SHAPE_NO = {"3030": 7, "3060": 8, "3090": 9, "30120": 10, "6060": 11, "6090": 12, "60120": 13, "5050": 14, "50100": 15, "100100": 16, "606030": 17, "E30300": 28}
WALLS = ("60120", "5050", "50100", "606030", "E30300")
OWN = ("60120", "5050", "50100", "606030", "E30300")  # sizes whose revision 2 is its own sketch and extrusion with plain numbers, not numbers switched inside one sketch
V057_5050 = "31649ff053408ee074374aa46a68fd93ad6ec0b414edabaa99fd6226acedeab2"     # Profile5050 of v0.5.7: SHA-256 of its commands


def profile(key, revision):
    return f"Profile{key}R2" if key in OWN and revision >= 2 else "Profile" + key


def flat(key):
    return rev.without_grooves(pr, key)


def sketch(cmds, name):
    i = next(j for j, c in enumerate(cmds) if c["command"] == "sketch.create" and c["params"]["name"] == name)
    return cmds[i:next(j for j in range(i, len(cmds)) if cmds[j]["command"] == "sketch.finish")]


def below(poly, level):
    """Area of the part of a polygon with v < level."""
    out = []
    for (u0, v0), (u1, v1) in zip(poly, poly[1:] + poly[:1]):
        if v0 <= level:
            out.append((u0, v0))
        if (v0 < level) != (v1 < level):
            k = (level - v0) / (v1 - v0); out.append((u0 + k * (u1 - u0), level))
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(out, out[1:] + out[:1]))) / 2


def faces(loops):
    """What model.faces says of the planar side faces of a section: a normal and a centroid each."""
    out = []
    for s in (x for lp in loops.values() for x in lp if x[0] == "L"):
        (y0, z0), (y1, z1) = s[1], s[2]; d = math.hypot(y1 - y0, z1 - z0)
        if d > 1e-9:
            out.append({"plane_normal": [0.0, (z1 - z0) / d, -(y1 - y0) / d], "centroid": [250.0, (y0 + y1) / 2, (z0 + z1) / 2]})
    return out


def us(text):
    """The code reader still writes some words the British way; everything else must be the same."""
    return re.sub(r"[A-Za-z]+", lambda m: spelling.FORMS.get(m.group(), m.group()), text)


def read(code):
    """The code reader's reply: configuration, parameters and properties."""
    for r in rhai_reader.readers(GEN).values():
        got = r.parse(code)
        if got is not None and got[1] is None:
            return got[0]
    raise AssertionError(f"{code} is refused: {rhai_reader.read(GEN, code)[1]}")


class SavedParts(unittest.TestCase):
    def setUp(self):
        self.cmds = rev.commands(DESIGN)

    def test_revision_1_is_the_released_recipe(self):
        """0.20.1 moved the start point of the right threads for every part (test_right_threads_start_beyond_half_of_every_length)."""
        cmds = rev.released(self.cmds, LAST)
        for c in cmds:
            if c["command"] == "solid.thread" and c["params"]["name"].startswith("TapR"):
                c["params"]["from"][0] -= 1100
            if c["command"] == "config.rule":                                      # revision 2's own 5050 body switches the released threads off
                for r in c["params"]["rules"]:
                    cond = r["condition"].get("condition", r["condition"])
                    if "conditions" in cond:
                        cond["conditions"] = [x for x in cond["conditions"] if x != {"type": "parameter", "parameter": "shape_revision", "operator": "le", "expression": "1"}]
        self.assertEqual(rev.digest(cmds), RELEASED)

    def test_right_threads_start_beyond_half_of_every_length(self):
        """SolidCraft starts a thread at the bore end nearest to `from`. From 1000 mm, the right thread of a bar over 2000 mm went to its left end."""
        for design in ("hfs-extrusion", "hfs-other-shapes"):
            cmds = rev.commands(DESIGN.rsplit("/", 1)[0] + "/" + design)
            starts = {c["params"]["from"][0] for c in cmds if c["command"] == "solid.thread" and c["params"]["name"].startswith("TapR")}
            self.assertEqual(starts, {2100}, design)
            self.assertEqual([c["params"]["expression"] for c in cmds if c["command"] == "parameters.add" and c["params"]["name"] == "length"], ["1000"])   # longer bases make SolidCraft refuse the 5050 profile

    def test_the_moved_5050_bores_have_exact_points(self):
        """SolidCraft 0.55.0 and 0.57.0 refuse the body when these arcs move to points rounded to seven decimals."""
        want = []
        for s in (x for lp in pr.free_of(pr.P["5050"]).loops.values() for x in lp):
            want += [s[1], s[2]] if s[0] == "L" else [(s[1][0] + s[2] * math.cos(s[3] + f * s[4]), s[1][1] + s[2] * math.sin(s[3] + f * s[4])) for f in (0, .5, 1)]
        n = 0
        for c in sketch(self.cmds, "Profile5050R2"):
            p = c["params"]
            for q in [q for q in p.get("points", []) if isinstance(q, list)] + [p[k] for k in ("start", "end", "through") if isinstance(p.get(k), list)]:
                if min(math.hypot(q[0] - e[0], q[1] - e[1]) for e in want) < 1e-11:
                    n += 1
        was = [q for c in sketch(self.cmds, "Profile5050") for q in self.points(c)]
        now = [q for c in sketch(self.cmds, "Profile5050R2") for q in self.points(c)]
        moved = [b for a, b in zip(was, now) if a != b]
        for q in moved:
            self.assertLess(min(math.hypot(q[0] - e[0], q[1] - e[1]) for e in want), 1e-11, q)
        self.assertEqual((len(was), len(now), len(moved) >= 78, n >= len(moved)), (len(now), len(was), True, True))

    @staticmethod
    def points(c):
        p = c["params"]
        return [q for q in p.get("points", []) if isinstance(q, list)] + [p[k] for k in ("start", "end", "through") if isinstance(p.get(k), list)]

    def test_revision_1_of_the_5050_is_drawn_with_plain_numbers_as_in_v057(self):
        """Points written as if(ge(shape_revision, ...)) changed the body of a saved part even at the released numbers; SolidCraft 0.55.0 and 0.57.0 refused the 4000 mm bar."""
        for k in OWN:
            self.assertNotIn("shape_revision", str(sketch(self.cmds, "Profile" + k) + sketch(self.cmds, f"Profile{k}R2")), k)
        self.assertEqual(rev.digest(sketch(self.cmds, "Profile5050")), V057_5050)

    def test_revision_2_of_the_5050_is_its_own_body_under_the_same_name(self):
        for k in OWN:
            made = {c["params"]["name"]: c["params"] for c in self.cmds if c["command"] == "solid.extrude" and c["params"]["name"].startswith("Extrusion" + k)}
            self.assertEqual({n: p["body_name"] for n, p in made.items()}, {"Extrusion" + k: "Extrusion" + k, f"Extrusion{k}R2": "Extrusion" + k})
            old = [c["params"] for c in self.cmds if c["command"] == "solid.thread" and c["params"]["name"].startswith((f"TapL{k}_", f"TapR{k}_"))]
            new = [c["params"] for c in self.cmds if c["command"] == "solid.thread" and c["params"]["name"].startswith((f"TapL{k}R2_", f"TapR{k}R2_"))]
            self.assertEqual([{**t, "name": t["name"].replace(k, k + "R2")} for t in old], new)
            rules = {r["effect"]["feature"]: r["condition"] for c in self.cmds if c["command"] == "config.rule" for r in c["params"]["rules"]
                     if r["effect"]["type"] == "drive_suppression" and r["id"].endswith("-on")}
            for t in old + new + [made["Extrusion" + k], made[f"Extrusion{k}R2"]]:
                want = ("ge", "2") if "R2" in t["name"] else ("le", "1")
                got = [(c["operator"], c["expression"]) for c in rules[t["name"]]["conditions"] if c["parameter"] == "shape_revision"]
                self.assertEqual(got, [want], t["name"])

    def test_the_default_is_1_and_no_row_sets_the_parameter(self):
        add = [c["params"] for c in self.cmds if c["command"] == "parameters.add" and c["params"]["name"] == "shape_revision"]
        self.assertEqual([p["expression"] for p in add], ["1"])
        conf = next(c for c in self.cmds if c["command"] == "config.configure")["params"]["params"]
        self.assertNotIn("shape_revision", conf)
        for c in self.cmds:
            if c["command"] == "config.row":
                self.assertNotIn("param:shape_revision", c["params"]["values"], c["params"]["name"])

    def test_what_is_added_after_the_rows_stays_off_at_revision_1(self):
        """Row ids follow from the order of the features, so nothing new may come before the last row; and every new feature is off unless its rule turns it on."""
        new = rev.added(self.cmds, LAST)
        self.assertEqual([c for c in new if c["command"] in ("config.row", "config.configure", "parameters.add")], [])
        made = [c["params"]["name"] for c in new if c["command"] in ("sketch.create", "solid.extrude", "solid.thread")]
        state = {}                                                                  # the last suppression each feature is given
        for c in new:
            if c["command"] == "timeline.suppress":
                state[c["params"]["feature"]] = c["params"]["suppressed"]
        self.assertEqual(sorted(made), sorted(f for f, off in state.items() if off))
        self.assertEqual(sorted(f for f, off in state.items() if not off), sorted("Extrusion" + k for k in OWN))   # switched off to reuse the body name, then back
        rules = [r for c in new if c["command"] == "config.rule" for r in c["params"]["rules"]]
        replaced = [f + k for k in OWN for f in ("Profile", "Extrusion")]           # released features that revision 2 switches off
        self.assertEqual(sorted((made + replaced) * 2), sorted(r["effect"]["feature"] for r in rules))
        old = {r["id"] for c in self.cmds[:-len(new)] if c["command"] == "config.rule" for r in c["params"]["rules"]}
        self.assertFalse(old & {r["id"] for r in rules})
        for on, off in zip(rules[::2], rules[1::2]):
            self.assertEqual((on["effect"]["value"], off["effect"]["value"]), (False, True))
            self.assertEqual(off["condition"], {"type": "not", "condition": on["condition"]})
            want = {c["parameter"]: (c["operator"], c["expression"]) for c in on["condition"]["conditions"]}
            feature = on["effect"]["feature"]
            if feature in replaced:
                self.assertEqual(want["shape_revision"], ("le", "1"))
            elif feature.startswith("Groove") or any(k + "R2" in feature for k in OWN):
                self.assertEqual(want["shape_revision"], ("ge", "2"))
            else:                                                                  # the R2020's tapping: a code that was refused before, so no saved part has it
                self.assertEqual(want["shape_no"], ("eq", "6"))
        self.assertEqual(new[-1], {"command": "config.activate", "params": {"row": "30A20"}})

    def test_the_reader_passes_the_newest_revision(self):
        newest = max([int(n) for n in re.findall(r"ge\(shape_revision, (\d+)\)", str(self.cmds))] +          # numbers switched in a sketch, and the rules
                     [int(x["expression"]) for c in self.cmds if c["command"] == "config.rule" for r in c["params"]["rules"]
                      for x in r["condition"].get("conditions", []) if x["parameter"] == "shape_revision" and x["operator"] == "ge"])
        for code in ("HFS6-3030-500", "EFS6-30300-500", "HFS5-404020-500"):
            got = read(code)
            self.assertEqual(got["parameters"]["shape_revision"], str(newest), code)
        self.assertNotIn("shape_revision", read("HFS5-2020-500")["parameters"])       # hfs-extrusion has no correction yet


class NewShape(unittest.TestCase):
    def setUp(self):
        self.cmds = rev.at(rev.commands(DESIGN), 2)

    def test_the_corrected_profiles_are_the_sections_of_the_data(self):
        """Every point of the five changed sketches at revision 2 is an end or the middle of a segment of the section the data gives."""
        for k in WALLS:
            segs = [s for lp in flat(k)[0].loops.values() for s in lp]
            at = lambda s, u: free._arc_pt(s, u) if s[0] == "A" else (s[1][0] + (s[2][0] - s[1][0]) * u, s[1][1] + (s[2][1] - s[1][1]) * u)
            pts = {(round(p[0], 4), round(p[1], 4)) for s in segs for p in (at(s, 0), at(s, 0.5), at(s, 1))}
            near = {(a + i * 1e-4, b + j * 1e-4) for a, b in pts for i in (-1, 0, 1) for j in (-1, 0, 1)}
            near = {(round(a, 4), round(b, 4)) for a, b in near}
            seen = 0
            for c in sketch(self.cmds, profile(k, 2)):
                q = c["params"]
                for p in (q.get("points") or []) + [q.get(x) for x in ("start", "end", "through")]:
                    if isinstance(p, list):
                        self.assertIn((round(p[0], 4), round(p[1], 4)), near, k); seen += 1
            self.assertGreater(seen, 100, k)

    def test_the_groove_cuts_take_what_the_section_loses(self):
        for k, no in SHAPE_NO.items():
            p = pr.P[k]; base, area = flat(k); s = p.slot
            polys = [c["params"] for c in sketch(self.cmds, f"Groove{k}Sketch") if c["command"] == "sketch.line"]
            frames = list(base.frames.values())
            self.assertEqual(len(polys), len(frames), k)                                # one cutter per slot
            self.assertTrue(all(q["closed"] for q in polys))
            lost = 0.0
            for q in polys:
                hits = []
                for (cx, cy), n, t, _ in frames:                                        # the cutter in the axes of the slot it belongs to
                    loc = [((x - cx) * t[0] + (y - cy) * t[1], (x - cx) * n[0] + (y - cy) * n[1] + s.depth) for x, y in q["points"]]
                    if max(abs(u) for u, _ in loc) < s.floor_half and abs(min(v for _, v in loc) + s.groove_d) < 1e-6:
                        hits.append(loc)
                self.assertEqual(len(hits), 1, k)
                self.assertLess(max(v for _, v in hits[0]), s.depth - s.lip - 6.0)      # it stays in the open slot, clear of the lips
                lost += below(hits[0], 0.0)
            self.assertAlmostEqual(area - lost, pr.expected_area(p), places=4, msg=k)
            cut = next(c["params"] for c in self.cmds if c["command"] == "solid.extrude" and c["params"]["name"] == "Groove" + k)
            self.assertEqual((cut["operation"], cut["targets"], cut["distance"]), ("cut", ["Extrusion" + k], "length + 2"))
            rule = next(r for c in self.cmds if c["command"] == "config.rule" for r in c["params"]["rules"] if r["id"] == f"Groove{k}-on")
            self.assertIn({"type": "parameter", "parameter": "shape_no", "operator": "eq", "expression": str(no)}, rule["condition"]["conditions"])

    def test_every_6_series_size_has_the_printed_groove(self):
        self.assertEqual({k for k, p in pr.P.items() if p.series == 6}, set(SHAPE_NO))
        for k in SHAPE_NO:
            self.assertEqual((pr.P[k].slot.groove_d, pr.P[k].groove_angle), (0.3, 120.0), k)
        s = pr.P["E30300"].slot
        self.assertEqual((s.side_at, s.side_angle, s.side_d), (1.2, 139.0, 0.245))        # p.2728: the EFS form
        self.assertEqual(pr.P["3030"].slot.side_d, 0.0)


class Checker(unittest.TestCase):
    def rows(self, key, loops):
        R = Rows(); check.free_slot_rows(R, pr.P[key], faces(loops)); check.wall_rows(R, pr.P[key], faces(loops))
        return R.rows

    def test_the_checker_passes_the_new_section_and_fails_the_released_one(self):
        for k in SHAPE_NO:
            with self.subTest(size=k):
                new = self.rows(k, pr.free_of(pr.P[k]).loops)
                self.assertEqual([r[:5] for r in new if r[0] is not True], [])
                old = self.rows(k, flat(k)[0].loops)
                self.assertTrue([r for r in old if r[0] is False and "groove" in r[1]])

    def test_the_printed_walls_are_measured(self):
        for k, n in (("60120", 2), ("50100", 1), ("606030", 2), ("E30300", 2)):
            self.assertEqual(len(check.PRINTED_WALLS[k]), n)
            loops = pr.free_of(pr.P[k]).loops
            moved = {name: [("L", *(tuple(round(v * 1.02, 6) for v in p) for p in s[1:])) if s[0] == "L" else s for s in lp] for name, lp in loops.items()}
            got = [r[0] for r in self.rows(k, moved) if r[1] in {w[0] for w in check.PRINTED_WALLS[k]}]
            self.assertEqual(got, [False] * n, k)

    def test_the_printed_chamber_walls_are_cited_as_printed(self):
        """2014 p.2-579 and 2-578 print 18, 14 and 5 on the 50100, 5 on the 100100 and 2 on the 606030: each wall stands at its number and is not called a reading."""
        want = {("50100", "c2", 9.0): 4, ("50100", "c2", 7.0): 2, ("50100", "c2", 20.0): 2, ("100100", "c1", 45.0): 2, ("606030", "c1", 28.0): 1, ("606030", "c2", 28.0): 1}
        got = {}
        for r in read_csv(pr.DATA / "shape.csv"):
            if r["kind"] == "L" and r["status"] == "labelled" and r["loop"] != "outer" and r["profile"] in ("50100", "100100", "606030"):
                k = (r["profile"], r["loop"], float(r["b"])); got[k] = got.get(k, 0) + 1
        self.assertEqual(got, want)

    def test_the_proof_reads_the_efs_side_grooves(self):
        fr = pr.free_of(pr.P["E30300"]); f = fr.frames[sorted(fr.frames)[0]]; s = pr.P["E30300"].slot
        got = proof._slot(proof._local([(x[1], x[2]) for lp in fr.loops.values() for x in lp if x[0] == "L"], f), 0.0, s.depth + 0.5, s.cavity / 2 + 1.0)
        for name, want in (("groove_d", 0.3), ("groove_w", s.groove_w), ("side_at", 2.4), ("side_d", 0.245), ("depth", 9.0)):
            self.assertAlmostEqual(got[name], want, places=6, msg=name)


class Tapping2020(unittest.TestCase):
    """HFSR5-2020: M4 depth 12 in the O3.3 bore (2014 p.2-757), refused before 0.20.0."""
    def test_both_readers_accept_it(self):
        for alt, sides in (("LTP", "L"), ("RTP", "R"), ("TPW", "LR")):
            code = "HFSR5-2020-500-" + alt
            e = ext.parse(code); got = read(code)
            self.assertEqual(("".join(sorted(e.end_tap)), e.spec.tap), (sides, ("M4", 12.0)))
            self.assertIn("end tapped M4 depth 12", e.description)
            said = us(got["properties"]["description"])
            self.assertEqual(said, us(e.description))
            self.assertEqual((got["parameters"]["tap_l"], got["parameters"]["tap_r"]), (str(int("L" in sides)), str(int("R" in sides))))

    def test_the_part_text_of_the_grooves_is_the_same_from_both_readers(self):
        for code in ("HFS6-3030-500", "HFS6-606030-500", "EFS6-30300-500", "HFS5-404020-500"):
            said = us(read(code)["properties"]["description"])
            self.assertEqual(said, us(ext.parse(code).description))
            self.assertIn("follows the printed depth 0.3 and 120 degree angle", said)

    def test_the_threads_are_on_the_bore_wall(self):
        p = pr.P["R2020"]; (bx, by, d), = pr.tap_bores(p)
        self.assertEqual(d, 3.3)
        arcs = [s for lp in pr.free_of(p).loops.values() for s in lp if s[0] == "A" and abs(s[2] - d / 2) < 1e-6]
        th = [c["params"] for c in rev.commands(DESIGN) if c["command"] == "solid.thread" and "R2020_" in c["params"]["name"]]
        self.assertEqual(sorted(t["name"] for t in th), ["TapLR2020_1", "TapRR2020_1"])
        for t in th:
            x, y, z = t["faces"][0]["point"]
            self.assertEqual((t["designation"], t["length"], t["faces"][0]["body"], x), ("M4", 12.0, "ExtrusionR2020", 0.5 if t["name"][3] == "L" else 999.5))
            self.assertTrue(any(math.dist((y, z), free._arc_pt(a, 0.5)) < 1e-5 for a in arcs))


class Wrench25(unittest.TestCase):
    def test_the_25_mm_row_is_the_printed_one(self):
        """2014 p.2-759, "25 Square": H 12.5, J 25, K 25."""
        rows = {c["params"]["name"]: c["params"]["values"] for c in rev.commands("vendors/misumi/hfs/extrusion/parametric/hfs-extrusion") if c["command"] == "config.row"}
        for k in ("2525", "2550"):
            shared = common.shared_for(k, pr.COMMON)
            self.assertEqual([float(shared[f][1]) for f in ("wrench_h", "wrench_j", "wrench_k")], [12.5, 25.0, 25.0])
            self.assertEqual([float(rows[k][f"param:wh_{x}"]) for x in "hjk"], [12.5, 25.0, 25.0])
        self.assertEqual([float(rows["2020"][f"param:wh_{x}"]) for x in "hjk"], [10.0, 20.0, 20.0])


if __name__ == "__main__":
    unittest.main()
