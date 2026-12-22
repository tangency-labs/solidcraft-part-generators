"""MISUMI HFS extrusion generator, the 6 series sizes 3060, 3090, 30120, 6060, 6090 and 60120 (S36, 2014 p.2-573, p.2-575, p.2-577): the section of
each against the printed table (and the declared conflicts exactly where it falls outside), the density group of the S36 pages, the tapped
bores (separate circles and keyholes in a cavity loop), the types and fixed lengths, the routing tables, the recipe's features and rules, the
proof hook and the sizes still refused. No SolidCraft needed."""
import csv, json, math, os, sys, types, unittest
from unittest.mock import patch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "vendors", "misumi", "hfs", "extrusion")
sys.path.insert(0, ROOT)
sys.path.insert(0, GEN)
from runtime.table import read_csv
from runtime.proof import section as sec
with patch.dict(sys.modules, {"pypdf": types.SimpleNamespace(PdfReader=None), "pypdf.generic": types.SimpleNamespace(ContentStream=None)}):
    from src import check, ext, profiles as pr, proof

NEW = ("3060", "3090", "30120", "6060", "6090", "60120")
# size: (area, mass, smaller moment, larger moment) as printed (S36 p.573, p.575, p.577)
PRINTED = {"3060": (592, 1.6, 53300, 205600), "3090": (902, 2.44, 84400, 662800), "30120": (1188, 3.21, 111900, 1522000),
           "6060": (971, 2.63, 414000, 414000), "6090": (1147, 3.10, 526000, 1110000), "60120": (1677, 4.53, 690000, 2467000)}
AREA_CONFLICT = {"6090"}
MASS_CONFLICT = {"30120", "6060", "6090", "60120"}


class Printed(unittest.TestCase):
    def test_every_size_is_series_6_free_and_has_the_printed_figures(self):
        for k, (a, m, i1, i2) in PRINTED.items():
            p = pr.P[k]
            with self.subTest(size=k):
                self.assertEqual((p.series, p.free), (6, True))
                self.assertEqual((p.published_area, p.published_mass, p.published_i), (a, m, (i1, i2)))
                self.assertEqual(p.shape_web, 2.0)                                       # the one shared cavity web (RULING E)
                self.assertEqual((p.slot.mouth, p.slot.lip, p.slot.cavity, p.slot.depth, p.corner_r), (8.0, 2.0, 16.5, 9.0, 2.0))

    def test_the_section_meets_the_printed_table_or_the_conflict_is_declared(self):
        for k, (a, m, i1, i2) in PRINTED.items():
            p = pr.P[k]; area = pr.expected_area(p)
            band = max(0.003 * a, 0.5)
            with self.subTest(size=k):
                self.assertEqual(abs(area - a) > band, (k, "area") in pr.CONFLICTS, f"area {area:.2f} against {a}")
                for lab, got, want in zip(("smaller", "larger"), sorted(pr.expected_moments(p)), sorted((i1, i2))):
                    self.assertLess(abs(got / want - 1), 0.01, lab)                    # the 1 % band: no moment conflict is needed on any of them
                    self.assertFalse(pr.moment_conflict(k, lab))
                d = pr.density(p.page_material if hasattr(p, "page_material") else "A6N01SS-T5", p.page.split(" ", 1)[0])
                half = pr._half(next(x for x in read_csv(pr.DATA / "profiles.csv") if x["key"] == k)["published_mass"].strip())   # "3.10" is two decimals
                self.assertEqual(abs(area * d.value / 1000 - m) > half, (k, "mass") in pr.CONFLICTS, f"mass {area * d.value / 1000:.4f} against {m}")

    def test_the_declared_conflicts_are_exactly_these(self):
        got = {(k, r) for (k, r) in pr.CONFLICTS if k in NEW}
        self.assertEqual(got, {(k, "area") for k in AREA_CONFLICT} | {(k, "mass") for k in MASS_CONFLICT})

    def test_the_centroid_lies_on_the_drawing_centre(self):
        """The 60120's central cavity is drawn 0.19 mm off the center line, inside the drawing's uncertainty u = 0.272 mm (sources.toml 7013), so it is modeled
        centered (mirror-symmetric walls); every size is then centered to 0.02 mm."""
        from src import free
        for k in NEW:
            p = pr.P[k]
            _, c, *_ = free.section(pr.free_of(p), p.bores)
            with self.subTest(size=k):
                self.assertLess(math.hypot(*c), 0.02)


