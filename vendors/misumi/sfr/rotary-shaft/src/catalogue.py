"""MISUMI D5 straight rotary shafts: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml):
  - S1: MISUMI FA catalog 2019 US, p.854 "Rotary Shafts - Straight" (D, tolerance, L range, material, surface, chamfer) and
    p.855 (availability, and the Set Screw Flat alteration FC with its depth H and the limit of G)
  - S2: p.894 "Rotary Shafts - D-Cut", read only to confirm that the catalog's D-cut shaft starts at D6
Code: <type>5-<L> for a plain shaft, <type>5-<L>-FC<f>-G<g> with a set screw flat. Printed here: D, the L range, the 0.5 mm
chamfer, the flat depth H and the limit of G. The tolerance band is printed and not modeled. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
SHAFTS = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "shafts.csv")}
TYPES = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "types.csv")}
CODE = re.compile(r"^(" + "|".join(sorted(TYPES, key=len, reverse=True)) + r")(\d+)-([1-9]\d*)(?:-FC(0|[1-9]\d*)-G(0|[1-9]\d*))?$", re.I)
# SolidCraft's template refuses a leading zero, so this reader does too. L in 0.1 mm steps is printed (p.854) but not modeled.
TENTHS = re.compile(r"^(?:" + "|".join(sorted(TYPES, key=len, reverse=True)) + r")5-[1-9]\d*\.\d(?:-FC(?:0|[1-9]\d*)-G(?:0|[1-9]\d*))?$", re.I)
PAGE = 854


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Shaft:
    code: str
    part_type: str
    size: int
    length: int
    fc: Optional[int]
    g: Optional[int]
    key: str
    chamfer: float
    flat_h: float
    g_max: int
    l_min: int
    l_max: int
    tolerance_class: str
    d_upper: float
    d_lower: float
    material: str
    surface: str
    page: str
    flat_page: str
    source: str


def parse(code: str, **opts) -> Shaft:
    if opts:
        raise ValueError("MISUMI rotary shafts have no order options")
    return hyphen.parse(code, read_code, NotPrinted)


def read_code(code: str) -> Shaft:
    m = CODE.match(code.strip())
    if not m and TENTHS.match(code.strip()):
        raise ValueError(f"{code.strip().upper()}: lengths in 0.1 mm steps are not modeled, only whole millimeters (2019 US catalog p.{PAGE})")
    if not m:
        raise NotPrinted(f"MISUMI rotary shaft: invalid code {code!r}; expected e.g. SFR5-60 or SFR5-60-FC1-G20")
    typ, size, length = m[1].upper(), m[2], int(m[3])
    fc = int(m[4]) if m[4] is not None else None
    g = int(m[5]) if m[5] is not None else None
    row = SHAFTS.get("D" + size)
    if row is None:
        raise ValueError(f"{typ}{size}: not offered here; this generator models D5 only (2019 US catalog p.{PAGE})")
    if not row["l_min"] <= length <= row["l_max"]:
        raise ValueError(f"{typ}{size}-{length}: {length} mm is outside the printed range {row['l_min']} to {row['l_max']} mm "
                         f"(2019 US catalog p.{PAGE})")
    if fc is not None:
        text = f"{typ}{size}-{length}-FC{fc}-G{g}"
        if fc < 1:
            raise ValueError(f"{text}: FC must be 1 mm or more (this generator's own limit, to stay clear of the end chamfer; the catalog prints none)")
        if not 1 <= g <= row["g_max"]:
            raise ValueError(f"{text}: G {g} mm is outside 1 to {row['g_max']} mm (2019 US catalog p.{row['flat_page']})")
        if fc + g > length:
            raise ValueError(f"{text}: FC plus G ({fc + g} mm) is longer than the shaft ({length} mm)")
    kind = TYPES[typ]
    code_out = f"{typ}{int(size)}-{length}" + ("" if fc is None else f"-FC{fc}-G{g}")
    return Shaft(code=code_out, part_type=typ, size=int(size), length=length, fc=fc, g=g, key=row["key"],
                 chamfer=row["chamfer"], flat_h=row["flat_h"], g_max=row["g_max"], l_min=row["l_min"], l_max=row["l_max"],
                 tolerance_class=kind["tolerance_class"], d_upper=kind["d_upper"], d_lower=kind["d_lower"],
                 material=kind["material"], surface=kind["surface"], page=str(row["page"]), flat_page=str(row["flat_page"]),
                 source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SFR5-60", "SFR5-60-FC1-G20"]:
        print(parse(c))
