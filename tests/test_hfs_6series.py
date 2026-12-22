"""MISUMI HFS extrusion generator, the 6 series 3030 (S34 p.571): the series values it has of its own (RULING E), the loader rules the 3030 needed
(a bore without a diameter takes the shared one, a round named corner_r, the shared bore diameter read off the tapped bores only), the section
against the printed table, the density, the routing of the 6 series codes and the recipe's feature names. No SolidCraft needed."""
import copy, json, os, sys, types, unittest
from unittest.mock import patch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "vendors", "misumi", "hfs", "extrusion")
sys.path.insert(0, ROOT)
sys.path.insert(0, GEN)
from runtime.table import read_csv
import math
from runtime.proof import section as sec
# src.proof reads the catalogue drawing through runtime.proof.pdfvec, which imports pypdf; these tests never open a PDF, so it is
# stubbed (as in test_proof_drawing) and the quick CI job needs no PDF library.
with patch.dict(sys.modules, {"pypdf": types.SimpleNamespace(PdfReader=None),
                              "pypdf.generic": types.SimpleNamespace(ContentStream=None)}):
    from src import check, common, ext, free, profiles as pr, proof

PROF = read_csv(os.path.join(GEN, "data", "profiles.csv"))
COMMON = read_csv(os.path.join(GEN, "data", "series-common.csv"))


class SeriesValues(unittest.TestCase):
    def test_3030_is_series_6_and_the_others_are_series_5(self):
        self.assertEqual(pr.P["3030"].series, 6)
        self.assertEqual({k for k, p in pr.P.items() if p.series == 6 and not k.startswith("E")}, {"3030", "3060", "3090", "30120", "6060", "6090", "60120", "5050", "50100", "100100", "606030"})
        self.assertTrue(all(p.series == 5 for k, p in pr.P.items() if p.series != 8 and not k.startswith("E") and k not in ("3030", "3060", "3090", "30120", "6060", "6090", "60120", "5050", "50100", "100100", "606030")))

    def test_every_shared_row_names_its_profiles(self):
        """A row with an empty `applies` would fill the 6 series with a 5 series value (RULING E: never reuse them)."""
        self.assertEqual([r["name"] for r in COMMON if not r["applies"].strip()], [])

    def test_a_row_for_every_profile_is_refused_for_the_3030(self):
        c = copy.deepcopy(COMMON)
        next(r for r in c if r["name"] == "corner_r")["applies"] = ""
        with self.assertRaisesRegex(ValueError, "corner_r is filled twice for 3030"):
            common.shared_for("3030", c)

    def test_the_3030_has_its_own_printed_values(self):
        s = pr.P["3030"]
        self.assertEqual((s.corner_r, s.slot.mouth, s.slot.lip, s.slot.cavity, s.slot.depth, s.core), (2.0, 8.0, 2.0, 16.5, 9.0, 12.0))
        self.assertEqual((s.slot.groove_d, s.slot.groove_w, s.groove_angle), (0.3, 1.0392304845, 120))      # 2019 US p.2723
        self.assertEqual(s.tap, ("M8", 24.0))
        self.assertEqual(pr.shared_mismatches(6), [])
        self.assertEqual(pr.shared_mismatches(5), [])

    def test_the_wall_end_follows_the_floor_half_width(self):
        """The flank closes at 45 degrees: d0 = depth - (cavity / 2 - floor_half) (sources.toml row 7003)."""
        s = pr.P["3030"].slot
        self.assertAlmostEqual(s.d0, s.depth - (s.cavity / 2 - s.floor_half), places=3)

    def test_the_5_series_values_are_unchanged(self):
        s = pr.P["2020"]
        self.assertEqual((s.corner_r, s.slot.mouth, s.slot.floor_half, s.slot.groove_d, s.tap), (1.0, 6.0, 2.94, 0.3, ("M5", 15.0)))


class Loader(unittest.TestCase):
    def merged(self):
        return {r["key"]: r for r in common.merge(PROF, COMMON)}

    def test_a_bore_without_a_diameter_takes_the_shared_one(self):
        b = self.merged()["3030"]["bores"].split("|")
        self.assertEqual(b[0], "0:0:6.8")                                   # the centre bore: x:y, the series bore_d
        self.assertEqual([x.split(":")[2] for x in b[1:]], ["4.2"] * 4)      # a corner hole writes its own diameter and keeps it

    def test_the_2020_bore_is_unchanged(self):
        self.assertEqual(self.merged()["2020"]["bores"], "0:0:4.2")

    def test_the_shared_bore_diameter_is_read_off_the_tapped_bores_only(self):
        """The 3030 has the O6.8 center bore (tapped) and four O4.2 corner holes; only the tapped one is the series' bore_d."""
        self.assertEqual(pr._ACCESS["bore_d"](pr.P["3030"]), (6.8,))
        self.assertEqual(pr._ACCESS["bore_d"](pr.P["2020"]), (4.2,))

    def test_every_bore_diameter_of_the_3030(self):
        self.assertEqual(sorted(b[2] for b in pr.P["3030"].bores), [4.2, 4.2, 4.2, 4.2, 6.8])