class Density(unittest.TestCase):
    def test_the_s36_pages_are_pooled_with_the_2014_group(self):
        g = pr.density("A6N01SS-T5", ""); self.assertEqual(pr.density("A6N01SS-T5", "S36").value, g.value)    # no group of its own
        self.assertEqual(sorted(k for k in g.used if not k.startswith("E")), ["2040", "30120", "3060", "3090", "50100", "5050", "60120", "6060", "606030"])
        self.assertEqual(sorted(k for k in g.left_out if pr.P[k].series != 8 and not k.startswith("E")), ["100100", "2020", "3030", "4040", "6090"])        # the declared area conflicts
        self.assertTrue(2.702 <= g.lo < g.hi <= 2.706)
        self.assertEqual(g.value, 2.703)                                                               # 2.70 (two decimals) would lie below g.lo
        self.assertTrue(g.lo <= g.value <= g.hi)

    def test_the_rule_keeps_the_fewest_decimals_that_stay_inside_the_range(self):
        self.assertEqual(pr._round_inside(2.7002, 2.7319), 2.72)
        self.assertEqual(pr._round_inside(2.70201, 2.70504), 2.704)
        self.assertEqual(pr._round_inside(2.7020, 2.7021), 2.702)
        with self.assertRaises(ValueError):
            pr._round_inside(2.70201, 2.70203)

    def test_every_other_group_keeps_its_value(self):
        for mat, grp, v in (("A6063SS-T5", "", 2.72), ("A6063S-T5", "", 2.70), ("A6N01SS-T5 or 6005A-T5", "", 2.71), ("A6N01SS-T5", "S33", 2.69)):
            self.assertEqual(pr.density(mat, grp).value, v, mat)

    def test_every_fitted_row_has_its_printed_figures_met_by_the_chosen_density(self):
        """The density is fitted from printed mass and printed area only: at the chosen value every fitted row's printed area gives a mass inside its printed band."""
        g = pr.density("A6N01SS-T5", "")
        for k in g.used:
            r = next(x for x in read_csv(pr.DATA / "profiles.csv") if x["key"] == k)
            m, a = r["published_mass"].strip(), r["published_area"].strip()
            self.assertLessEqual(abs(float(a) * g.value / 1000 - float(m)), pr._half(m) + pr._half(a) * g.value / 1000 + 1e-9, k)
            self.assertTrue(float(a) - pr._half(a) <= float(m) * 1000 / g.value + pr._half(m) * 1000 / g.value, k)


class PooledMass(unittest.TestCase):
    def test_the_band_comes_from_the_printed_digits_not_from_the_float(self):
        self.assertEqual(pr._half("3.10"), 0.005)
        self.assertEqual(pr._half("3.1"), 0.05)
        self.assertEqual(pr._half("0.88"), 0.005)
        self.assertEqual(pr._half("183"), 0.5)
        self.assertEqual(pr.MASS_HALF["6090"], 0.005)             # the page prints 3.10
        self.assertEqual(pr.MASS_HALF["3060"], 0.05)              # the page prints 1.6

    def test_a_mass_conflict_is_declared_exactly_where_ours_is_outside_the_printed_band(self):
        """Every (profile, material) pair the valid codes use, at the density of that material (the sweep of the checker's mass row)."""
        codes = [l.split("#")[0].strip() for l in open(os.path.join(GEN, "codes.txt")) if l.strip() and not l.startswith(("#", "!"))]
        pairs = {}
        for c in codes:
            e = ext.parse(c)
            pairs[(e.spec.key, e.material)] = e.spec
        self.assertGreater(len(pairs), 35)
        for (k, mat), sp in pairs.items():
            if sp.mill_axis:
                continue
            ours = pr.expected_area(sp) * pr.density(mat, sp.page.split(" ", 1)[0]).value / 1000
            with self.subTest(size=k, material=mat):
                self.assertEqual(abs(ours - sp.published_mass) > pr.MASS_HALF[k] + 1e-9, pr.mass_conflict(k, mat) is not None, f"{ours:.4f} against {sp.published_mass:g}")

    def test_the_2040_mass_conflict_holds_for_the_pooled_material_only(self):
        self.assertIsNotNone(pr.mass_conflict("2040", "A6N01SS-T5"))
        self.assertIsNone(pr.mass_conflict("2040", "A6063SS-T5"))      # its own fit is 2.72: 0.8799 is inside 0.875 to 0.885
        self.assertIsNotNone(pr.mass_conflict("4040", "A6063SS-T5"))   # unscoped: holds at both densities


