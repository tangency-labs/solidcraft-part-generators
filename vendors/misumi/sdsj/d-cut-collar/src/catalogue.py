"""MISUMI D cut compact shaft collars (SDSJ, PSDSJ, SSCDSJ slit; SDNJ, PSDNJ, SSCDNJ split): ordering-code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.360. Code: <type><D>-<B>.
"D cut" is the flat on the outside of the collar; the bore is round. Public catalog pages only; no MISUMI CAD.

Frame, as the front view is printed: the collar axis is Z, the faces at z = 0 and z = B; +X is right and +Y is up. The flat is at
y = H, the slit lies in y = 0, the clamp screw axis is parallel to Y at x = -X (and at x = +X on split collars).
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI D cut compact shaft collars"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
DRILLS = {k: float(r["drill"]) for k, r in _load("tap.csv").items()}
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{1,3})-([0-9]{1,3})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Collar:
    code: str
    part_type: str
    design: str
    d: int                     # D as printed
    bore: float                # the middle of the printed limits D +0.01 to +0.05
    b: float
    d1: float
    m: str                     # clamp screw thread
    clearance: float           # d
    r: float                   # radius of the screw head seat
    h_flat: float              # H
    m1: str
    p: float
    h: float
    w: float
    x: float
    y: float
    z: float                   # slit relief, the lower printed bound; 0 on split collars
    z_high: float
    chamfer: float
    material: str
    surface: str
    page: str = "360"
    source: str = "S1"


def chamfer_of(d):
    return DRAWING["chamfer_large"] if d >= DRAWING["chamfer_large_from"] else DRAWING["chamfer"]


def problem(typ, size, width):
    """Why the catalog does not offer the code, or "" when it does. The designs' generator.rhai gives the same words."""
    page = "(2019 US catalog p.360)"
    name = f"{typ}{size}-{width}"
    if size not in SIZES:
        return f"{name}: D {size} mm is not listed {page}; listed: {', '.join(SIZES)}"
    if width != SIZES[size]["B"]:
        return f"{name}: B {width} mm is not listed for D {size} {page}; listed: {SIZES[size]['B']}"
    return ""


def parse(code: str, **opts) -> Collar:
    if opts:
        raise ValueError("MISUMI D cut compact collars have no order options")
    if not (m := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    if rest in SIZES:
        raise ValueError(f"{typ}{rest}: did you mean {typ}{rest}-{SIZES[rest]['B']}?")

    def read_code(whole):
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _collar(typ, *parts.groups())

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _collar(typ, size, width):
    if message := problem(typ, size, width):
        raise ValueError(message)
    kind, row = TYPES[typ], SIZES[size]
    slit = kind["design"] == "slit-collar"
    low, _, high = row["Z"].partition("-")
    return Collar(code=f"{typ}{size}-{width}", part_type=typ, design=kind["design"], d=int(size),
                  bore=int(size) + (DRAWING["bore_lower"] + DRAWING["bore_upper"]) / 2, b=float(row["B"]), d1=float(row["D1"]),
                  m=row["M"], clearance=float(row["d"]), r=float(row["R"]), h_flat=float(row["H"]), m1=row["M1"], p=float(row["P"]),
                  h=float(row["h"]), w=float(row["W"]), x=float(row["X"]), y=float(row["Y"]), z=float(low) if slit else 0.0,
                  z_high=float(high or low) if slit else 0.0, chamfer=chamfer_of(int(size)), material=kind["material"],
                  surface=kind["surface"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SDSJ10-8", "SSCDNJ30-12"]:
        print(parse(c))
