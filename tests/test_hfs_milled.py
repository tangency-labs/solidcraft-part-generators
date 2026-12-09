"""MISUMI HFS extrusion generator, the milled HFSP5 (S35 p.2690): the loader rules (T and A follow from the base section and the milled depth,
the milled lip is the printed 1.6), the exact clip of the section by the two milling planes, the parse rules, the tables of both designs and the
recipes' milling boxes. No SolidCraft and no PDF library needed."""
import json, math, os, sys, types, unittest
from unittest.mock import patch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "vendors", "misumi", "hfs", "extrusion")
sys.path.insert(0, ROOT)
sys.path.insert(0, GEN)
from runtime.table import read_csv
with patch.dict(sys.modules, {"pypdf": types.SimpleNamespace(PdfReader=None),
                              "pypdf.generic": types.SimpleNamespace(ContentStream=None)}):
    from src import check, ext, profiles as pr

MILLED = read_csv(os.path.join(GEN, "data", "milled.csv"))
SIZES = ["2020", "4020", "2040", "2525", "5025", "2550", "6020", "2060", "8020", "2080", "4040", "6040", "4060", "8040", "4080", "404020"]


def recipe(design):
    with open(os.path.join(GEN, "parametric", design, design + ".recipe.json")) as f:
        return [json.loads(l.rstrip().rstrip(",")) for l in f if l.strip() not in ("", '{"commands": [', "]}")]


class Loader(unittest.TestCase):
    def test_sixteen_sizes_each_cut_from_its_base(self):
        self.assertEqual(sorted(r["size"] for r in MILLED), sorted(SIZES))
        for r in MILLED:
            with self.subTest(size=r["size"]):
                p = pr.P["P" + r["size"]]; b = pr.P[r["base"]]
                self.assertEqual((p.base, p.mill_axis, p.skey), (r["base"], r["axis"], r["base"]))
                self.assertAlmostEqual(p.mill, 0.4)
                across, along = (b.h, b.w) if r["axis"] == "Z" else (b.w, b.h)
                self.assertAlmostEqual(float(r["t"]), across - 0.8)
                self.assertAlmostEqual(float(r["a"]), along)
                self.assertAlmostEqual(p.slot.lip - p.mill, 1.6)

    def test_extent_is_t_across_and_a_along(self):
        for r in MILLED:
            p = pr.P["P" + r["size"]]
            t, a = float(r["t"]), float(r["a"])
            self.assertEqual(p.extent, (a, t) if r["axis"] == "Z" else (t, a))

    def test_wrong_t_is_refused(self):
        bad = dict(next(r for r in MILLED if r["size"] == "2020"), t="19.3")
        with self.assertRaises(ValueError):
            pr._milled_profile(bad)

    def test_the_milled_depth_is_a_shared_value(self):
        self.assertEqual({p.mill_d for k, p in pr.P.items() if k in {r["base"] for r in MILLED}}, {0.4})


class Clip(unittest.TestCase):
    def test_2020_removed_area(self):
        """The two strips of the 2020's outline, each 0.4 deep: the face between the R1 corner rounds, less the slot mouth 6 and its R0.3 tip rounds
        (the numeric integral of the strip's width, 10.4173338 mm2, taken independently of the clip code)."""
        p = pr.P["P2020"]
        removed = pr.expected_area(pr._unmilled(p)) - pr.expected_area(p)
        self.assertAlmostEqual(removed, 10.4173338, places=5)

    def test_every_size_loses_area_and_keeps_its_cavities_clear(self):
        for r in MILLED:
            p = pr.P["P" + r["size"]]
            with self.subTest(size=r["size"]):
                self.assertTrue(pr.inner_clear(p))
                self.assertLess(pr.expected_area(p), pr.expected_area(pr._unmilled(p)))

    def test_clip_of_a_square_is_exact(self):
        sq = [("L", (0, 0), (2, 0)), ("L", (2, 0), (2, 2)), ("L", (2, 2), (0, 2)), ("L", (0, 2), (0, 0))]
        cut = pr.clip_loop(sq, 1, 1.5, True)
        self.assertAlmostEqual(pr.loop_integrals(cut)[0], 3.0)

    def test_moments_are_below_the_unmilled_ones(self):
        for k in ("2020", "4040", "404020"):
            with self.subTest(base=k):
                self.assertLess(sum(pr.expected_moments(pr.P["P" + k])), sum(pr.expected_moments(pr._unmilled(pr.P["P" + k]))))

    def test_milled_slots_count(self):
        self.assertEqual(check.milled_slots(pr.P["P2020"]), 2)
        self.assertEqual(check.milled_slots(pr.P["2020"]), 0)