class Taps(unittest.TestCase):
    HOLES = {"3060": 2, "3090": 3, "30120": 4, "6060": 4, "6090": 4, "60120": 4}                # S2 p.757, holes per end

    def test_the_tapped_bores_are_the_o68_ones_and_the_count_is_printed(self):
        for k, n in self.HOLES.items():
            p = pr.P[k]; tb = pr.tap_bores(p)
            with self.subTest(size=k):
                self.assertEqual(len(tb), n)
                self.assertEqual({b[2] for b in tb}, {6.8})
                self.assertEqual(p.tap, ("M8", 24.0))
                self.assertEqual(pr._ACCESS["bore_d"](p), (6.8,))
        for k in ("6060", "6090"):
            self.assertTrue(all(b in pr.P[k].loop_bores for b in pr.tap_bores(pr.P[k])))         # keyholes in the cavity loop
        for k in ("3060", "3090", "30120", "60120"):
            self.assertTrue(all(b in pr.P[k].bores for b in pr.tap_bores(pr.P[k])))             # plain circles

    def test_the_corner_holes_are_untapped_and_the_6060_has_none(self):
        self.assertEqual(sorted(b[2] for b in pr.P["6060"].bores), [])
        for k in ("3060", "3090", "30120", "6090", "60120"):
            corners = [b for b in pr.P[k].bores if b[2] == 4.2]
            self.assertEqual(len(corners), 4)
            self.assertEqual({abs(b[0]) for b in corners}, {11.6 if k[:2] == '30' else 26.6})
            self.assertEqual({abs(b[1]) for b in corners}, {{'3060': 26.625, '3090': 41.6, '30120': 56.6, '6090': 41.6, '60120': 56.6}[k]})

    def test_the_keyhole_bore_is_one_arc_the_thread_point_lies_on(self):
        for k in ("6060", "6090"):
            p = pr.P[k]; fr = pr.free_of(p)
            for bx, by, d in pr.tap_bores(p):
                th = math.atan2(by, bx)
                arcs = [s for lp in fr.loops.values() for s in lp if s[0] != "L" and math.dist(s[1], (bx, by)) < 0.05 and abs(s[2] - d / 2) < 0.05]
                with self.subTest(size=k, bore=(bx, by)):
                    self.assertEqual(len(arcs), 1)
                    a0, sw = arcs[0][3], arcs[0][4]
                    t = (th - a0) % (2 * math.pi) if sw > 0 else (a0 - th) % (2 * math.pi)
                    self.assertLessEqual(t, abs(sw))