class Free(unittest.TestCase):
    SHAPE = os.path.join(GEN, "data", "shape.csv")

    def test_a_round_named_corner_r_needs_the_series_value(self):
        with self.assertRaisesRegex(ValueError, "rounds with the series corner_r"):
            free.read_shape(self.SHAPE, "3030")
        el = free.read_shape(self.SHAPE, "3030", corner_r=2.0)["outer"]
        self.assertEqual([e.r for e in el], [2.0] * 4)

    def test_the_3030_outline_is_four_slotted_faces(self):
        el = free.read_shape(self.SHAPE, "3030", corner_r=2.0)["outer"]
        self.assertEqual([(e.a, e.b) for e in el], [(270.0, 15.0), (0.0, 15.0), (90.0, 15.0), (180.0, 15.0)])
        self.assertTrue(all(len(e.slots) == 1 for e in el))

    def test_the_section_meets_the_printed_moments_and_misses_the_area_by_its_grooves(self):
        s = pr.P["3030"]
        area = pr.expected_area(s)
        self.assertGreater(abs(area / s.published_area - 1), 0.003)            # the checker's 0.3 % band: 331.72 against 333
        grooves = 4 * s.slot.groove_d * s.slot.groove_w / 2
        self.assertLess(abs((area + grooves) / s.published_area - 1), 0.003)   # inside it without them
        for i in sorted(pr.expected_moments(s)):
            self.assertLess(abs(i / s.published_i[0] - 1), 0.01)                # the 1 % band
        self.assertIn(("3030", "area"), pr.CONFLICTS)
        self.assertNotIn(("3030", "moments"), pr.CONFLICTS)
        self.assertFalse(pr.moment_conflict("3030", "smaller"))
        self.assertFalse(pr.moment_conflict("3030", "larger"))

    def test_the_mass_follows_from_the_pooled_density(self):
        d = pr.density("A6N01SS-T5", "")
        self.assertIn("3030", d.left_out)                                      # its area is a declared conflict
        self.assertEqual(d.value, 2.703)                                       # the pooled 2014 group, the S36 sizes included
        s = pr.P["3030"]
        self.assertLess(abs(pr.expected_area(s) * d.value / 1000 - s.published_mass), 0.05)    # half a unit of the printed 0.9


class Codes(unittest.TestCase):
    def test_the_6_series_types_of_the_3030(self):
        self.assertEqual(ext.types_for("3030"), ["CAF6", "HFS6", "HFSB6", "HFSY6"])
        self.assertEqual(ext.types_for("2020"), ["CAF5", "HFS5", "HFSB5", "HFSY5"])

    def test_parse(self):
        e = ext.parse("HFSB6-3030-497.5-TPW")
        self.assertEqual((e.type, e.profile, e.length, e.surface, e.material), ("HFSB6", "3030", 497.5, "Black Anodize", "A6N01SS-T5"))
        self.assertEqual(sorted(e.end_tap), ["L", "R"])
        self.assertTrue(e.spec.free)

    def test_fixed_lengths(self):
        self.assertEqual(ext.parse("KHFS6-3030-1000").length, 1000.0)
        for code in ("KHFSB6-3030-1000", "KCAF6-3030-1000", "KHFSY6-3030-1000", "KHFS6-3030-2000"):
            with self.subTest(code=code), self.assertRaises(ValueError):
                ext.parse(code)

    def test_refusals(self):
        for code, what in (("NEFS6-3030-500", ext.NotModelled), ("GFS6-3030-500", ext.NotModelled), ("HFSL6-3030-500", ext.NotModelled),
                           ("HFS6-30300-500", ext.CodeError), ("HFS6-2020-500", ext.CodeError),
                           ("HFS5-3030-500", ext.CodeError), ("HFS6-3030-500-LCH-X5", ValueError), ("HFS6-3030-100-LHP", ValueError)):
            with self.subTest(code=code), self.assertRaises(what):
                ext.parse(code)

    def test_every_not_yet_size_and_other_type_is_refused_as_not_modelled(self):
        for k in ext.NOT_YET[6]:
            with self.subTest(size=k), self.assertRaises(ext.NotModelled):
                ext.parse(f"HFS6-{k}-500")
        for t in ext.OTHER_TYPES:
            with self.subTest(type=t), self.assertRaises(ext.NotModelled):
                ext.parse(f"{t}-3030-500")

    def test_the_3030_part_text_says_what_is_drawn_and_where_the_groove_is_printed(self):
        d = ext.parse("HFS6-3030-500").description
        self.assertIn("this page's section drawing shows a flat floor", d)
        self.assertIn("23.2 center distance", d)
        self.assertIn("center groove follows the printed depth 0.3 and 120 degree angle of the 2019 (US) p.2723", d)
        self.assertIn("center groove follows", ext.parse("HFS5-404020-500").description)       # the other shapes keep theirs


