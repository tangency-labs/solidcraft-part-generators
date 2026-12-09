"""hfs-extrusion recipe, offline: the 2525 and 2550 sketches read their sizes from the configuration rows (core25, pitch25 and the
2550 cavity's void25_*), and under every row they must build the section the data describes. (A sketch of a suppressed feature is
still rebuilt under every row, so a name the 25 series sketches read must hold the same value on every row, and the 25 series
rows must not change a name the other profiles' sketches read: that is how the 2550 once came out as a 25 x 18.2 cavity.)"""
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

    # recipe parameter -> (profile whose data it holds, merged-row column): the names only the 25 series sketches read
    OWN = {"core25": ("2550", "core"), "pitch25": ("2550", "pitch"), "void25_hw": ("2550", "void_hw"), "void25_sh": ("2550", "void_sh"),
           "void25_fh": ("2550", "void_fh")}

    def test_25_series_parameters_hold_the_data_on_every_row(self):
        rows = {r["key"]: r for r in self.pr.ROWS}
        for row in self.rows:
            v = next(c["params"]["values"] for c in self.cmds if c["command"] == "config.row" and c["params"]["name"] == row)
            for par, (prof, col) in self.OWN.items():
                with self.subTest(row=row, parameter=par):
                    self.assertAlmostEqual(float(v["param:" + par]), float(rows[prof][col]), places=9)

    def test_25_series_rows_leave_the_other_profiles_names_alone(self):
        base = next(c["params"]["values"] for c in self.cmds if c["command"] == "config.row" and c["params"]["name"] == "2040")
        for row in ("2525", "2550"):
            v = next(c["params"]["values"] for c in self.cmds if c["command"] == "config.row" and c["params"]["name"] == row)
            for name in ("pitch", "core", "void_hw", "void_sh", "void_hh", "void_r", "bore_d"):
                with self.subTest(row=row, parameter=name):
                    self.assertEqual(v["param:" + name], base["param:" + name])

    def test_25_series_outline_is_the_data_outline_under_every_row(self):
        for prof in ("2525", "2550"):
            want = {key(p) for p in [(x, y) for x, y, _ in self.pr.outline(self.pr.P[prof])]}
            for row in self.rows:
                with self.subTest(profile=prof, row=row):
                    env = values(self.cmds, row)
                    got = {key(p) for p in outline_points(self.cmds, f"Profile{prof}", env)}
                    self.assertEqual(got, want)

    def test_2550_cavity_is_the_data_cavity_under_every_row(self):
        want = {key((x, y)) for x, y, _ in self.pr.void_outline(self.pr.P["2550"])}
        i = next(k for k, c in enumerate(self.cmds) if c["command"] == "sketch.create" and c["params"]["name"] == "Profile2550")
        cav = next(c for c in self.cmds[i:] if c["command"] == "sketch.line" and len(c["params"]["points"]) == 12)
        for row in self.rows:
            with self.subTest(row=row):
                env = values(self.cmds, row)
                self.assertEqual({key((ev(a, env), ev(b, env))) for a, b in cav["params"]["points"]}, want)

    def test_25_series_sketches_read_only_names_every_row_holds_alike(self):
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
            self.assertFalse(varying, f"{prof} sketch reads {sorted(varying)}, which differs between rows")


if __name__ == "__main__":
    unittest.main()
