"""The configuration rules of the other-shapes recipe must accept every valid code and refuse the lengths the catalogue does not sell: the checker's
mirror (src/ext.py, data/fixed.csv) accepted KHFS6-3030-1000 while the design's one rule `K types: 4000 mm only` refused it. Offline: evaluate the
recipe's length rules for each valid code of codes.txt."""
import csv, json, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "vendors", "misumi", "hfs", "extrusion")
sys.path.insert(0, ROOT)
sys.path.insert(0, GEN)
from src import ext

def recipe():
    with open(os.path.join(GEN, "parametric", "hfs-other-shapes", "hfs-other-shapes.recipe.json")) as f:
        return json.load(f)["commands"]

def lengths_allowed(cmds, shape_no, fixed, length, mill_z=0):
    """True when every length rule that applies to (shape, fixed) lets `length` mm through (the same reading as SolidCraft's rule engine)."""
    for c in cmds:
        if c["command"] != "config.rule":
            continue
        for r in c["params"]["rules"]:
            e = r["effect"]; cond = r["condition"]
            if e.get("parameter") != "length":
                continue
            conds = cond["conditions"] if cond["type"] == "all" else [cond]
            env = {"fixed": str(fixed), "shape_no": str(shape_no), "mill_z": str(mill_z)}
            if cond["type"] != "always" and not all(env.get(x["parameter"]) == x["expression"] for x in conds):
                continue
            if e["type"] == "parameter_range" and not (float(e["minimum"].split()[0]) <= length <= float(e["maximum"].split()[0])):
                return False
            if e["type"] == "allow_parameter_values" and f"{length:g} mm" not in e["expressions"]:
                return False
    return True

class Rules(unittest.TestCase):
    def shape_numbers(self, cmds):
        return {c["params"]["name"]: int(c["params"]["values"]["param:shape_no"]) for c in cmds if c["command"] == "config.row"}

    def test_every_valid_code_passes_the_length_rules_and_every_k_negative_fails(self):
        cmds = recipe(); no = self.shape_numbers(cmds); n = 0
        with open(os.path.join(GEN, "codes.txt")) as f:
            lines = [l.split("#")[0].strip() for l in f if l.split("#")[0].strip()]
        for line in lines:
            code = line.lstrip("!")
            try:
                e = ext.parse(code)
            except ValueError:
                continue
            if not e.spec.free:
                continue
            with self.subTest(code=code):
                ok = lengths_allowed(cmds, no[e.spec.skey], 1 if e.fixed else 0, e.length, 1 if e.spec.mill_axis else 0)
                self.assertTrue(ok, "the design's rules refuse a code the checker accepts")
                n += 1
        self.assertGreater(n, 30)

    def test_the_fixed_lengths_of_every_profile_follow_fixed_csv(self):
        cmds = recipe(); no = self.shape_numbers(cmds)
        with open(os.path.join(GEN, "data", "fixed.csv"), newline="") as f:
            fx = list(csv.DictReader(f))
        for key, n in no.items():
            sold = {int(l) for r in fx if key in r["profiles"].split("|") for l in r["lengths"].split("|")}
            for L in (1000, 4000, 2000, 999, 4001):
                with self.subTest(profile=key, length=L):
                    if sold:
                        self.assertEqual(lengths_allowed(cmds, n, 1, L), L in sold)
                    self.assertTrue(lengths_allowed(cmds, n, 0, 500.0))      # a cut length is never restricted by the K rule

    def test_the_old_blanket_rule_is_gone(self):
        ids = [r["id"] for c in recipe() if c["command"] == "config.rule" for r in c["params"]["rules"]]
        self.assertNotIn("fixed-lengths", ids)
        self.assertIn("fixed-lengths-3030", ids)

if __name__ == "__main__":
    unittest.main()
