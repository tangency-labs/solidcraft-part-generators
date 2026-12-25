"""MISUMI hex nuts (LBNR, SLBNR, KNTR, SKNTR), flat washers (PWF, SPWF) and shim rings (CIMRS, CIMRB, CIMR): ordering-code parser and
catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml):
  - S1: MISUMI FA catalog 2019 US, p.2429, "Nuts" (the PDF 2019_US_2428_001.pdf holds pp.2428 and 2429)
  - S2: MISUMI FA catalog 2019 US, p.2434, "Flat Washers"
  - S3: MISUMI FA catalog 2019 US, p.2346, "Shim Rings - Standard (Sold Individually)"
Printed here: for nuts the thread size M, the width across flats B and the height (T for JIS class 1, T1 for JIS class 3); for
flat washers d, D and t; for shim rings d, the list of D per d and the list of T. Not printed, so appearance only
(data/appearance.csv, never checked): the thread, chamfers and edge rounds. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
NUTS = _load("nuts.csv")
WASHERS = _load("washers.csv")
SHIMS = _load("shims.csv")
HEX_SIZES = {r["size"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "hex_sizes.csv")}

NUT_CODE = re.compile(r"^(SKNTR|SLBNR|LBNR|KNTR)(\d{1,2}(?:\.\d)?)$", re.I)
WASHER_CODE = re.compile(r"^(SPWF|PWF)(\d{1,2}(?:\.\d)?)$", re.I)
SHIM_CODE = re.compile(r"^(CIMRS|CIMRB|CIMR)(\d{1,2})-(\d{1,2})-(\d(?:\.\d{1,2})?)$", re.I)
EXPECTED = "expected e.g. SLBNR3, KNTR5, PWF3, SPWF5 or CIMRS3-6-0.5"


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Part:
    code: str
    design: str
    part_type: str
    key: str
    size: str
    af: float
    e: float
    pitch: float
    height: float
    height_column: str
    inner_d: float
    outer_d: float
    thickness: float
    page: str
    source: str
    material: str
    surface: str
    grade: str


def _base(typ):
    kind = TYPES[typ]
    return dict(part_type=typ, design=kind["design"], page=str(kind["page"]), source=kind["source"],
                material=kind["material"], surface=kind["surface"], grade=str(kind["grade"]))


def _blank(**kw):
    values = dict(af=0.0, e=0.0, pitch=0.0, height=0.0, height_column="", inner_d=0.0, outer_d=0.0, thickness=0.0)
    values.update(kw)
    return values


def _not_offered(typ, size):
    kind = TYPES[typ]
    return ValueError(f"{typ}{size}: not offered here; this generator models {typ} in {kind['sizes_text']} "
                      f"(2019 US catalog p.{kind['page']})")


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI nuts, washers and shim rings have no order options")
    return hyphen.parse(code, read_code, NotPrinted)


def read_code(code: str) -> Part:
    text = code.strip()
    if m := NUT_CODE.match(text):
        typ, size = m[1].upper(), m[2]
        row = NUTS.get(typ + size)
        if row is None:
            raise _not_offered(typ, size)
        return Part(code=typ + size, key=row["key"], size=size,
                    **_base(typ), **_blank(af=row["B"], e=row["e"], pitch=row["pitch"], height=row["height"],
                                           height_column=row["height_column"], inner_d=float(size)))
    if m := WASHER_CODE.match(text):
        typ, size = m[1].upper(), m[2]
        row = WASHERS.get(typ + size)
        if row is None:
            raise _not_offered(typ, size)
        return Part(code=typ + size, key=row["key"], size=size,
                    **_base(typ), **_blank(inner_d=row["d"], outer_d=row["D"], thickness=row["t"]))
    if m := SHIM_CODE.match(text):
        typ, d, outer, thick = m[1].upper(), m[2], m[3], m[4]
        row = SHIMS.get(typ + d)
        kind = TYPES[typ]
        if row is None:
            raise _not_offered(typ, d)
        listed_d = str(row["D_list"]).split("|")
        if outer not in listed_d:
            raise ValueError(f"{typ}{d}-{outer}: D {outer} mm is not listed for d {d} mm (2019 US catalog p.{kind['page']}); "
                             f"listed: {', '.join(listed_d)}")
        listed_t = str(row["T_list"]).split("|")
        if thick not in listed_t:
            raise ValueError(f"{typ}{d}-{outer}-{thick}: thickness {thick} mm is not listed (2019 US catalog p.{kind['page']}); "
                             f"listed: {', '.join(listed_t)}")
        return Part(code=f"{typ}{d}-{outer}-{thick}", key=row["key"], size=d,
                    **_base(typ), **_blank(inner_d=float(d), outer_d=float(outer), thickness=float(thick)))
    raise NotPrinted(f"MISUMI nut, washer or shim ring: invalid code {code!r}; {EXPECTED}")


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SLBNR3", "KNTR5", "PWF3", "CIMRS3-6-0.5"]:
        print(parse(c))