class Parse(unittest.TestCase):
    def test_every_size_parses(self):
        for tok in SIZES:
            with self.subTest(size=tok):
                e = ext.parse(f"HFSP5-{tok}-500")
                self.assertEqual(e.length, 500)
                self.assertIn("milled", e.description)

    def test_length_range(self):
        ext.parse("HFSP5-2020-100"); ext.parse("HFSP5-2020-3000")
        for L in ("99.5", "3000.5", "50", "4000"):
            with self.subTest(length=L), self.assertRaises(ValueError):
                ext.parse(f"HFSP5-2020-{L}")

    def test_no_fixed_length_type(self):
        with self.assertRaises(ValueError):
            ext.parse("KHFSP5-2020-1000")

    def test_unknown_size_and_foreign_sizes(self):
        for c in ("HFSP5-3030-500", "HFSP5-1515-500", "HFS5-4020-500"):
            with self.subTest(code=c), self.assertRaises(ValueError):
                ext.parse(c)

    def test_taps_are_modelled(self):
        self.assertEqual(ext.parse("HFSP5-2020-300-TPW").end_tap, "LR")

    def test_counterbore_and_wrench_drill_are_valid_but_refused(self):
        for a in ("Z5", "Z6", "XA20", "XE12", "D7", "AV100", "EV1900"):
            with self.subTest(alt=a):
                with self.assertRaises(ext.NotModelled):
                    ext.parse(f"HFSP5-2020-500-{a}")

    def test_other_alterations_are_invalid(self):
        for a in ("LCH", "SC", "FL", "X5", "XF20", "XA", "XA2.0.1", "Z7"):
            with self.subTest(alt=a):
                with self.assertRaises(ValueError) as cm:
                    ext.parse(f"HFSP5-2020-500-{a}")
                self.assertNotIsInstance(cm.exception, ext.NotModelled)


class Routing(unittest.TestCase):
    def test_404020_is_a_free_section_the_others_are_not(self):
        self.assertTrue(ext.parse("HFSP5-404020-500").spec.free)
        self.assertFalse(ext.parse("HFSP5-4040-500").spec.free)

    def test_tables(self):
        for d, want in (("hfs-extrusion", 16), ("hfs-other-shapes", 1)):
            rows = read_csv(os.path.join(GEN, "parametric", d, "tables", "milled.csv"))
            self.assertEqual(len(rows), want if d == "hfs-other-shapes" else 15)
        rows = read_csv(os.path.join(GEN, "parametric", "hfs-other-shapes", "tables", "milled.csv"))
        self.assertEqual((rows[0]["key"], rows[0]["axis"], rows[0]["mill"]), ("P404020", "Z", "0.4"))


class Recipes(unittest.TestCase):
    NAMES = {"hfs-extrusion": ["MillTop", "MillBottom", "MillRight", "MillLeft"], "hfs-other-shapes": ["MillTop", "MillBottom"]}

    def test_every_row_suppresses_the_boxes_and_each_has_a_rule_pair(self):
        for d, names in self.NAMES.items():
            cmds = recipe(d)
            rows = [c for c in cmds if c["command"] == "config.row"]
            rules = {r["id"] for c in cmds if c["command"] == "config.rule" for r in c["params"]["rules"]}
            built = [c["params"]["name"] for c in cmds if c["command"] == "solid.box"]
            self.assertEqual(built, names)
            for n in names:
                self.assertIn(n + "-on", rules); self.assertIn(n + "-off", rules)
                for r in rows:
                    self.assertIs(r["params"]["values"]["suppress:" + n], True)

    def test_boxes_are_cuts_and_configured(self):
        for d, names in self.NAMES.items():
            cmds = recipe(d)
            self.assertTrue(all(c["params"]["operation"] == "cut" for c in cmds if c["command"] == "solid.box"))
            cf = next(c for c in cmds if c["command"] == "config.configure")["params"]
            for n in names:
                self.assertIn(n, cf["features"])

    def test_length_rules(self):
        for d in self.NAMES:
            ids = {r["id"] for c in recipe(d) if c["command"] == "config.rule" for r in c["params"]["rules"]}
            self.assertIn("length-range-milled-mill_z", ids)