class Codes(unittest.TestCase):
    def test_types_and_fixed_lengths(self):
        self.assertEqual(ext.types_for("3060"), ["CAF6", "HFS6", "HFSB6", "HFSY6"])        # HFSY6 as KHFSY6-3060-4000 only
        self.assertEqual(ext.types_for("6060"), ["CAF6", "HFS6", "HFSB6"])
        for k in ("3090", "30120", "6090", "60120"):
            self.assertEqual(ext.types_for(k), ["HFS6"])
        self.assertEqual(ext.parse("KHFS6-3060-1000").length, 1000.0)
        for good in ("KHFS6-3060-4000", "KHFSB6-3060-4000", "KCAF6-3060-4000", "KHFS6-3090-4000", "KHFS6-30120-4000", "KHFS6-6060-4000", "KHFSB6-6060-4000",
                     "KHFS6-6090-4000", "KHFS6-60120-4000"):
            with self.subTest(code=good):
                self.assertEqual(ext.parse(good).length, 4000.0)
        for bad in ("KHFSB6-3060-1000", "KCAF6-3060-1000", "KHFS6-3090-1000", "KHFS6-30120-2000", "KHFS6-6060-1000", "KHFS6-60120-1000", "KHFSB6-6090-4000",
                    "HFSY6-3060-500", "HFSB6-3090-500", "CAF6-60120-500", "HFSY6-6060-500", "CAF6-5050-500", "HFSB6-606030-500", "HFSY6-100100-500"):
            with self.subTest(code=bad), self.assertRaises(ValueError):
                ext.parse(bad)

    def test_parse_and_the_part_text(self):
        for code, taps in (("HFS6-3060-497.5-TPW", 2), ("HFS6-3090-300-LTP", 3), ("HFS6-30120-400-RTP", 4), ("HFSB6-6060-500-TPW", 4), ("HFS6-6090-500-TPW", 4), ("HFS6-60120-500-LTP", 4)):
            with self.subTest(code=code):
                e = ext.parse(code)
                self.assertTrue(e.spec.free)
                self.assertIn("end tapped M8 depth 24", e.description)
                self.assertIn("this page's section drawing shows a flat floor", e.description)
                self.assertIn(f"{e.spec.w:g}", e.description)
        e = ext.parse("HFS6-3090-500")
        self.assertEqual((e.material, e.surface), ("A6N01SS-T5", "Clear Anodize"))

    def test_the_sizes_still_refused_as_not_modelled(self):
        self.assertEqual(ext.NOT_YET[6], set())
        for k in ext.NOT_YET[6]:
            with self.subTest(size=k), self.assertRaises(ext.NotModelled):
                ext.parse(f"HFS6-{k}-500")

    def test_every_size_has_its_own_match_pattern(self):
        import tomllib
        with open(os.path.join(GEN, "generator.toml"), "rb") as f:
            gt = tomllib.load(f)
        import re
        pats = [m for m in gt["declares"]["matches"] if m["id"].startswith("hfs6-")]
        self.assertGreaterEqual(tuple(int(x) for x in gt["version"].split(".")), (0, 14, 0))     # the version these sizes came in, or later
        for code in ("HFS6-3060-500", "KCAF6-3060-4000", "HFS6-3090-500", "KHFS6-30120-4000", "HFSB6-6060-500", "HFS6-6090-500", "HFS6-60120-1000-LTP", "HFS6-5050-500", "KHFSB6-50100-4000", "HFS6-100100-497.5-TPW", "KHFS6-606030-4000"):
            with self.subTest(code=code):
                self.assertEqual(sum(1 for m in pats if re.match(m["pattern"], code, re.I)), 1)
        for code in ("HFSY6-3060-500", "HFSB6-3090-500", "CAF6-60120-500", "HFSY6-6060-500", "CAF6-5050-500", "HFSB6-606030-500", "HFSY6-100100-500"):
            with self.subTest(code=code):
                self.assertFalse(any(re.match(m["pattern"], code, re.I) for m in pats))


