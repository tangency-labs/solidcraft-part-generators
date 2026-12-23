"""MISUMI HFS extrusion generator, the 6 series sizes 5050, 50100, 100100 and 606030 (S36, 2014 p.2-579 and p.2-578; modeled since 0.14.0): the section of
each against the printed table (and the declared conflicts exactly where it falls outside), the tapped bores
(four lobed bores of three notches, keyholes in two chambers, plain circles), the L-shaped outline, the density pool, the types and fixed lengths, the
routing tables, the recipe's features, sketches and rules, the proof hook and the one size still refused. No SolidCraft needed."""
import csv, json, math, os, re, sys, types, unittest
from unittest.mock import patch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "vendors", "misumi", "hfs", "extrusion")
sys.path.insert(0, ROOT)
sys.path.insert(0, GEN)
from tests import shape_revision as rev
from runtime.table import read_csv
from runtime.proof import section as sec
with patch.dict(sys.modules, {"pypdf": types.SimpleNamespace(PdfReader=None), "pypdf.generic": types.SimpleNamespace(ContentStream=None)}):
    from src import check, ext, free, profiles as pr, proof

NEW = ("5050", "50100", "100100", "606030")
# size: (area, mass, smaller moment, larger moment) as printed (S36 p.579, p.578)
PRINTED = {"5050": (857, 2.32, 216000, 216000), "50100": (1614, 4.36, 424000, 1535000), "100100": (2043, 5.52, 2652000, 2652000),
           "606030": (864, 2.33, 273000, 273000)}
AREA_CONFLICT = {"100100"}
MASS_CONFLICT = {"100100", "606030"}
MOMENT_CONFLICT = {"100100"}
TAPPED = {"5050": 4, "50100": 4, "100100": 4, "606030": 3}                  # S2 p.757, per end
THREADS = {"5050": 12, "50100": 4, "100100": 4, "606030": 3}                # per end: one per arc of the bore wall (the 5050's bores have three notches)


