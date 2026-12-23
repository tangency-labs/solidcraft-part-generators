"""MISUMI timing belt fittings TBCS and TBCR: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1450 "Metal Fittings for Timing
Belts, Nut Fitting Type" (TBCS) and p.1451 "Bottom Metal Short Type" (TBCR).
Code: <type>-<belt type><belt nominal width>, for example TBCS-XL025. Public catalog pages only; no MISUMI CAD.
The words of every refusal are the ones parametric/*/generator.rhai gives.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
TEXT = ("key", "part_type", "belt", "width_code", "screw")
SIZES = {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / "sizes.csv")}
TYPES = {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / "types.csv")}
TYPE = re.compile(r"^(TBCS|TBCR)(.+)$", re.I)


@dataclass
class Fitting:
    code: str
    part_type: str
    key: str
    belt: str
    width_code: str
    W: float                   # belt width
    A: float                   # length along the belt
    B: float                   # width across the belt
    T: float                   # toothed plate, back face to tooth tips (T1 of TBCS, T of TBCR)
    T2: float | None           # TBCS support plate
    h: float                   # tooth depth, not drawn
    L: float                   # first to last hole column
    P: float                   # hole rows across the belt
    d: float                   # through hole
    holes: int                 # per plate
    screw: str                 # included screw, TBCS
    material: str
    surface: str
    page: str
    source: str


def belts(part_type=None):
    return list(dict.fromkeys(r["belt"] for r in SIZES.values() if part_type in (None, r["part_type"])))


def widths(part_type, belt):
    return [r["width_code"] for r in SIZES.values() if r["part_type"] == part_type and r["belt"] == belt]


def parse(code: str, **opts) -> Fitting:
    if opts:
        raise ValueError("MISUMI timing belt fittings have no order options")
    text = code.strip().upper()
    wrong = f"`{text}` is not a MISUMI timing belt fitting ordering code"
    m = TYPE.match(text)
    if not m:
        raise ValueError(wrong)
    typ, rest = m[1], m[2]
    if not rest.startswith("-"):
        if typ + rest in SIZES:
            raise ValueError(f"{typ}{rest}: did you mean {typ}-{rest}?")
        raise ValueError(f"`{typ}{rest}` is not a MISUMI timing belt fitting ordering code")
    rest = rest[1:]
    row = SIZES.get(typ + rest)
    if row is None:
        _refuse(typ, rest)
    kind = TYPES[typ]
    return Fitting(code=f"{typ}-{rest}", part_type=typ, key=row["key"], belt=row["belt"], width_code=row["width_code"], W=row["W"],
                   A=row["A"], B=row["B"], T=row["T"], T2=row["T2"], h=row["h"], L=row["L"], P=row["P"], d=row["d"], holes=row["holes"],
                   screw=row["screw"], material=kind["material"], surface=kind["surface"], page=str(row["page"]), source=row["source"])


def _refuse(typ, rest):
    name, page = f"{typ}-{rest}", f" (2019 US catalog p.{TYPES[typ]['page']})"
    for gt, like in (("2GT", "S2M"), ("3GT", "S3M")):
        if rest.startswith(gt):
            raise ValueError(f"{name}: no {gt} fitting is listed{page}; {like} has the same pitch, another tooth form, "
                             "and is not interchangeable")
    for p in ("P2M", "P3M", "P5M", "P8M"):
        other = "S" + rest[1:]
        if rest.startswith(p) and typ + other in SIZES:
            raise ValueError(f"{name}: the page lists no P_M fitting; an S_M fitting can be used with a P_M belt{page}; "
                             f"did you mean {typ}-{other}?")
    belt = max((b for b in belts() if rest.startswith(b)), key=len, default="")
    if not belt:
        raise ValueError(f"`{name}` is not a MISUMI timing belt fitting ordering code")
    if not widths(typ, belt):
        raise ValueError(f"{name}: {belt} is not offered as {typ}{page}; {typ} belt types: {', '.join(belts(typ))}")
    raise ValueError(f"{name}: not a listed width{page}; {typ}-{belt} widths: {', '.join(widths(typ, belt))}")


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["TBCS-XL025", "TBCR-S8M300"]:
        print(parse(c))