class CheckerAndProofHook(unittest.TestCase):
    def test_the_checker_probes_the_printed_core_and_the_slot(self):
        probes = {lab: (spec, cmd) for lab, spec, _, cmd in check.free_probes(ext.parse("HFS6-3030-500"), 250.0)}
        self.assertEqual({k: v[0] for k, v in probes.items()},
                         {"slot mouth width": 8.0, "slot cavity width": 16.5, "lip thickness": 2.0, "core (slot floor to the opposite slot floor)": 12.0})
        pts = [i["point"] for i in probes["core (slot floor to the opposite slot floor)"][1]["params"]["items"]]
        self.assertEqual(sorted(round(p[2], 3) for p in pts), [-6.0, 6.0])          # the two floors, 12 apart, both clear of the centre bore
        self.assertEqual(check.CORNER_PRINTED["3030"], 4)
        self.assertNotIn("core (slot floor to the opposite slot floor)", {l for l, *_ in check.free_probes(ext.parse("HFS5-404020-500"), 250.0)})

    def _props(self, key):
        """The section properties of our own loops, as the proof would read them from SolidCraft's model.edges (no SolidCraft needed)."""
        sp = pr.P[key]; fr = pr.free_of(sp); edges = []
        def pt(s, t):
            return s[1] if s[0] == "L" and t == 0 else s[2] if s[0] == "L" else (s[1][0] + s[2] * math.cos(s[3] + s[4] * t), s[1][1] + s[2] * math.sin(s[3] + s[4] * t))
        for lp in fr.loops.values():
            for s in lp:
                a, b, m = pt(s, 0), pt(s, 1), pt(s, 0.5) if s[0] != "L" else ((s[1][0] + s[2][0]) / 2, (s[1][1] + s[2][1]) / 2)
                edges.append({"start": [0, *a], "end": [0, *b], "mid": [0, *m], "index": len(edges),
                              "length": math.dist(a, b) if s[0] == "L" else abs(s[4]) * s[2]})
        for bx, by, d in sp.bores:
            edges.append({"start": [0, bx + d / 2, by], "end": [0, bx + d / 2, by], "mid": [0, bx - d / 2, by], "index": len(edges), "length": math.pi * d})
        return sec.properties({"edges": edges}, "x", 0.0)

    def test_the_proof_rows_of_the_3030(self):
        props = self._props("3030")
        rows = {r["item"]: r for r in proof.dimensions("HFS6-3030-500", props, None)}
        for item in ("Slot mouth", "Slot cavity width", "Lip thickness", "Slot depth (face to floor)", "Bore diameter O6.8", "Core between opposite slot floors",
                     "Corner holes O4.2: distance between centers", "Slot floor half width", "Slot-floor center groove depth", "Slot-floor center groove width at the floor (from the printed 120 degrees)"):
            self.assertIn(item, rows)
        for r in rows.values():
            if r["printed"] is not None:
                self.assertAlmostEqual(r["ours"], r["printed"], delta=r["tol"], msg=r["item"])
        self.assertFalse([i for i in rows if "side groove" in i])                       # only the EFS form has them
        self.assertAlmostEqual(rows["Slot floor half width"]["ours"], 4.587, places=3)
        self.assertAlmostEqual(rows["Cavity wall end / 45 degree flank start (from the face)"]["ours"], 5.337, places=3)

    def test_the_proof_rows_of_a_grooved_shape_keep_their_groove_rows(self):
        rows = {r["item"] for r in proof.dimensions("HFS5-404020-500", self._props("404020"), None)}
        self.assertIn("Slot-floor center groove depth", rows)
        self.assertTrue([i for i in rows if "groove width" in i])

    def test_the_proof_notes_and_independent_rows(self):
        props = self._props("3030")
        notes = " ".join(proof.notes("HFS6-3030-500", props, None))
        self.assertIn("sources.toml row 7003", notes)
        self.assertIn("2019 (US) p.2723 prints its depth (0.3) and its angle (120 degrees included)", notes)
        self.assertIn("The 2014 section drawing shows a flat floor", notes)
        ind = proof.independent("HFS6-3030-500", props, {"spec_rows": []})
        self.assertEqual([r["published"] for r in ind], [333.0, 28300.0, 28300.0])
        for r in ind:
            area = r["published"] == 333.0
            self.assertEqual(abs(r["ours"] / r["published"] - 1) * 100 < r["tol_pct"], not area)
            self.assertEqual("conflict" in r, area)
        self.assertEqual(proof.GROOVE_ROW["3030"], 7010)

    def test_the_drawing_is_the_3030_on_p571(self):
        d = proof.drawing("HFS6-3030-500")
        self.assertTrue(d["url"].endswith("/2014/p2_571.pdf"))
        self.assertEqual((d["size_mm"], d["stroke_pt"]), ((30.0, 30.0), 0.567))