class Routing(unittest.TestCase):
    def tables(self, design):
        return {r["name"]: r["value"].split("|") for r in read_csv(os.path.join(GEN, "parametric", design, "tables", "params.csv"))}

    def test_the_second_design_draws_them_and_the_first_one_refuses(self):
        t = self.tables("hfs-other-shapes")
        for k in NEW:
            self.assertIn(k, t["profiles6"])
            self.assertNotIn(k, t["not_yet6"])
        self.assertEqual(t["types_3090"], ["HFS6"])
        self.assertEqual(t["types_6060"], ["CAF6", "HFS6", "HFSB6"])
        self.assertEqual(t["fixed_HFS6_3060"], ["1000", "4000"])
        self.assertEqual(t["fixed_HFS6_6060"], ["4000"])
        self.assertEqual(sorted(t["not_yet6"]), [""])
        first = self.tables("hfs-extrusion")
        self.assertEqual([x for x in first["profiles6"] if x], [])
        self.assertEqual(sorted(first["not_yet6"]), [""])        # the size neither design draws
        for pair in ("HFS6:3060", "HFSB6:3060", "CAF6:6060", "HFS6:60120", "HFS6:3090"):
            typ, tok = pair.split(":")
            self.assertIn(tok, first[f"other_pairs_{typ}"])


class Recipe(unittest.TestCase):
    def cmds(self):
        with open(os.path.join(GEN, "parametric", "hfs-other-shapes", "hfs-other-shapes.recipe.json")) as f:
            return json.load(f)["commands"]

    def test_each_size_has_its_features_once_and_is_on_in_its_own_row_only(self):
        cmds = self.cmds()
        conf = next(c for c in cmds if c["command"] == "config.configure")["params"]["features"]
        rows = {c["params"]["name"]: c["params"]["values"] for c in cmds if c["command"] == "config.row"}
        for no, k in enumerate(NEW, 8):
            n = len(pr.tap_bores(pr.P[k]))
            names = [f"Profile{k}", f"Extrusion{k}"] + [f"Tap{s}{k}_{i}" for s in "LR" for i in range(1, n + 1)]
            with self.subTest(size=k):
                self.assertEqual(rows[k]["param:shape_no"], str(no))
                for nm in names:
                    self.assertEqual(conf.count(nm), 1, nm)
                for key, v in rows.items():
                    for nm in names:
                        self.assertEqual(v[f"suppress:{nm}"], not (key == k and nm in names[:2]), f"{key} {nm}")

    def test_the_threads_are_m8_depth_24_on_the_bores_named_by_the_table(self):
        cmds = self.cmds()
        for k in NEW:
            tb = pr.tap_bores(pr.P[k])
            th = {c["params"]["name"]: c["params"] for c in cmds if c["command"] == "solid.thread" and c["params"]["name"].endswith(f"{k}_" + c["params"]["name"].rsplit("_", 1)[1])
                  and c["params"]["name"][4:].rsplit("_", 1)[0] == k}
            with self.subTest(size=k):
                self.assertEqual(len(th), 2 * len(tb))
                for nm, p in th.items():
                    bx, by, d = tb[int(nm.rsplit("_", 1)[1]) - 1]
                    self.assertEqual((p["designation"], p["length"], p["faces"][0]["body"]), ("M8", 24.0, f"Extrusion{k}"))
                    y, z = p["faces"][0]["point"][1:]
                    self.assertAlmostEqual(math.hypot(y - bx, z - by), d / 2, places=5)       # on the bore wall
                    self.assertTrue(p["single_face_selection"])

    def test_the_sketch_has_the_cavity_and_the_circles(self):
        cmds = self.cmds()
        for k in NEW:
            i = next(j for j, c in enumerate(cmds) if c["command"] == "sketch.create" and c["params"]["name"] == f"Profile{k}")
            j = next(m for m in range(i, len(cmds)) if cmds[m]["command"] == "sketch.finish")
            circles = sorted((tuple(c["params"]["center"]), c["params"]["diameter"]) for c in cmds[i:j] if c["command"] == "sketch.circle.center")
            want = sorted(((round(b[0], 7), round(b[1], 7)), b[2]) for b in pr.P[k].bores)
            with self.subTest(size=k):
                self.assertEqual(circles, want)
                self.assertGreater(sum(1 for c in cmds[i:j] if c["command"] == "sketch.arc.three_point"), 8)

    def test_the_fixed_length_rule_of_each_size_follows_fixed_csv(self):
        cmds = self.cmds()
        rules = {r["id"]: r for c in cmds if c["command"] == "config.rule" for r in c["params"]["rules"]}
        with open(os.path.join(GEN, "data", "fixed.csv"), newline="") as f:
            fx = list(csv.DictReader(f))
        for k in NEW:
            sold = sorted({int(l) for r in fx if k in r["profiles"].split("|") for l in r["lengths"].split("|")})
            self.assertEqual(rules[f"fixed-lengths-{k}"]["effect"]["expressions"], [f"{l} mm" for l in sold], k)


