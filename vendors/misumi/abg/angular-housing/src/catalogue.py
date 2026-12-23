"""MISUMI angular contact bearings with housings (ABGCB, ABGC): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1014 and p.1015 "Angular Contact
Bearings with Housings, Back-to-Back Combination + Deep Groove Ball Bearing".
Code: <type><bearing No.>-<cover>-<L>, as the page's example ABGC 7005 - R - 100. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ABGCB and ABGC angular contact bearings with housings"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {str(k): v for k, v in _load("sizes.csv").items()}
COVERS = {str(k): v for k, v in _load("covers.csv").items()}
INNER = {str(k): v for k, v in _load("inner.csv").items()}
SCALED = {str(k): v for k, v in _load("scaled.csv").items()}
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
SELECTIONS = {"N": "standard cover", "S": "oil seal cover", "R": "O-ring cover"}

TYPE = re.compile(r"^(ABGCB|ABGC)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{4})-([A-Z]{1,4})-([1-9][0-9]{0,3})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Housing:
    code: str
    part_type: str
    number: str
    cover: str
    length: int
    tap_depth: float       # scaled from the drawing, not printed
    size: dict
    covers: dict
    inner: dict
    scaled: dict
    material: str
    surface: str
    screws: str
    page: str = "1014"
    source: str = "S1"


def clash(number):
    """The R cover's bore and the collar that passes through it, when the two printed tables cannot both hold."""
    rb, od = COVERS[number]["Rb"], INNER[number]["collar_od"]
    return (rb, od) if rb < od else None


def problem(typ, number, cover, length):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"{typ}{number}-{cover}-{length}"
    page = "(2019 US catalog p.1014)"
    if number not in SIZES:
        return f"{name}: bearing No. {number} is not listed {page}; listed: {', '.join(SIZES)}"
    if cover not in SELECTIONS:
        return f"{name}: cover selection {cover} is not printed {page}; printed: N, S, R"
    short, long = SIZES[number]["L_short"], SIZES[number]["L_long"]
    near = short if 2 * length <= short + long else long
    if cover == "R" and (pair := clash(number)):
        return (f"{name}: not made, two sizes on p.1015 cannot both hold: the R cover bore Rb {pair[0]} mm is smaller than the "
                f"collar outer diameter {pair[1]} mm that passes through it (2019 US catalog p.1015); "
                f"covers N and S are offered, such as {typ}{number}-N-{near}")
    if length not in (short, long):
        return (f"{name}: L {length} mm is not offered for No. {number} {page}; offered: {short} or {long}; "
                f"did you mean {typ}{number}-{cover}-{near}?")
    return ""


def parse(code: str, **opts) -> Housing:
    if opts:
        raise ValueError("MISUMI angular contact bearings with housings have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()

    def read_code(whole):
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        number, cover, length = parts.groups()
        return _housing(typ, number, cover, int(length))

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _housing(typ, number, cover, length):
    if message := problem(typ, number, cover, length):
        raise ValueError(message)
    kind, size, scaled = TYPES[typ], SIZES[number], SCALED[number]
    depth = scaled["tap_short" if length == size["L_short"] else "tap_long"]
    return Housing(code=f"{typ}{number}-{cover}-{length}", part_type=typ, number=number, cover=cover, length=length, tap_depth=depth,
                   size=size, covers=COVERS[number], inner=INNER[number], scaled=scaled, material=kind["material"],
                   surface=kind["surface"], screws=kind["screws"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["ABGC7005-R-100"]:
        print(parse(c))