class Recipe(unittest.TestCase):
    def cmds(self):
        p = os.path.join(GEN, "parametric", "hfs-other-shapes", "hfs-other-shapes.recipe.json")
        with open(p) as f:
            return json.load(f)["commands"]

    def test_the_3030_features_exist_once_and_are_on_in_their_own_row_only(self):
        cmds = self.cmds()
        names = ["Profile3030", "Extrusion3030", "TapL3030_1", "TapR3030_1"]
        conf = next(c for c in cmds if c["command"] == "config.configure")["params"]["features"]
        for n in names:
            self.assertEqual(conf.count(n), 1, n)
        rows = {c["params"]["name"]: c["params"]["values"] for c in cmds if c["command"] == "config.row"}
        self.assertEqual(rows["3030"]["param:shape_no"], "7")
        for key, v in rows.items():
            for n in names:
                want = False if (key == "3030" and n in names[:2]) else True
                self.assertEqual(v[f"suppress:{n}"], want, f"{key} {n}")

    def test_the_threads_are_m8_depth_24_on_the_centre_bore(self):
        th = [c["params"] for c in self.cmds() if c["command"] == "solid.thread" and c["params"]["name"] in ("TapL3030_1", "TapR3030_1")]
        self.assertEqual(len(th), 2)
        for p in th:
            self.assertEqual((p["designation"], p["length"]), ("M8", 24.0))
            self.assertEqual(p["faces"][0]["body"], "Extrusion3030")
            self.assertEqual(p["faces"][0]["point"][1:], [3.4, 0.0])             # on the O6.8 bore wall, not on a corner hole
            self.assertTrue(p["single_face_selection"])

    def test_the_sketch_has_the_printed_numbers(self):
        cmds = self.cmds()
        i = next(k for k, c in enumerate(cmds) if c["command"] == "sketch.create" and c["params"]["name"] == "Profile3030")
        j = next(k for k in range(i, len(cmds)) if cmds[k]["command"] == "sketch.finish")
        pts = {tuple(p) for c in cmds[i:j] if c["command"] == "sketch.line" for p in c["params"]["points"] if isinstance(p, list)}
        for p in ((-13.0, -15.0), (-4.0, -13.0), (-8.25, -13.0), (-4.587, -6.0), (4.587, -6.0), (8.25, -9.663)):
            self.assertIn(p, pts)
        circles = [(tuple(c["params"]["center"]), c["params"]["diameter"]) for c in cmds[i:j] if c["command"] == "sketch.circle.center"]
        self.assertEqual(sorted(circles), sorted([((0.0, 0.0), 6.8)] + [((x, y), 4.2) for x in (-11.6, 11.6) for y in (-11.6, 11.6)]))


class Routing(unittest.TestCase):
    """The first design draws no 6 series profile, so it refuses every 6 series code as not its own and the second design judges it."""
    def tables(self, design):
        return {r["name"]: r["value"].split("|") for r in read_csv(os.path.join(GEN, "parametric", design, "tables", "params.csv"))}

    def test_the_first_design_has_no_6_series_profile(self):
        t = self.tables("hfs-extrusion")
        self.assertEqual([x for x in t["profiles6"] if x], [])
        self.assertEqual(t["not_yet6"], [""])
        self.assertIn("3030", t["other_pairs_HFS6"])

    def test_the_second_design_has_the_3030(self):
        t = self.tables("hfs-other-shapes")
        self.assertEqual([k for k in t["profiles6"] if not k.startswith("E")], ["100100", "30120", "3030", "3060", "3090", "50100", "5050", "60120", "6060", "606030", "6090"])
        self.assertEqual([t for t in t["types6"] if not t.startswith("EFS")], ["CAF6", "HFS6", "HFSB6", "HFSY6"])
        self.assertEqual(t["types_3030"], ["CAF6", "HFS6", "HFSB6", "HFSY6"])
        self.assertEqual(t["fixed_HFS6_3030"], ["1000", "4000"])
        self.assertEqual(t["fixed_HFSB6_3030"], ["4000"])


if __name__ == "__main__":
    unittest.main()
