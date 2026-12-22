"""MISUMI HFS extrusion generator, RULING (E): the series-common table, the loader's refusal of a profile's own copy of a shared value, the
check that two profiles of a series carry the same shared values, and the recipe's agreement with the table. No SolidCraft needed."""
import copy, dataclasses, json, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "vendors", "misumi", "hfs", "extrusion")
sys.path.insert(0, ROOT)
sys.path.insert(0, GEN)
from runtime.table import read_csv
from src import common, profiles as pr


class Loader(unittest.TestCase):
    def setUp(self):
        self.prof = read_csv(os.path.join(GEN, "data", "profiles.csv"))
        self.common = read_csv(os.path.join(GEN, "data", "series-common.csv"))

    def test_merges_every_profile(self):
        rows = common.merge(self.prof, self.common)
        self.assertEqual([r["key"] for r in rows], [r["key"] for r in self.prof])
        r2020 = rows[0]
        self.assertEqual((r2020["d0"], r2020["floor_half"], r2020["corner_r"], r2020["bores"]), ("2.94", "2.94", "1.0", "0:0:4.2"))
        self.assertEqual({r["fweb"] for r in rows if r["key"] in ("4060", "4080")}, {"1.5"})
        self.assertEqual(next(r for r in rows if r["key"] == "4040")["cross_web"], "1.5")

    def test_refuses_a_profile_that_keeps_its_own_value(self):
        prof = copy.deepcopy(self.prof)
        for r in prof:
            r["d0"] = ""
        next(r for r in prof if r["key"] == "2020")["d0"] = "2.9"
        with self.assertRaisesRegex(ValueError, "profile 2020 carries its own value.*d0"):
            common.merge(prof, self.common)

    def test_refuses_a_back_solved_web_on_one_profile(self):
        prof = copy.deepcopy(self.prof)
        for r in prof:
            r.setdefault("fweb", "")
        next(r for r in prof if r["key"] == "4060")["fweb"] = "1.576"
        with self.assertRaisesRegex(ValueError, "4060 carries its own value.*fweb"):
            common.merge(prof, self.common)

    def test_refuses_unknown_profile_field_and_empty_value(self):
        for edit, msg in ((lambda r: r.update(applies="9999"), "unknown profile"), (lambda r: r.update(fills="nope"), "unknown field"),
                          (lambda r: r.update(value=""), "no value")):
            c = copy.deepcopy(self.common); edit(c[0])
            with self.assertRaisesRegex(ValueError, msg):
                common.merge(self.prof, c)

    def test_every_shared_value_has_a_source_and_a_citing_row(self):
        for r in self.common:
            self.assertTrue(r["source"] and r["page"] and r["status"] and r["rows"], r["name"])


class Consistency(unittest.TestCase):
    def test_loaded_profiles_agree(self):
        self.assertEqual(pr.shared_mismatches(5), [])

    def test_a_profile_with_its_own_floor_is_found(self):
        p = dict(pr.P)
        p["2020"] = dataclasses.replace(p["2020"], slot=dataclasses.replace(p["2020"].slot, d0=2.9, floor_half=2.9))
        out = pr.shared_mismatches(5, p)
        self.assertTrue(any("2020 floor_half is 2.9" in m for m in out), out)
        self.assertTrue(any(m.startswith("slot_floor:") for m in out), out)

    def test_a_back_solved_web_is_found(self):
        p = dict(pr.P)
        p["4060"] = dataclasses.replace(p["4060"], hollow=dataclasses.replace(p["4060"].hollow, fweb=1.576))
        out = pr.shared_mismatches(5, p)
        self.assertTrue(any("4060.fweb" in m for m in out), out)

    def test_values_that_differ_across_field_names_are_found(self):
        p = dict(pr.P)
        p["4060"] = dataclasses.replace(p["4060"], hollow=dataclasses.replace(p["4060"].hollow, arm_hw=2.1))
        self.assertTrue(any(m.startswith("arm_hw:") for m in pr.shared_mismatches(5, p)))