if __name__ == "__main__":
    unittest.main()


class _Edge:
    def __init__(self, a, b, arc=False, c=None, r=0.0):
        self.a, self.b, self.arc, self.c, self.r, self.full, self.sw = a, b, arc, c, r, False, 0.0


def _props(sp):
    """A stand-in for tools/proof's section properties, built from the Python mirror's own exact outline (no SolidCraft): straight edges and the arcs' counts."""
    import math
    loops = []; radii = {}
    if sp.free:
        segs = pr.milled_free(sp).loops["outer"]
    else:
        segs = pr.milled_outer(sp)[1]
    lp = []
    for s in segs:
        if s[0] == "L":
            lp.append(_Edge(s[1], s[2]))
        else:
            lp.append(_Edge((0, 0), (0, 0), True, s[1], s[2])); radii[f"{s[2]:g}"] = radii.get(f"{s[2]:g}", 0) + 1
    loops.append(lp)
    bores = list(sp.bores) + list(sp.loop_bores)
    for bx, by, d in bores:
        radii[f"{d / 2:g}"] = radii.get(f"{d / 2:g}", 0) + 1
    xs = [q[0] for s in segs for q in ([s[1], s[2]] if s[0] == "L" else [(s[1][0] + s[2], s[1][1])])]
    u0, u1 = min(s[1][0] if s[0] == "L" else s[1][0] - s[2] for s in segs), max(s[1][0] if s[0] == "L" else s[1][0] + s[2] for s in segs)
    # the extent is the clipped outline's own: lines carry it (the milled faces are lines)
    ex = [q for s in segs if s[0] == "L" for q in (s[1], s[2])]
    return {"loops": loops, "radii": radii, "bbox": (min(q[0] for q in ex), max(q[0] for q in ex), min(q[1] for q in ex), max(q[1] for q in ex)),
            "area": pr.expected_area(sp), "Iu": 0.0, "Iv": 0.0}


