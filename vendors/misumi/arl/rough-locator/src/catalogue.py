"""MISUMI ARL rough locators: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1 to S4, MISUMI FA catalog 2019 US: p.1932 L-shape inside, p.1935 L-shape
outside, p.1936 I-shape. The locators with a resin guide of pp.1931, 1933 and 1934 are in data/refused.csv.
Code: ARL-<specification>, H at the end for case hardened. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ARL rough locator"
TEXT = ("key", "spec", "page")                      # columns that stay text: 075 is no number


def _load(name):
    return {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


SPECS = _load("specs.csv")
REFUSED = _load("refused.csv")
SIZES = _load("sizes.csv")
FINISHES = _load("finishes.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

CODE = re.compile(r"(ARL)[ \-_/.]?([A-Z0-9]{1,8})", re.I | re.A)       # SolidCraft takes one separator there and ignores case


@dataclass(frozen=True)
class Locator:
    code: str
    part_type: str
    spec: str
    shape: str             # inside: bent toward the foot, outside: away from it, straight: no foot
    a: float
    width: float
    thickness: tuple       # the printed limits; the middle is drawn
    slot: tuple            # the printed limits of the slot width; the middle is drawn
    left_out: tuple        # (what is not drawn, why)
    material: str
    finish: str
    page: str
    source: str


def problem(typ, spec):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    number = f"{typ}-{spec}"
    found = re.fullmatch("([0-9]+)([A-Z]{0,2})", spec)
    if not found:
        return f"`{number}` is not a {NAME} ordering code"
    if number in SPECS:
        return ""
    if number in REFUSED:
        return f"{number}: {REFUSED[number]['reason']} (2019 US catalog p.{REFUSED[number]['page']})"
    near, hint = f"{typ}-{found[1].lstrip('0').rjust(3, '0')}{found[2]}", ""
    if near != number and near in SPECS:
        hint = f"; did you mean {near}?"
    elif not found[2] and near + "R" in SPECS:
        hint = f"; did you mean {near}R or {near}L?"
    return f"{number}: specification {spec} is not printed (2019 US catalog pp.1931-1936){hint}"


def parse(code: str, **opts) -> Locator:
    if opts:
        raise ValueError("MISUMI rough locators have no order options")
    text = code.strip()
    found = CODE.fullmatch(text)
    if not found:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, spec = found[1].upper(), found[2].upper()
    if message := problem(typ, spec):
        raise ValueError(message)
    row = SPECS[f"{typ}-{spec}"]
    size, finish = SIZES[row["size"]], FINISHES[row["hardened"]]
    left_out = [("edge breaks", "not on the page")]
    if row["hardened"] == "yes":
        left_out.append(("hardness and case depth", "printed, not geometry"))
    return Locator(code=row["key"], part_type=typ, spec=spec, shape=row["shape"], a=float(row["A"]), width=size["W"],
                   thickness=(size["T_min"], size["T_max"]), slot=(size["S_min"], size["S_max"]), left_out=tuple(left_out),
                   material=finish["material"], finish=finish["finish"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["ARL-075R", "ARL-321H"]:
        print(parse(c))