def newest_profile(cmds, key):
    """The sketch that draws the newest shape of a size: its own revision 2 sketch where there is one."""
    names = {c["params"]["name"] for c in cmds if c["command"] == "sketch.create"}
    return f"Profile{key}R2" if f"Profile{key}R2" in names else f"Profile{key}"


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
                ok = [abs(got / want - 1) < 0.01 for got, want in zip(sorted(pr.expected_moments(p)), sorted((i1, i2)))]
                self.assertEqual(not all(ok), (k, "moments") in pr.CONFLICTS)
                d = pr.density("A6N01SS-T5", "S36")
                half = pr._half(next(x for x in read_csv(pr.DATA / "profiles.csv") if x["key"] == k)["published_mass"].strip())
                self.assertEqual(abs(area * d.value / 1000 - m) > half, (k, "mass") in pr.CONFLICTS, f"mass {area * d.value / 1000:.4f} against {m}")

    def test_the_declared_conflicts_are_exactly_these(self):
        got = {(k, r) for (k, r) in pr.CONFLICTS if k in NEW}
        self.assertEqual(got, {(k, "area") for k in AREA_CONFLICT} | {(k, "mass") for k in MASS_CONFLICT} | {(k, "moments") for k in MOMENT_CONFLICT})
        for k in MASS_CONFLICT:
            self.assertEqual(pr.CONFLICT_MATERIAL[(k, "mass")], "A6N01SS-T5")

    def test_the_100100_is_far_outside_the_drawing_uncertainty(self):
        """The 100100 would need its chamber walls moved by more than u = 0.30 mm (half the 0.595 mm line width) to reach the printed area: a declared conflict,
        not a back-solve."""
        p = pr.P["100100"]; ch = pr.free_of(p).loops["c1"]
        perim = sum(math.dist(s[1], s[2]) for s in ch if s[0] == "L")
        self.assertGreater((p.published_area - pr.expected_area(p)) / perim, 2 * 0.30)

    def test_the_drawings_own_area_is_in_the_notes_and_the_100100_is_a_table_against_drawing_conflict(self):
        for k, v in (("5050", "856.24"), ("50100", "1598.30"), ("100100", "1815.24"), ("606030", "857.29")):
            self.assertEqual(proof.DRAWN_AREA[k], v)
            self.assertIn(f"drawing's own filled area: {v}", next(r for r in read_csv(pr.DATA / "profiles.csv") if r["key"] == k)["note"])
        # the 100100's drawing gives what our section gives (within the 8 mm2 of Ø6.8 bores against the drawn Ø6.6 and the series slot; its flat floors leave out 16 grooves), 11 % below the table
        self.assertLess(abs(pr.expected_area(pr.P["100100"]) + 16 * 0.3 * 1.0392304845 / 2 - float(proof.DRAWN_AREA["100100"])), 2.0)
        self.assertLess(float(proof.DRAWN_AREA["100100"]) / 2043 - 1, -0.10)

    def test_the_5050_notches_are_drawn_and_nothing_is_back_solved(self):
        """The notch half width was fitted to the printed area (1.051) while the model had flat slot floors; with the printed grooves the drawn 0.987 meets it."""
        self.assertEqual([k for k in pr.BACKSOLVED if pr.P[k].series == 6], [])
        shape = [r for r in read_csv(pr.DATA / "shape.csv") if r["profile"] == "5050" and r["loop"].startswith("b")]
        self.assertFalse([r for r in shape if r["status"] == "derived"])
        cen = {r["loop"]: (float(r["a"]), float(r["b"])) for r in shape if r["kind"] == "C"}
        at = lambda r: abs(float(r["b"]) - math.cos(math.radians(float(r["a"]))) * cen[r["loop"]][0] - math.sin(math.radians(float(r["a"]))) * cen[r["loop"]][1])
        sides = [r for r in shape if r["kind"] == "L" and abs(at(r) - 0.987) < 1e-3]
        self.assertEqual(len(sides), 24)                                                # three notches, two sides, four bores
        self.assertLess(abs(pr.expected_area(pr.P["5050"]) / 857 - 1), 0.003)

    def test_the_outline_of_the_606030_is_an_l_of_six_faces(self):
        rows = [r for r in read_csv(pr.DATA / "shape.csv") if r["profile"] == "606030" and r["loop"] == "outer"]
        self.assertEqual(len(rows), 6)
        self.assertEqual(sum(len(r["slots"].split(";")) for r in rows), 8)
        self.assertEqual(sorted(r["r"] for r in rows), ["0.3", "corner_r", "corner_r", "corner_r", "corner_r", "corner_r"])
        fr = pr.free_of(pr.P["606030"])
        self.assertEqual(fr.loops["outer"].count(fr.loops["outer"][0]), 1)
        a = pr.free_arc_counts(pr.P["606030"])
        self.assertEqual(a[2.0], 5)                                                     # the printed 5-R2
        p = pr.P["606030"]
        self.assertEqual(sorted((round(b[0], 1), round(b[1], 1), b[2]) for b in p.bores if b[2] == 4.2), sorted([(-26.6, -26.6, 4.2), (26.6, -26.6, 4.2), (26.6, 26.6, 4.2), (3.4, 26.6, 4.2), (-26.6, -3.4, 4.2)]))
        xs = sorted(b[0] for b in p.bores if b[2] == 4.2 and abs(b[1] - 26.6) < 1e-9)
        self.assertAlmostEqual(xs[1] - xs[0], 23.2, places=6)                          # the printed 23.2 apart

    def test_every_loop_closes_on_itself(self):
        """A chain whose last element misses the first one's start (two circles drawn almost touching, a line almost tangent to a bore) would be closed by the
        recipe's reference to the first element and hide the jump: every junction of every loop has to meet to 1e-6 mm."""
        for k in NEW:
            for name, segs in pr.free_of(pr.P[k]).loops.items():
                def ends(s):
                    if s[0] == "L": return s[1], s[2]
                    c, r, a0, sw = s[1], s[2], s[3], s[4]
                    return (c[0] + r * math.cos(a0), c[1] + r * math.sin(a0)), (c[0] + r * math.cos(a0 + sw), c[1] + r * math.sin(a0 + sw))
                for i in range(len(segs)):
                    self.assertLess(math.dist(ends(segs[i])[1], ends(segs[(i + 1) % len(segs)])[0]), 1e-6, f"{k} {name} {i}")

    def test_symmetry_of_the_sections(self):
        for k, axes in (("5050", "xy"), ("50100", "x"), ("100100", "x")):
            p = pr.P[k]; _, c, ix, iy, ixy = free.section(pr.free_of(p), p.bores)
            with self.subTest(size=k):
                self.assertLess(math.hypot(*c), 0.02)
                self.assertLess(abs(ixy), 0.01 * max(ix, iy))
        p = pr.P["5050"]; _, _, ix, iy, _ = free.section(pr.free_of(p), p.bores)
        self.assertAlmostEqual(ix, iy, delta=1.0)

    def test_the_tapped_bores_and_the_thread_features(self):
        for k, n in TAPPED.items():
            p = pr.P[k]; tb = pr.tap_bores(p)
            with self.subTest(size=k):
                self.assertEqual(len(tb), n)
                self.assertTrue(all(abs(b[2] - 6.8) < 1e-9 for b in tb))
                self.assertEqual(sum(pr.tap_arcs(p, b) for b in tb), THREADS[k])
        self.assertEqual(sorted(b[:2] for b in pr.tap_bores(pr.P["50100"])), sorted([(10, 35), (-10, 35), (-10, -35), (10, -35)]))
        self.assertEqual(len(pr.P["50100"].loop_bores), 8)
        self.assertEqual(len(pr.P["5050"].loop_bores), 4)

    def test_the_series_values_apply_to_the_new_sizes(self):
        rows = read_csv(os.path.join(GEN, "data", "series-common.csv"))
        for r in rows:
            if r["name"].endswith("6") and r["fills"]:
                for k in NEW:
                    self.assertIn(k, r["applies"].split("|"), (r["name"], k))


