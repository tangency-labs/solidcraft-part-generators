"""MISUMI shaft collars for bearing fixing, set screw type (SCSBR, SCSBS and their variants): ordering-code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.344. Code: <type><D>-<Ds>[-YC].
The types ending in BR and SCSRAW have the short shoulder (width B), those ending in BS and SCSSAW the long one (B1). Public catalog
pages only; no MISUMI CAD.

Frame: the collar axis is Z. The flat face is at z = 0, the D1 body runs to z = b and the shoulder Ds from there to z = B (or B1). The two
set screws are radial at z = b/2, one along +X and one along +Y.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI bearing fixing collar"
PAGE = "(2019 US catalog p.344)"
LOCK = "YC"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
DRILLS = {k: float(r["drill"]) for k, r in _load("tap.csv").items()}
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
BORES = list(dict.fromkeys(r["D"] for r in SIZES.values()))

TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(rf"^([0-9]{{1,2}})-([0-9]{{1,2}})(?:-({LOCK}))?$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Collar:
    code: str
    part_type: str
    shoulder: str              # short or long
    d: int                     # D as printed
    ds: float                  # shoulder diameter
    bore: float                # the middle of the printed limits D +0.01 to +0.05
    d1: float
    body: float                # b
    width: float               # B (short) or B1 (long)
    m: str                     # set screw thread
    screw_length: float
    chamfer: float
    material: str
    surface: str
    thread_lock: bool
    page: str = "344"
    source: str = "S1"


def chamfer_of(d):
    return DRAWING["chamfer_large"] if d >= DRAWING["chamfer_large_from"] else DRAWING["chamfer"]


def ds_of(d):
    return [r["Ds"] for r in SIZES.values() if r["D"] == d]


def offered(d, ds):
    return [f"{t}{d}-{ds}" for t in TYPES if SIZES[f"{d}-{ds}"][t] == "yes"]


def problem(typ, d, ds, lock):
    """Why the catalog does not offer the code, or "" when it does. The design's generator.rhai gives the same words."""
    name = f"{typ}{d}-{ds}" + (f"-{lock}" if lock else "")
    if d not in BORES:
        return f"{name}: D {d} mm is not listed {PAGE}; listed: {', '.join(BORES)}"
    if ds not in ds_of(d):
        return f"{name}: Ds {ds} mm is not listed for D {d} {PAGE}; listed: {', '.join(ds_of(d))}"
    row, kind = SIZES[f"{d}-{ds}"], TYPES[typ]
    if row[typ] != "yes":
        if kind["shoulder"] == "short" and not row["B"]:
            why = f"D {d} is printed in ( ), not available for the short shoulder types"
        elif kind["material"].startswith("2000") and row["star"] == "yes":
            why = f"Ds {ds} is marked *, not available for SCSRAW or SCSSAW"
        else:
            why = f"{typ} is not offered for D {d} Ds {ds}, the table prints a dash"
        return f"{name}: {why} {PAGE}; offered for this size: {', '.join(offered(d, ds))}"
    if lock and kind["thread_lock"] != "yes":
        return f"{name}: the thread lock alteration {LOCK} is not offered for SCSRAW or SCSSAW {PAGE}; order {typ}{d}-{ds}"
    return ""


def parse(code: str, **opts) -> Collar:
    if opts:
        raise ValueError("MISUMI bearing fixing collars have no order options")
    if not (m := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    if rest in BORES:
        names = [f"{typ}{rest}-{ds}" for ds in ds_of(rest) if not problem(typ, rest, ds, "")]
        if names:
            raise ValueError(f"{typ}{rest}: Ds is missing; offered: {', '.join(names)}")

    def read_code(whole):
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _collar(typ, *parts.groups())

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _collar(typ, d, ds, lock):
    if message := problem(typ, d, ds, lock):
        raise ValueError(message)
    kind, row = TYPES[typ], SIZES[f"{d}-{ds}"]
    return Collar(code=f"{typ}{d}-{ds}" + (f"-{lock}" if lock else ""), part_type=typ, shoulder=kind["shoulder"], d=int(d), ds=float(ds),
                  bore=int(d) + (DRAWING["bore_lower"] + DRAWING["bore_upper"]) / 2, d1=float(row["D1"]), body=float(row["b"]),
                  width=float(row["B" if kind["shoulder"] == "short" else "B1"]), m=row["M"], screw_length=float(row["L"]),
                  chamfer=chamfer_of(int(d)), material=kind["material"], surface=kind["surface"], thread_lock=bool(lock),
                  page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SCSBS12-18", "SCSBR30-38-YC"]:
        print(parse(c))
