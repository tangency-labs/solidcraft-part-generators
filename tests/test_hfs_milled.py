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