class Types(unittest.TestCase):
    def test_types_and_fixed_lengths(self):
        for k in ("5050", "50100", "100100"):
            self.assertEqual(ext.types_for(k), ["HFS6", "HFSB6"])
            for t in ("HFS6", "HFSB6"):
                self.assertEqual(ext.FIXED[(t, k)], [4000])
            self.assertEqual(ext.parse(f"HFSB6-{k}-497.5-TPW").material, "A6N01SS-T5")
            with self.assertRaises(ValueError):
                ext.parse(f"CAF6-{k}-500")
            with self.assertRaises(ValueError):
                ext.parse(f"KHFS6-{k}-1000")
        self.assertEqual(ext.types_for("606030"), ["HFS6"])
        self.assertEqual(ext.FIXED[("HFS6", "606030")], [4000])
        for code in ("HFSB6-606030-500", "KHFSB6-606030-4000", "CAF6-606030-500"):
            with self.subTest(code=code), self.assertRaises(ValueError):
                ext.parse(code)
        for code in ("NFS6-5050-500", "HFST6-5050-500", "NEFS6-606030-500"):
            with self.subTest(code=code), self.assertRaises(ext.NotModelled):
                ext.parse(code)
        with self.assertRaises(ext.CodeError):
            ext.parse("HFS6-30300-500")

    def test_every_new_size_parses_with_a_description_that_names_its_numbers(self):
        for k in NEW:
            e = ext.parse(f"HFS6-{k}-400-LTP-RTP")
            with self.subTest(size=k):
                self.assertEqual((e.profile, e.material, e.surface), (k, "A6N01SS-T5", "Clear Anodize"))
                self.assertEqual(sorted(e.end_tap), ["L", "R"])
                self.assertIn("end tapped M8 depth 24", e.description)

    def test_the_density_pool_is_2_703_and_the_area_conflicts_are_left_out(self):
        g = pr.density("A6N01SS-T5", "")
        self.assertEqual(g.value, 2.703)
        self.assertIn("5050", g.used); self.assertIn("50100", g.used)
        self.assertIn("606030", g.used); self.assertIn("100100", g.left_out)
        self.assertTrue(g.lo <= 2.703 <= g.hi)
        m = next(r for r in read_csv(pr.DATA / "materials.csv") if r["material"] == "A6N01SS-T5")
        self.assertEqual(m["fitted_from"].split("|"), list(g.used))
        self.assertEqual(m["left_out"].split("|"), list(g.left_out))


