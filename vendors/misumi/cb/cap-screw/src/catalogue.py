"""MISUMI CB, BCB, FB, SFB and PACK-SFB socket cap screws: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml):
  - S1: MISUMI FA catalog 2019 US, p.2378, "Hexagon Socket Head Cap Screws" (CB)
  - S2: MISUMI FA catalog 2019 US, p.2388 "Hexagon Socket Cap Screws, Button Head" (BCB) and p.2389 "Flat Head" (FB)
  - S3: MISUMI FA catalog 2019 US, p.2390, "Hexagon Socket Cap Screws, Flat Head Stainless Steel" (SFB, PACK-SFB)
Printed here: A (head diameter), E (head height), B (hex socket across flats), C (minimum socket depth, BCB only), the thread size and
the list of lengths L. Appearance only (data/appearance.csv, never checked): the socket depth of the other types, the dome of the
button head and the rim of the flat head. The thread is a plain cylinder at the major diameter. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
SCREWS = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "screws.csv")}
TYPES = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "types.csv")}
CODE = re.compile(r"^(PACK-SFB|SFB|BCB|CB|FB)(\d+)-([1-9]\d*)$", re.I)


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class CapScrew:
    code: str
    part_type: str
    size: int
    length: int
    key: str
    A_min: float
    A_max: float
    E: float
    E_kind: str
    B: float
    C_min: float | None
    page: str
    source: str
    material: str
    surface: str
    strength_class: str
    package_qty: int
    cone_half_deg: float | None = None      # flat heads: printed angle of the countersink face to the axis


def key_of(part_type: str, size: str) -> str:
    return part_type.replace("-", "") + size


def parse(code: str, **opts) -> CapScrew:
    if opts:
        raise ValueError("MISUMI cap screws have no order options")
    return hyphen.parse(code, read_code, NotPrinted)


def read_code(code: str) -> CapScrew:
    m = CODE.match(code.strip())
    if not m:
        raise NotPrinted(f"MISUMI cap screw: invalid code {code!r}; expected e.g. CB3-12, BCB4-8, FB4-10, SFB3-6 or PACK-SFB2-6")
    typ, size, length = m[1].upper(), m[2], int(m[3])
    kind = TYPES[typ]
    row = SCREWS.get(key_of(typ, size))
    if row is None:
        raise ValueError(f"{typ}{size}: not offered here; this generator models {typ} in {kind['sizes_text']} "
                         f"(2019 US catalog p.{kind['page']})")
    listed = str(row["lengths"]).split("|")
    if str(length) not in listed:
        raise ValueError(f"{typ}{size}-{length}: {length} mm is not a listed length (2019 US catalog p.{kind['page']}); "
                         f"listed: {', '.join(listed)}")
    return CapScrew(code=f"{typ}{int(size)}-{length}", part_type=typ, size=int(size), length=length, key=row["key"],
                    A_min=row["A_min"], A_max=row["A_max"], E=row["E"], E_kind=row["E_kind"], B=row["B"], C_min=row["C_min"] or None,
                    page=str(kind["page"]), source=kind["source"], material=kind["material"], surface=kind["surface"],
                    strength_class=str(kind["strength_class"]), package_qty=kind["package_qty"],
                    cone_half_deg=kind["cone_half_deg"] or None)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["CB3-12", "BCB4-8", "SFB3-6", "PACK-SFB2-6"]:
        print(parse(c))
