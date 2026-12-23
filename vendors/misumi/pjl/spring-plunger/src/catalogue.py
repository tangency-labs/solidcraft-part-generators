"""MISUMI micro spring pins JJPPN and spring plungers PJLTP, PJHTP, PJLH, PJLR, PJHR: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml):
  - S1: MISUMI FA catalog 2019 US, p.1760 "Micro Spring Pins / Spring Plungers, Tapped Plungers" and p.1761 "With Hex Socket / With Hex Nose"
Every plunger lies along X with the pin fully out: the pin nose is x = 0, the body follows on +X.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
PAGE = "1760-1761"
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
FIGURE = {r["key"]: float(r["value"]) for r in read_csv(DATA / "figure.csv")}
DRILL = {r["key"]: float(r["value"]) for r in read_csv(DATA / "appearance.csv")}
CODE = re.compile(r"^(JJPPN)([0-9]{1,2})-([0-9]\.[0-9])(-NT[0-9])?$|^(PJLTP|PJHTP|PJLH|PJLR|PJHR)([0-9]{1,2})-([0-9]{1,2})$")


def down(value):
    """Rounded down to 0.1 mm, as every scaled size is."""
    return math.floor(value * 10 + 1e-6) / 10


def rows(name):
    out = {}
    for raw in read_csv(DATA / (name + ".csv")):
        row = {}
        for key, value in raw.items():
            try:
                row[key] = float(value)
            except ValueError:
                row[key] = value
        row["key"] = raw["key"]
        out[raw["key"]] = row
    return out


def with_scaled(family, row):
    """The sizes the page does not print, scaled from its own drawing: the smallest result against every printed length."""
    f = FIGURE
    if family == "jjppn":
        row["size"] = float(row["key"])
        row["collar_af"] = row["h"] - .5
        # The rod under the spring carries no letter: scaled against every printed diameter of its drawing.
        row["rod_d"] = down(min(f["jj_rod"] / f[drawn] * row[key] for drawn, key in
                                (("jj_tip", "tip_d"), ("jj_h", "h"), ("jj_boss", "boss_d"), ("jj_d1", "pin_d"))))
    else:
        key = {"pjtp": "tp", "pjlh": "lh", "pjr": "hr"}[family]
        against = [f[key + "_end"] / f[key + "_m"] * row["size"]]
        if key != "hr":
            against.append(f[key + "_end"] / f[key + "_d"] * row["pin_d"])
        row["end_d"] = down(min(against))
        row["reduced"] = 1.0 if row["l"] > row["l1"] else 0.0
    if family == "pjtp":
        row["drill"] = DRILL[row["tap"]]
        row["tap_size"] = float(row["tap"][1:])
    if family == "pjr":
        row["socket_h"] = down(min(f["hr_depth"] / f["hr_l"] * row["l"], f["hr_depth"] / f["hr_l1"] * row["l1"], f["hr_depth"] / f["hr_s"] * row["stroke"]))
    return row


TABLES = {family: {key: with_scaled(family, row) for key, row in rows(family).items()} for family in ("jjppn", "pjtp", "pjlh", "pjr")}
JJPPN_ROWS, PJTP_ROWS, PJLH_ROWS, PJR_ROWS = (list(TABLES[f].values()) for f in ("jjppn", "pjtp", "pjlh", "pjr"))


@dataclass
class Plunger:
    code: str
    type: str
    family: str
    key: str                              # the configuration row
    values: dict = field(default_factory=dict)
    page: str = PAGE
    source: str = "S1"

    @property
    def stroke(self):
        return self.values["stroke"]

    @property
    def overall(self):
        v = self.values
        if self.family == "jjppn":
            return sum(v[k] for k in ("m", "b", "l1", "t", "l", "st", "l2"))
        return v["stroke"] + v["l"]

    @property
    def diameter(self):
        v = self.values
        return v["h"] if self.family == "jjppn" else v["size"]


def nearest(wanted, offered):
    return min(offered, key=lambda v: (abs(v - wanted), v))


def listed(values):
    return ", ".join(str(v) for v in values)


def pin_code(name, size, d, nut):
    row = TABLES["jjppn"].get(size)
    if row is None:
        near = str(nearest(int(size), [int(k) for k in TABLES["jjppn"]]))
        tip = "%g" % TABLES["jjppn"][near]["tip_d"]
        raise ValueError(f"{name}: M{size} is not offered for JJPPN (2019 US catalog p.1760); offered: 2, 3, 4, 5; did you mean JJPPN{near}-{tip}?")
    tip = "%g" % row["tip_d"]
    if d != tip:
        raise ValueError(f"{name}: D is {tip} for JJPPN{size} (2019 US catalog p.1760); did you mean JJPPN{size}-{tip}?")
    if nut:
        raise ValueError(f"{name}: the nuts alteration {nut[1:]} is not modeled; the page offers NT1 and NT2 for M2 only (p.1760)")
    return Plunger(name, "JJPPN", "jjppn", size, row)


def parse(code: str, **opts) -> Plunger:
    if opts:
        raise ValueError("MISUMI spring plungers have no order options")
    name = code.strip().upper()
    m = CODE.match(name)
    if not m:
        raise ValueError(f"{name}: not a code of MISUMI p.1760-1761; expected e.g. PJLTP12-20, PJHR10-10 or JJPPN4-3.5")
    if m[1]:
        return pin_code(name, m[2], m[3], m[4])
    kind, size, stroke = m[5], m[6], m[7]
    family = TYPES[kind]["family"]
    table = TABLES[family]
    sizes = sorted({int(k.split("-")[0]) for k in table})
    if int(size) not in sizes or size.startswith("0"):
        raise ValueError(f"{name}: M{size} is not offered for {kind} (2019 US catalog p.{PAGE}); offered: {listed(sizes)}")
    strokes = sorted(int(k.split("-")[1]) for k in table if k.split("-")[0] == size)
    if int(stroke) not in strokes or stroke.startswith("0"):
        near = nearest(int(stroke), strokes)
        raise ValueError(f"{name}: stroke {stroke} is not offered for {kind}{size} (2019 US catalog p.{PAGE}); offered: {listed(strokes)}; did you mean {kind}{size}-{near}?")
    return Plunger(name, kind, family, f"{size}-{stroke}", table[f"{size}-{stroke}"])