class Recipe(unittest.TestCase):
    """The recipe's configuration rows (and parameter defaults) hold the same shared values as the table."""
    PARAM = {"corner_r": ["corner_r"], "tip_r": ["tip_r"], "mouth": ["mouth"], "lip": ["lip"], "cavity": ["cavity"], "d0": ["d0"],
             "floor_half": ["floor_half"], "depth": ["depth"], "groove_d": ["groove_d"], "groove_w": ["groove_w"], "pitch": ["pitch"],
             "core": ["core"], "void_hw": ["void_hw"], "void_sh": ["void_sh"], "void_r": ["void_r"], "web": ["cross_web", "fweb"],
             "arm_hw": ["cross_arm_hw", "arm_hw"], "arm_r": ["cross_arm_r", "arm_r"], "notch_a": ["cross_notch_deg", "notch_deg"],
             "notch_r": ["cross_notch_r", "notch_r"], "bore_d": ["bore_d"], "fweb": ["fweb"], "mweb": ["mweb"], "core_r": ["core_r"],
             "wh_h": ["wrench_h"], "wh_j": ["wrench_j"], "wh_k": ["wrench_k"], "wh_d": ["wrench_d"]}
    # The 2525 and 2550 rows hold the 2040's values for the names the other profiles' sketches read (pitch, core, bore_d, void_*): those
    # sketches are rebuilt under every row, and the 25 series has its own parameters (core25, pitch25, void25_*), checked against the data
    # in tests/test_hfs_recipe.py.
    def _expected(self, key, name):
        sh = common.shared_for("2040" if key in ("2525", "2550") and not name.startswith("wh_") else key, read_csv(os.path.join(GEN, "data", "series-common.csv")))
        for f in self.PARAM[name]:
            if f in sh:
                return float(sh[f][1].split("|")[0])
        return None

    def test_recipe_equals_series_common(self):
        lines = [json.loads(l.rstrip().rstrip(",")) for l in open(os.path.join(GEN, "parametric", "hfs-extrusion", "hfs-extrusion.recipe.json"))
                 if l.startswith('{"command"')]
        seen = 0
        for c in lines:
            if c["command"] == "parameters.add" and c["params"]["name"] in self.PARAM:     # the default: the 2020's value
                items = [("2020", c["params"]["name"], c["params"]["expression"])]
            elif c["command"] == "config.row":
                key = c["params"]["name"]
                items = [(key, k[6:], v) for k, v in c["params"]["values"].items() if k.startswith("param:") and k[6:] in self.PARAM]
            else:
                continue
            for key, name, v in items:
                want = self._expected(key, name)
                if want is None:
                    continue
                self.assertAlmostEqual(float(v), want, places=9, msg=f"{c['command']} {c['params'].get('name')} {name}")
                seen += 1
        self.assertGreater(seen, 100)


class DensityProvenance(unittest.TestCase):
    """data/materials.csv states, beside each density, the profiles it was back-solved from, the ones left out and the fitted range, so
    a split such as 2.72 / 2.71 between material groups is visibly data-driven. Those columns must equal what density() computes."""
    def test_materials_columns_equal_the_back_solve(self):
        for r in read_csv(pr.DATA / "materials.csv"):
            name, _, grp = r["material"].partition(" [")      # "<material> [<source id>]": a group of one source (S33 p.2689)
            d = pr.density(name, grp.rstrip("]"))
            with self.subTest(material=r["material"]):
                self.assertEqual(r["fitted_from"], "|".join(d.used))
                self.assertEqual(r["left_out"], "|".join(d.left_out))
                want = "" if d.basis == "nominal" or d.lo != d.lo else f"{d.lo:.3f} to {d.hi:.3f}"
                self.assertEqual(r["fit_range"], want)


if __name__ == "__main__":
    unittest.main()