class ProofSheet(unittest.TestCase):
    """src/proof.py for the HFSP5: the drawing choice, the rows (T, A, milled lip, derived depth), the not-independent area consistency row and the notes."""
    @classmethod
    def setUpClass(cls):
        with patch.dict(sys.modules, {"pypdf": types.SimpleNamespace(PdfReader=None), "pypdf.generic": types.SimpleNamespace(ContentStream=None)}):
            from src import proof
        cls.proof = proof

    def rows(self, code):
        e = ext.parse(code); props = _props(e.spec)
        return {r["item"].split(" (")[0].split(":")[0]: r for r in self.proof.milled_dimensions(code, props, None)}, props

    def test_the_page_drawings_are_for_the_shapes_it_draws(self):
        for k in ("P2020", "P2525", "P2040", "P404020"):
            d = self.proof.DRAWINGS[k]
            self.assertTrue(d["schematic"]); self.assertIn("2690", d["url"])
        self.assertNotIn("P4040", self.proof.DRAWINGS)

    def test_drawing_choice_and_the_milled_faces_excluded(self):
        for code, base in (("HFSP5-2040-500", "2040"), ("HFSP5-2020-500", "2020"), ("HFSP5-404020-500", "404020")):   # to scale, not p.2690's schematic
            d = self.proof.drawing(code)
            self.assertEqual(d["clip"], self.proof.DRAWINGS[base]["clip"], code); self.assertTrue(d["base_drawing"], code)
        d = self.proof.drawing("HFSP5-4040-500")
        self.assertNotIn("2690", d["url"])
        self.assertEqual(d["size_mm"], (40.0, 40.0))
        self.assertTrue(d["base_drawing"])
        self.assertTrue(all(abs(abs(v) - 20.0) < 1e-9 for u, v, r in d["exclude"]))     # the faces at +-20 (axis Z)
        d = self.proof.drawing("HFSP5-6040-500")                                         # axis Y: the faces at u = +-w/2 of the 4060
        self.assertTrue(all(abs(abs(u) - 20.0) < 1e-9 for u, v, r in d["exclude"]))

    def test_rows_agree_with_the_printed_values(self):
        for code in ("HFSP5-2020-500", "HFSP5-4040-500", "HFSP5-2040-500", "HFSP5-4020-500", "HFSP5-404020-500", "HFSP5-6040-500"):
            e = ext.parse(code); sp = e.spec
            rows, props = self.rows(code)
            with self.subTest(code=code):
                t = next(r for k, r in rows.items() if k.startswith("T"))
                self.assertAlmostEqual(t["printed"], t["ours"], places=6)
                a = next(r for k, r in rows.items() if k.startswith("A"))
                self.assertAlmostEqual(a["printed"], a["ours"], places=6)
                lip = next(r for k, r in rows.items() if k.startswith("Lip thickness"))
                self.assertAlmostEqual(lip["printed"], 1.6); self.assertAlmostEqual(lip["ours"], 1.6, places=6)
                depth = next(r for k, r in rows.items() if k.startswith("Milled depth"))
                self.assertIsNone(depth["printed"]); self.assertTrue(depth["not_independent"]); self.assertAlmostEqual(depth["ours"], 0.4)
                self.assertIn("NOT printed", depth["note"])
                for k in ("Slot mouth", "Slot cavity width"):
                    r = rows[k]; self.assertAlmostEqual(r["printed"], r["ours"], places=6)

    def test_the_removed_tip_rounds_row_is_only_for_unmilled_slots(self):
        rows, _ = self.rows("HFSP5-2020-500")
        self.assertTrue(any(k.startswith("Lip-tip rounds") for k in rows))
        self.assertEqual(self.proof.check_milled_slots(ext.parse("HFSP5-2020-500").spec), 2)

    def test_independent_has_one_consistency_row_marked_not_independent(self):
        for code in ("HFSP5-4040-500", "HFSP5-404020-500", "HFSP5-2040-500"):
            sp = ext.parse(code).spec; props = _props(sp)
            ind = self.proof.milled_independent(code, props, {})
            self.assertEqual(len(ind), 1)
            self.assertTrue(ind[0]["not_independent"])
            self.assertIn("p.2690 prints no area", ind[0]["how"])
            self.assertAlmostEqual(ind[0]["published"], pr.P[sp.base].published_area - self.proof.milled_removed_area(sp))
            with self.subTest(code=code):
                if "conflict" in ind[0]:        # the base section's declared source conflict (data/conflicts.csv) carries over: the gap is that conflict, not the strip
                    self.assertEqual(ind[0]["conflict"], self.proof.CONFLICTS[(sp.skey, "area")])
                else:
                    self.assertLess(abs(ind[0]["ours"] / ind[0]["published"] - 1), 0.003)

    def test_a_base_conflict_carries_over(self):
        sp = ext.parse("HFSP5-2525-500").spec
        row = self.proof.milled_independent("HFSP5-2525-500", _props(sp), {})[0]
        self.assertIn("conflict", row)

    def test_notes_say_plainly_nothing_is_printed(self):
        n = " ".join(self.proof.milled_notes("HFSP5-4040-500", _props(ext.parse("HFSP5-4040-500").spec), {"segments": []}))
        self.assertIn("prints no sectional area, mass or moment", n)
        self.assertIn("not printed", n)
        n2 = " ".join(self.proof.milled_notes("HFSP5-404020-500", _props(ext.parse("HFSP5-404020-500").spec), {"segments": []}))
        self.assertIn("schematic", n2); self.assertIn("HFS5 404020 drawing", n2)