class Routing(unittest.TestCase):
    def tables(self, design):
        return {r["name"]: r["value"].split("|") for r in read_csv(os.path.join(GEN, "parametric", design, "tables", "params.csv"))}

    def test_the_second_design_draws_them_and_the_first_one_refuses(self):
        t = self.tables("hfs-other-shapes")
        for k in NEW:
            self.assertIn(k, t["profiles6"])
            self.assertNotIn(k, t["not_yet6"])
        self.assertEqual(t["not_yet6"], [""])
        self.assertEqual(t["types_5050"], ["HFS6", "HFSB6"]); self.assertEqual(t["types_606030"], ["HFS6"])
        self.assertEqual(t["fixed_HFSB6_100100"], ["4000"]); self.assertEqual(t["fixed_HFS6_606030"], ["4000"])
        first = self.tables("hfs-extrusion")
        self.assertEqual([x for x in first["profiles6"] if x], [])
        self.assertEqual(first["not_yet6"], [""])

    def test_the_generator_version_and_match_patterns(self):
        import tomllib
        with open(os.path.join(GEN, "generator.toml"), "rb") as f:
            gt = tomllib.load(f)
        self.assertGreaterEqual(tuple(int(x) for x in gt["version"].split(".")), (0, 14, 0))     # the version these sizes came in, or later
        self.assertLessEqual(len(gt["name"]), 128)
        pats = [m for m in gt["declares"]["matches"] if m["id"].startswith("hfs6-")]
        for code in ("HFS6-5050-500", "HFSB6-50100-1000-LTP-RTP", "KHFS6-100100-4000", "KHFSB6-5050-4000", "HFS6-606030-497.5-TPW", "KHFS6-606030-4000"):
            with self.subTest(code=code):
                self.assertEqual(sum(1 for m in pats if re.match(m["pattern"], code, re.I)), 1)
        for code in ("CAF6-5050-500", "HFSB6-606030-500", "HFSY6-100100-500", "HFS6-5050", "HFS6-606030-"):
            with self.subTest(code=code):
                self.assertFalse(any(re.match(m["pattern"], code, re.I) for m in pats))
        for m in pats:
            for ex in m["examples"]:
                self.assertTrue(re.match(m["pattern"], ex, re.I), ex)
            for ex in m["negative_examples"]:
                self.assertFalse(re.match(m["pattern"], ex, re.I), ex)
        with open(os.path.join(GEN, "parametric", "hfs-other-shapes", "generator.toml"), "rb") as f:
            self.assertGreaterEqual(tomllib.load(f)["parameters"]["shape_no"]["max"], 17)


