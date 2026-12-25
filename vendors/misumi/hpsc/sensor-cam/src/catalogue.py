"""MISUMI HPSC photo sensor cams: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US p.2168.
Code: <type><D>-<P>, with -<Z> for HPSCZ and HPSCWZ, for example HPSC40-6.35 or HPSCZ50-9.5-180. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI HPSC photo sensor cam"
TEXT = ("key", "page")                              # columns that stay text


def _load(name):
    return {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
BORES = _load("bores.csv")
THREADS = _load("threads.csv")
LIMITS = {k: r["value"] for k, r in _load("limits.csv").items()}
MATERIAL = "6063 aluminum alloy"
PAGE = "(2019 US catalog p.2168)"

# SolidCraft takes one separator after the type, tries the longest type first and ignores case
CODE = re.compile(r"(HPSCWN|HPSCWZ|HPSCN|HPSCW|HPSCZ|HPSC)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{0,39})", re.I | re.A)
REST = re.compile(r"[0-9]+-[0-9]+(\.[0-9]+)?(-[0-9]+(\.[0-9]+)?)?")


@dataclass(frozen=True)
class Cam:
    code: str
    part_type: str
    rest: str
    form: str              # solid, slit or sector
    d: float               # D, outside of the disc
    p: float               # P, nominal shaft bore
    bore: tuple            # its printed limits; the middle is drawn
    t: float
    a: float
    b: float
    c: float               # C and S of the slit, 0 without one
    s: float
    z: int                 # Z of the open sector, 0 without one
    thread: str
    pilot: float           # approximate, not printed
    material: str
    finish: str
    page: str
    source: str


def bores(d):
    """The printed P of one D, as written on the page."""
    return [key.partition("-")[2] for key in BORES if key.partition("-")[0] == d]


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words in the same order."""
    name, (d, *others) = typ + rest, rest.split("-")
    if re.fullmatch("[0-9]+", d) and any(part.startswith(("SC", "PC", "NC")) for part in others):
        return f"{name}: the alterations SC (slit width), PC (shaft bore) and NC (number of slits) are not made {PAGE}"
    if not REST.fullmatch(rest):
        return f"`{name}` is not a {NAME} ordering code"
    if d not in SIZES:
        return f"{name}: D {d} is not printed; the page has 28, 32, 40, 45, 50 and 60 {PAGE}"
    if others[0] not in bores(d):
        return f"{name}: P {others[0]} is not printed for D {d}; the page has {', '.join(bores(d))} {PAGE}"
    kind = TYPES[typ]
    if len(others) == 1:
        return f"{name}: the open sector needs its angle Z, for example {name}-180 {PAGE}" if kind["form"] == "sector" else ""
    if kind["form"] != "sector":
        return f"{name}: the angle Z belongs to {kind['with_angle']}, not to {typ} {PAGE}"
    if not re.fullmatch("[1-9][0-9]{1,2}", others[1]) or not LIMITS["angle_min"] <= int(others[1]) <= LIMITS["angle_max"]:
        return f"{name}: Z {others[1]} is not offered; whole degrees from 10 to 350 are {PAGE}"
    return ""


def parse(code: str, **opts) -> Cam:
    if opts:
        raise ValueError("MISUMI photo sensor cams have no order options here")
    text = code.strip()
    found = CODE.fullmatch(text)
    if not found:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = found[1].upper(), found[2].upper()
    if message := problem(typ, rest):
        raise ValueError(message)
    d, p, *angle = rest.split("-")
    kind, size, pair = TYPES[typ], SIZES[d], BORES[f"{d}-{p}"]
    slit = kind["form"] == "slit"
    return Cam(code=typ + rest, part_type=typ, rest=rest, form=kind["form"], d=float(d), p=float(p),
               bore=(float(p) + LIMITS["bore_low"], float(p) + LIMITS["bore_high"]), t=size["t"], a=size["A"], b=size["B"],
               c=size["C"] if slit else 0, s=size["S"] if slit else 0, z=int(angle[0]) if angle else 0, thread=pair["M"],
               pilot=THREADS[pair["M"]]["pilot"], material=MATERIAL, finish=kind["finish"], page=pair["page"], source=pair["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HPSC40-6.35", "HPSCZ50-9.5-180"]:
        print(parse(c))
