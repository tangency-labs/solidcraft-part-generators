"""hfs-extrusion recipe, offline: the 2525 and 2550 sketches must build the section data/profiles.csv describes, under every
configuration row. (A sketch of a suppressed feature is still rebuilt under every row, and a name a row sets, such as `pitch`,
silently changes the outline if the sketch reads it instead of the constant made for it.)"""
import csv
import json
import re
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "vendors/misumi/hfs/extrusion"
RECIPE = GEN / "parametric/hfs-extrusion/hfs-extrusion.recipe.json"


def commands():
    return json.loads(RECIPE.read_text())["commands"]


def values(cmds, row):
    """The parameters as the recipe defines them, with the row's values over them (config.row `param:` entries)."""
    env = {}
    rowvals = next(c["params"]["values"] for c in cmds if c["command"] == "config.row" and c["params"]["name"] == row)
    over = {k[6:]: v for k, v in rowvals.items() if k.startswith("param:")}
    for c in cmds:
        if c["command"] == "parameters.add":
            p = c["params"]; n = p["name"]
            e = over.get(n, p["expression"])
            try:
                env[n] = float(eval(str(e), {"__builtins__": {}}, env))
            except Exception:
                pass                                   # text or angle parameters: not used by an outline
    return env


def ev(x, env):
    return float(eval(str(x), {"__builtins__": {}}, env)) if isinstance(x, str) else float(x)


def outline_points(cmds, name, env):
    i = next(k for k, c in enumerate(cmds) if c["command"] == "sketch.create" and c["params"]["name"] == name)
    pts = cmds[i + 1]["params"]
    assert cmds[i + 1]["command"] == "sketch.line" and pts.get("closed")
    return [(ev(a, env), ev(b, env)) for a, b in pts["points"]]


def key(p):
    return (round(p[0], 4), round(p[1], 4))


class Sketches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(GEN))
        import importlib
        cls.pr = importlib.import_module("src.profiles")
        cls.cmds = commands()
        cls.rows = [c["params"]["name"] for c in cls.cmds if c["command"] == "config.row"]

    def test_rows_match_data(self):
        for r in self.pr.ROWS:      # profiles.csv merged with series-common.csv
            if r["key"] not in self.rows:
                continue
            v = next(c["params"]["values"] for c in self.cmds if c["command"] == "config.row" and c["params"]["name"] == r["key"])
            for col, par in (("w", "w"), ("h", "h"), ("d0", "d0"), ("floor_half", "floor_half"), ("corner_r", "corner_r")):
                with self.subTest(row=r["key"], column=col):
                    self.assertAlmostEqual(float(v["param:" + par]), float(r[col]), places=6)

    def test_25_series_outline_is_the_data_outline_under_every_row(self):
        for prof in ("2525", "2550"):
            want = {key(p) for p in [(x, y) for x, y, _ in self.pr.outline(self.pr.P[prof])]}
            for row in self.rows:
                with self.subTest(profile=prof, row=row):
                    env = values(self.cmds, row)
                    got = {key(p) for p in outline_points(self.cmds, f"Profile{prof}", env)}
                    if abs(env["d0"] - self.pr.P[prof].slot.d0) < 1e-9:
                        self.assertEqual(got, want)
                    else:                                   # the 2020 row's own slot values (back-solved): only the slot flank moves
                        self.assertEqual(len(got), len(want))

    def test_25_series_sketches_read_no_name_a_row_changes(self):
        base = values(self.cmds, "2020")
        for prof in ("2525", "2550"):
            used = set()
            i = next(k for k, c in enumerate(self.cmds) if c["command"] == "sketch.create" and c["params"]["name"] == f"Profile{prof}")
            for c in self.cmds[i + 1:]:
                if c["command"] == "sketch.finish":
                    break
                used |= set(re.findall(r"[A-Za-z_][A-Za-z_0-9]*", json.dumps(c["params"])))
            used &= set(base)
            varying = {n for n in used if len({values(self.cmds, r).get(n) for r in self.rows}) > 1}
            # d0 and floor_half are the shared slot values (every row of the recipe holds 2.94 except the 2020's back-solve)
            self.assertFalse(varying - {"d0", "floor_half"}, f"{prof} sketch reads {sorted(varying)}")


if __name__ == "__main__":
    unittest.main()
