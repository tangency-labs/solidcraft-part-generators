"""MISUMI cast bearing units (HDH, HDF, HDHCP, HDMC, HDTKP): ordering-code parser and catalog dimensions.

Source (every printed number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1052 "Pillow Blocks,
Cast Housings Flanged" (HDH, HDF, HDHCP) and p.1053 "Cast Housings with Pilot / Cast Housings Take-Up" (HDMC, HDTKP).
Code: <type><D>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI cast bearing unit"
FILES = {"HDH": "hdh-hdf.csv", "HDF": "hdh-hdf.csv", "HDHCP": "hdhcp.csv", "HDMC": "hdmc.csv", "HDTKP": "hdtkp.csv"}
PAGES = {"HDH": "1052", "HDF": "1052", "HDHCP": "1052", "HDMC": "1053", "HDTKP": "1053"}


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


ROWS = {typ: _load(name) for typ, name in FILES.items()}
# SolidCraft takes one separator between the type and D and ignores case.
CODE = re.compile(r"^(HDHCP|HDTKP|HDMC|HDH|HDF)(?:[ \-_/.](?=[A-Z0-9._\-]))?([A-Z0-9._\-]{1,12})$", re.I)


class Unit:
    """One size of one type: every printed cell of its row as an attribute (ring_b is B, center_z is A2, and so on)."""

    def __init__(self, typ, d):
        row = ROWS[typ][d]
        self.__dict__.update(row)
        self.part_type, self.d = typ, int(d)
        self.code = f"{typ}{d}"
        self.page = PAGES[typ]
        self.jis = str(row.get("jis") or row.get(f"jis_{typ.lower()}", ""))          # the page prints no JIS number for HDHCP
        self.m = float(str(row["m1"])[1:].split("x")[0])


def near(typ, value):
    sizes = list(ROWS[typ])
    low = [s for s in sizes if float(s) <= value][-1:]
    high = [s for s in sizes if float(s) >= value][:1]
    return " or ".join(dict.fromkeys(typ + s for s in low + high))


def problem(typ, d):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    sizes = list(ROWS[typ])
    if d in sizes:
        return ""
    page = f"(2019 US catalog p.{PAGES[typ]})"
    name = typ + d
    if re.fullmatch(r"[0-9]+(\.[0-9]+)?", d):
        return f"{name}: D {d} is not a listed size of {typ} {page}; listed: {', '.join(sizes)}; did you mean {near(typ, float(d))}?"
    start = re.match(r"[0-9]*", d)[0]
    if start in sizes:
        return f"{name}: no alteration or suffix is printed for {typ} {page}; did you mean {typ}{start}?"
    return f"`{name}` is not a {NAME} ordering code"


def parse(code: str, **opts) -> Unit:
    if opts:
        raise ValueError("MISUMI cast bearing units have no order options")
    if not (m := CODE.match(code.strip())):
        raise ValueError(f"`{code.strip()}` is not a {NAME} ordering code")
    typ, d = m[1].upper(), m[2].upper()
    if message := problem(typ, d):
        raise ValueError(message)
    return Unit(typ, d)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HDH20", "HDTKP15"]:
        print(vars(parse(c)))