class Recipe(unittest.TestCase):
    def cmds(self):
        with open(os.path.join(GEN, "parametric", "hfs-other-shapes", "hfs-other-shapes.recipe.json")) as f:
            return rev.at(json.load(f)["commands"], 2)                                    # the newest shape; revision 1 is in tests/test_hfs_shape_revision.py

    def test_each_size_has_its_features_once_and_is_on_in_its_own_row_only(self):
        cmds = self.cmds()
        conf = next(c for c in cmds if c["command"] == "config.configure")["params"]["features"]
        rows = {c["params"]["name"]: c["params"]["values"] for c in cmds if c["command"] == "config.row"}
        self.assertGreaterEqual(len(rows), 17)
        for no, k in enumerate(NEW, 14):
            n = THREADS[k]
            names = [f"Profile{k}", f"Extrusion{k}"] + [f"Tap{s}{k}_{i}" for s in "LR" for i in range(1, n + 1)]
            with self.subTest(size=k):
                self.assertEqual(rows[k]["param:shape_no"], str(no))
                self.assertEqual((rows[k]["param:part_type"], rows[k]["param:size"]), ("HFS6", k))
                for nm in names:
                    self.assertEqual(conf.count(nm), 1, nm)
                for key, v in rows.items():
                    for nm in names:
                        self.assertEqual(v[f"suppress:{nm}"], not (key == k and nm in names[:2]), f"{key} {nm}")
        for key, v in rows.items():
            self.assertEqual(sorted(x for x in v if x.startswith("suppress:")), sorted(f"suppress:{f}" for f in conf), key)

    def test_the_threads_are_m8_depth_24_on_the_walls_of_the_tapped_bores(self):
        cmds = self.cmds()
        for k in NEW:
            tb = pr.tap_bores(pr.P[k])
            th = {c["params"]["name"]: c["params"] for c in cmds if c["command"] == "solid.thread" and re.fullmatch(rf"Tap[LR]{k}_\d+", c["params"]["name"])}
            with self.subTest(size=k):
                self.assertEqual(len(th), 2 * THREADS[k])
                for nm, p in th.items():
                    y, z = p["faces"][0]["point"][1:]
                    self.assertEqual((p["designation"], p["length"], p["faces"][0]["body"]), ("M8", 24.0, f"Extrusion{k}"))
                    self.assertTrue(p["single_face_selection"])
                    near = [b for b in tb if abs(math.hypot(y - b[0], z - b[1]) - b[2] / 2) < 1e-5]
                    self.assertEqual(len(near), 1, nm)                                  # on the wall of exactly one tapped bore
                for b in tb:
                    got = [nm for nm, p in th.items() if nm.startswith("TapL") and abs(math.hypot(p["faces"][0]["point"][1] - b[0], p["faces"][0]["point"][2] - b[1]) - b[2] / 2) < 1e-5]
                    self.assertEqual(len(got), pr.tap_arcs(pr.P[k], b))

    def test_every_arc_as_built_has_the_shape_tables_radius_and_starts_on_a_ref(self):
        """CI round 2: SolidCraft built the 5050 one R6 arc short (and one R3.4 over) 29.4 mm2 short of the section, from the one arc that started on
        coordinates (the first element of a loop). The recipe's proven form is an arc that starts on the previous element's end: no arc of this recipe starts on
        coordinates, and the radii counts of each new sketch (arcs and circles, from the three points) are the shape table's."""
        from collections import Counter
        cmds = self.cmds()
        for k in NEW:
            i = next(j for j, c in enumerate(cmds) if c["command"] == "sketch.create" and c["params"]["name"] == newest_profile(cmds, k))
            j = next(m for m in range(i, len(cmds)) if cmds[m]["command"] == "sketch.finish")
            ids = {}; nl = na = 0; got = Counter(); starts = []
            def val(x):
                if isinstance(x, str):
                    n, w = x.split("."); return ids[n][w]
                return tuple(x)
            for c in cmds[i + 1:j]:
                q = c["params"]
                if c["command"] == "sketch.line":
                    pts = q["points"]; a = val(pts[0]); pend = {}
                    for x in pts[1:]:
                        nl += 1; e = val(x); pend[f"l{nl}"] = {"start": a, "end": e}; a = e
                    ids.update(pend)
                elif c["command"] == "sketch.arc.three_point":
                    na += 1; starts.append(q["start"]); s, e, m = val(q["start"]), val(q["end"]), tuple(q["through"])
                    d = 2 * (s[0] * (m[1] - e[1]) + m[0] * (e[1] - s[1]) + e[0] * (s[1] - m[1]))
                    ux = ((s[0]**2 + s[1]**2) * (m[1] - e[1]) + (m[0]**2 + m[1]**2) * (e[1] - s[1]) + (e[0]**2 + e[1]**2) * (s[1] - m[1])) / d
                    uy = ((s[0]**2 + s[1]**2) * (e[0] - m[0]) + (m[0]**2 + m[1]**2) * (s[0] - e[0]) + (e[0]**2 + e[1]**2) * (m[0] - s[0])) / d
                    got[round(math.hypot(s[0] - ux, s[1] - uy), 3)] += 1; ids[f"a{na}"] = {"start": s, "end": e}
                elif c["command"] == "sketch.circle.center":
                    got[round(q["diameter"] / 2, 3)] += 1
            want = Counter(round(sg[2], 3) for segs in pr.free_of(pr.P[k]).loops.values() for sg in segs if sg[0] == "A")
            want.update(round(b[2] / 2, 3) for b in pr.P[k].bores)
            with self.subTest(size=k):
                self.assertEqual(got, want)
                self.assertTrue(all(isinstance(x, str) for x in starts), "an arc starts on coordinates")

    def test_the_sketch_replays_to_the_section(self):
        """Every loop closes on itself and the loops' areas are the shape table's; the circles are the separate bores."""
        cmds = self.cmds()
        for k in NEW:
            i = next(j for j, c in enumerate(cmds) if c["command"] == "sketch.create" and c["params"]["name"] == newest_profile(cmds, k))
            j = next(m for m in range(i, len(cmds)) if cmds[m]["command"] == "sketch.finish")
            circles = sorted((tuple(c["params"]["center"]), c["params"]["diameter"]) for c in cmds[i:j] if c["command"] == "sketch.circle.center")
            p = pr.P[k]
            with self.subTest(size=k):
                self.assertEqual(circles, sorted(((round(b[0], 7), round(b[1], 7)), b[2]) for b in p.bores))
                ids = {}; nl = na = 0; area = 0.0; start = None; loops = 0
                def val(x):
                    if isinstance(x, str):
                        n, w = x.split("."); return ids[n][w]
                    return tuple(x)
                for c in cmds[i + 1:j]:
                    if c["command"] == "sketch.line":
                        pts = c["params"]["points"]; q = val(pts[0]); pending = {}      # SolidCraft knows a command's own segments only once it is done
                        if start is None: start = q
                        for x in pts[1:]:
                            nl += 1; e = val(x); pending[f"l{nl}"] = {"start": q, "end": e}; area += (q[0] * e[1] - e[0] * q[1]) / 2; q = e
                            if math.dist(q, start) < 1e-6: start = None; loops += 1
                        ids.update(pending)
                    elif c["command"] == "sketch.arc.three_point":
                        na += 1; s, e, m = val(c["params"]["start"]), val(c["params"]["end"]), tuple(c["params"]["through"])
                        if start is None: start = s
                        ids[f"a{na}"] = {"start": s, "end": e}
                        # the area of the segment between the chord and the arc by the three points
                        d = 2 * (s[0] * (m[1] - e[1]) + m[0] * (e[1] - s[1]) + e[0] * (s[1] - m[1]))
                        ux = ((s[0]**2 + s[1]**2) * (m[1] - e[1]) + (m[0]**2 + m[1]**2) * (e[1] - s[1]) + (e[0]**2 + e[1]**2) * (s[1] - m[1])) / d
                        uy = ((s[0]**2 + s[1]**2) * (e[0] - m[0]) + (m[0]**2 + m[1]**2) * (s[0] - e[0]) + (e[0]**2 + e[1]**2) * (m[0] - s[0])) / d
                        r = math.hypot(s[0] - ux, s[1] - uy); a0 = math.atan2(s[1] - uy, s[0] - ux); am = math.atan2(m[1] - uy, m[0] - ux); a1 = math.atan2(e[1] - uy, e[0] - ux)
                        d1, d2 = (am - a0) % math.tau, (a1 - a0) % math.tau
                        sw = d2 if d1 <= d2 else d2 - math.tau
                        area += (ux * (e[1] - s[1]) - uy * (e[0] - s[0])) * 0 + (s[0] * e[1] - e[0] * s[1]) / 2 + r * r / 2 * (sw - math.sin(sw))
                        if math.dist(e, start) < 1e-6: start = None; loops += 1
                self.assertIsNone(start)
                self.assertEqual(loops, len(pr.free_of(p).loops))
                want = sum(free.props(s)[0] for s in pr.free_of(p).loops.values())
                self.assertAlmostEqual(abs(area), want, delta=1.0 + 0.0005 * want)
                self.assertGreater(sum(1 for c in cmds[i:j] if c["command"] == "sketch.arc.three_point"), 8)

    def test_the_fixed_length_rule_of_each_size_follows_fixed_csv(self):
        cmds = self.cmds()
        rules = {r["id"]: r for c in cmds if c["command"] == "config.rule" for r in c["params"]["rules"]}
        with open(os.path.join(GEN, "data", "fixed.csv"), newline="") as f:
            fx = list(csv.DictReader(f))
        for no, k in enumerate(NEW, 14):
            sold = sorted({int(l) for r in fx if k in r["profiles"].split("|") for l in r["lengths"].split("|")})
            self.assertEqual(rules[f"fixed-lengths-{k}"]["effect"]["expressions"], [f"{l} mm" for l in sold], k)
            self.assertEqual(rules[f"fixed-lengths-{k}"]["condition"]["conditions"][1]["expression"], str(no))
            for i in range(1, THREADS[k] + 1):
                for s in "LR":
                    self.assertIn(f"Tap{s}{k}_{i}-on", rules); self.assertIn(f"Tap{s}{k}_{i}-off", rules)

    def test_the_profiles_are_hidden_with_the_others(self):
        cmds = self.cmds()
        vis = next(c for c in cmds if c["command"] == "browser.visibility")["params"]["items"]
        for k in NEW:
            self.assertIn(f"Profile{k}", vis)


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
                self.assertRegex(d["url"], r"/2014/p2_57[79]\.pdf$")
                self.assertEqual(d["stroke_pt"], 0.51 if k in ("5050", "50100", "100100") else 0.567)
                self.assertEqual(proof.PRINTED_SIZE[k], (pr.P[k].w, pr.P[k].h))
                self.assertEqual(proof.GROOVE_ROW[k], 7010)
                self.assertEqual(len(d["zoom"]), 4)
                x0, y0, x1, y1 = d["clip"]; self.assertTrue(x1 > x0 and y1 > y0)
        self.assertTrue(proof.DRAWINGS["606030"]["url"].endswith("p2_577.pdf"))            # p.2-578 is the right-hand page of that file
        self.assertTrue(all(proof.DRAWINGS[k]["url"].endswith("p2_579.pdf") for k in ("5050", "50100", "100100")))

    def test_the_proof_rows_and_notes_of_each_size(self):
        for k in NEW:
            code = f"HFS6-{k}-500"
            props = self._props(k)
            rows = {r["item"]: r for r in proof.dimensions(code, props, None)}
            with self.subTest(size=k):
                for item in ("Slot mouth", "Slot cavity width", "Lip thickness", "Slot depth (face to floor)", "Slot floor half width"):
                    self.assertIn(item, rows)
                notes = " ".join(proof.notes(code, props, None))
                self.assertIn("S36", notes)
                if k in MASS_CONFLICT | AREA_CONFLICT:
                    self.assertIn("SOURCE CONFLICT", notes)
                self.assertNotIn("RULING (D)", notes)                                     # nothing is back-solved
                ind = proof.independent(code, props, {"spec_rows": []})
                self.assertEqual(sorted(r["published"] for r in ind)[:1], [min(pr.P[k].published_area, *pr.P[k].published_i)])


class Refused(unittest.TestCase):
    def test_only_the_30300_is_still_refused_as_not_modelled(self):
        self.assertEqual(ext.NOT_YET[6], set())
        with self.assertRaises(ext.CodeError):
            ext.parse("HFS6-30300-500")


if __name__ == "__main__":
    unittest.main()