class ProofHook(unittest.TestCase):
    def _props(self, key):
        sp = pr.P[key]; fr = pr.free_of(sp); edges = []
        def pt(s, t):
            return s[1] if s[0] == "L" and t == 0 else s[2] if s[0] == "L" else (s[1][0] + s[2] * math.cos(s[3] + s[4] * t), s[1][1] + s[2] * math.sin(s[3] + s[4] * t))
        for lp in fr.loops.values():
            for s in lp:
                a, b, m = pt(s, 0), pt(s, 1), pt(s, 0.5) if s[0] != "L" else ((s[1][0] + s[2][0]) / 2, (s[1][1] + s[2][1]) / 2)
                edges.append({"start": [0, *a], "end": [0, *b], "mid": [0, *m], "index": len(edges), "length": math.dist(a, b) if s[0] == "L" else abs(s[4]) * s[2]})
        for bx, by, d in sp.bores:
            edges.append({"start": [0, bx + d / 2, by], "end": [0, bx + d / 2, by], "mid": [0, bx - d / 2, by], "index": len(edges), "length": math.pi * d})
        return sec.properties({"edges": edges}, "x", 0.0)

    def test_every_size_has_its_drawing_and_printed_size(self):
        for k in NEW:
            d = proof.DRAWINGS[k]
            with self.subTest(size=k):
                self.assertRegex(d["url"], r"/2014/p2_57[3579]\.pdf$")
                self.assertEqual(d["stroke_pt"], 0.567)
                self.assertEqual(proof.PRINTED_SIZE[k], (pr.P[k].w, pr.P[k].h))
                self.assertEqual(proof.GROOVE_ROW[k], 7010)
                self.assertEqual(len(d["zoom"]), 4)

    def test_the_proof_rows_and_notes_of_each_size(self):
        for k in NEW:
            code = f"HFS6-{k}-500"
            props = self._props(k)
            rows = {r["item"]: r for r in proof.dimensions(code, props, None)}
            with self.subTest(size=k):
                for item in ("Slot mouth", "Slot cavity width", "Lip thickness", "Slot depth (face to floor)", "Slot floor half width"):
                    self.assertIn(item, rows)
                self.assertTrue("Bore diameter O6.8" in rows or rows["Bore diameter"]["printed"] == 6.8)       # the 6060 has no other bore diameter
                self.assertEqual("Corner holes O4.2: distance between centers" in rows, k != "6060")
                for r in rows.values():
                    if r["printed"] is not None:
                        self.assertAlmostEqual(r["ours"], r["printed"], delta=r["tol"], msg=r["item"])
                notes = " ".join(proof.notes(code, props, None))
                self.assertIn("S36", notes)
                self.assertIn("sources.toml rows 7006, 7015", notes)
                ind = proof.independent(code, props, {"spec_rows": []})
                self.assertEqual(sorted(r["published"] for r in ind)[:1], [min(pr.P[k].published_area, *pr.P[k].published_i)])


if __name__ == "__main__":
    unittest.main()


class DensityText(unittest.TestCase):
    """The density sentence shows the value the rule chose, with its own decimals (2.704 for the pooled 2014 group, not 2.70)."""
    def test_density_text_shows_the_chosen_value(self):
        from src import profiles as prof
        d = prof.density("A6N01SS-T5")
        self.assertTrue(prof.density_text(d).startswith(f"{d.value:g} g/cm3"), prof.density_text(d))
        self.assertTrue(prof.density_text(prof.density("A6063S-T5")).startswith("2.70 g/cm3"))