class ReaderKeys(unittest.TestCase):
    """The design tables hand numeric-looking cells (the base section 2020) back as numbers; resolve() must return the configuration as
    text, so a base key read from the milled table goes through ktext() in both readers (CI: "resolve() must give `configuration` as text")."""
    def test_the_base_section_key_is_read_as_text(self):
        import re
        for d in ("hfs-extrusion", "hfs-other-shapes"):
            with open(os.path.join(GEN, "parametric", d, "generator.rhai")) as fh:
                src = fh.read()
            self.assertIn("fn ktext(x)", src, d)
            reads = re.findall(r'[^(\s]*\(?table\("milled", mk, "base"\)', src)
            self.assertTrue(reads, d)
            self.assertTrue(all(r.startswith("ktext(") for r in reads), (d, reads))


class WallProbes(unittest.TestCase):
    """A wall measured from an outer face starts at the face as milled: on the HFSP5's two milled faces that is `mill` in from the base
    section's face, and the expected wall is that much thinner (CI round 2: the 4040, 4060, 4080, 6020, 8020 and 8040 expected the base 2 / 3.5
    and measured 1.6 / 3.1)."""
    def test_outer_face_probes_lie_on_the_milled_section(self):
        for size in sorted(pr.MILLED):
            e = ext.parse(f"HFSP5-{size}-500"); sp = e.spec
            half_w, half_h = sp.w / 2 - (sp.mill if sp.mill_axis == "Y" else 0.0), sp.h / 2 - (sp.mill if sp.mill_axis == "Z" else 0.0)
            rows = check.free_probes(e, 250.0) if sp.free else check.probes(e, 250.0)
            for lab, spec, src, cmd in rows:
                for it in cmd["params"]["items"]:
                    _, y, z = it["point"]
                    self.assertLessEqual(abs(y), half_w + 1e-9, (size, lab, it["point"]))
                    self.assertLessEqual(abs(z), half_h + 1e-9, (size, lab, it["point"]))
                if "outer face" in lab:
                    a, b = (it["point"] for it in cmd["params"]["items"])
                    self.assertAlmostEqual(spec, math.dist(a, b), 9, (size, lab))

    def test_a_wall_on_a_milled_face_is_the_base_value_less_the_milling(self):
        for size, base in (("4040", "4040"), ("6020", "2060"), ("8040", "4080")):
            milled = {l: s for l, s, *_ in check.probes(ext.parse(f"HFSP5-{size}-500"), 250.0)}
            plain = {l: s for l, s, *_ in check.probes(ext.parse(f"HFS5-{base}-500"), 250.0)}
            walls = [l for l in milled if "outer face" in l]
            self.assertTrue(walls, size)
            self.assertTrue(any(abs(plain[l] - milled[l] - 0.4) < 1e-9 for l in walls), (size, {l: (plain[l], milled[l]) for l in walls}))


class BaseDrawingExclusions(unittest.TestCase):
    """On the HFS5 drawing an HFSP5 is overlaid on, the milled faces are left out end to end, both corners included (the milling cuts them too)."""
    def test_both_ends_of_each_milled_face_are_left_out(self):
        with patch.dict(sys.modules, {"pypdf": types.SimpleNamespace(PdfReader=None), "pypdf.generic": types.SimpleNamespace(ContentStream=None)}):
            from src import proof as prf
        for code in ("HFSP5-4040-500", "HFSP5-4020-500", "HFSP5-8040-500"):
            e = ext.parse(code); sp = e.spec; d = prf.milled_drawing(e)
            self.assertTrue(d.get("base_drawing"), code)      # these three are overlaid on their HFS5 section's drawing
            along, across = (sp.w, sp.h) if sp.mill_axis == "Z" else (sp.h, sp.w)
            i = 0 if sp.mill_axis == "Z" else 1
            for side in (1, -1):
                us = sorted(c[i] for c in d["exclude"] if c[1 - i] == side * across / 2)
                self.assertAlmostEqual(us[0], -along / 2, 9, code); self.assertAlmostEqual(us[-1], along / 2, 9, code)
                self.assertTrue(all(b - a <= 3.0 + 1e-9 for a, b in zip(us, us[1:])), code)
