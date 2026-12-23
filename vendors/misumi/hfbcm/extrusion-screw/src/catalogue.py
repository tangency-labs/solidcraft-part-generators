"""MISUMI screws for aluminum extrusions (HFBCM, SHFBS, HFBMB, HBCBM, SBCB, HCBM, SHCBM, HCBMB): ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.2860-2861 "Screws for Aluminum
Extrusions" (flat and button heads on p.2860, truss heads and the 500-piece packs on p.2861).
Code: <type><M>-<L>, and -SET1 for the 500-piece pack. Public catalog pages only; no MISUMI CAD.
The words of every refusal are the ones parametric/*/generator.rhai gives.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
SCREWS = {r["key"]: {k: v if k in ("lengths", "set_lengths", "l16_lengths") else num(v) for k, v in r.items()}
          for r in read_csv(DATA / "screws.csv")}
TYPES = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "types.csv")}
CODE = re.compile(r"^(HFBCM|SHFBS|HFBMB|HBCBM|SBCB|SHCBM|HCBMB|HCBM)(\d{1,2})-([1-9]\d{0,2})(-SET1)?$", re.I)


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Screw:
    code: str
    part_type: str
    head: str                  # flat, button or truss
    size: int                  # thread M
    length: int                # printed L: overall for flat heads, under the head for the others
    pack: int                  # pieces per package
    key: str
    A: float                   # head diameter (printed D for truss heads)
    E: float                   # head height (printed H for truss heads)
    B: float | None            # hex socket across flats
    C_min: float | None        # minimum socket depth, button heads
    page: str
    source: str
    material: str
    surface: str
    hardness: str
    cone_half_deg: float | None = None


def sizes_text(part_type: str) -> str:
    return ", ".join(f"M{r['size']}" for r in SCREWS.values() if r["part_type"] == part_type)


def parse(code: str, **opts) -> Screw:
    if opts:
        raise ValueError("MISUMI extrusion screws have no order options")
    return hyphen.parse(code, read_code, NotPrinted)


def read_code(code: str) -> Screw:
    m = CODE.match(code.strip())
    if not m:
        raise NotPrinted(f"`{code.strip().upper()}` is not a MISUMI extrusion screw ordering code")
    typ, size, length, pack = m[1].upper(), m[2], m[3], bool(m[4])
    kind = TYPES[typ]
    page = kind["page"]
    row = SCREWS.get(typ + size)
    if row is None:
        raise ValueError(f"{typ}{size}: not offered here; the catalog lists {typ} in {sizes_text(typ)} (2019 US catalog p.{page})")
    listed = row["lengths"].split("|")
    if length not in listed:
        raise ValueError(f"{typ}{size}-{length}: {length} mm is not a listed length (2019 US catalog p.{page}); "
                         f"listed: {', '.join(listed)}")
    number = f"{typ}{size}-{length}"
    if pack and length not in row["set_lengths"].split("|"):
        raise ValueError(f"{number}-SET1: no 500-piece pack is printed for this screw (2019 US catalog p.2861); order {number}")
    truss = kind["head"] == "truss"
    return Screw(code=number + ("-SET1" if pack else ""), part_type=typ, head=kind["head"], size=int(size), length=int(length),
                 pack=500 if pack else 1, key=row["key"], A=row["D" if truss else "A"], E=row["H" if truss else "E"], B=row["B"],
                 C_min=row["C_min"], page=str(row["page"]), source=row["source"], material=kind["material"], surface=kind["surface"],
                 hardness=kind["hardness"] or "", cone_half_deg=kind["cone_half_deg"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HFBCM4-6", "HBCBM6-20", "HCBM5-12"]:
        print(parse(c))
