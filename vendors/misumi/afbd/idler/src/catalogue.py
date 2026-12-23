"""MISUMI smooth idlers with bearings (AFBD, AFDF and their B, M and S types): ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1428 "Idlers, Backside Tension Type"
(types, drawings, the Center Bearing and the Both Sides Bearing table); S2, p.1028, and S3, p.1025, the outer diameter of the bearings that
p.1428 names by number.
Code: <type><W>-<D> for a center bearing, <type><W>-<Nominal> for a bearing on both sides. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI AFBD and AFDF smooth idlers with bearings"
AS_TEXT = {"key", "W", "nominal", "belt_inch", "belt_mm", "bearing"}      # written with leading zeros, or compared with the code as typed


def _load(name):
    return {r["key"]: {k: v if k in AS_TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
BEARINGS = _load("bearings.csv")
NOT_MODELED = _load("not_modeled.csv")
APPEARANCE = {k: r["value"] for k, r in _load("appearance.csv").items()}
PLAIN, FLANGED = "AFBD", "AFDF"          # the aluminum types: they are offered in every size

WIDTHS: dict = {}                        # W as printed -> its D and Nominal values, smallest first
for _row in sorted(SIZES.values(), key=lambda r: (float(r["W"]), r["D"], r["nominal"])):
    WIDTHS.setdefault(_row["W"], []).append(_row["nominal"])

# SolidCraft takes one separator between the type and W, and ignores case; the other hyphen is part of the code.
TYPE = re.compile(rf"^({'|'.join(TYPES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
OTHER = re.compile(rf"^({'|'.join(NOT_MODELED)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9][0-9.]{0,4})-([0-9]{1,3}W?)$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Idler:
    code: str
    part_type: str
    key: str
    double: bool               # a bearing on both sides
    flanged: bool
    W: float
    D: float
    F: float
    A: float
    S: float | None            # printed for the center bearing only
    d: float
    B: float
    bearing: str
    bearing_od: float          # from the bearing's own table (S2 or S3)
    ring: str
    material: str
    page: str
    source: str
    bearing_page: str
    bearing_source: str


def offered(typ, key):
    return key in SIZES and (TYPES[typ]["column"] == "aluminum" or SIZES[key]["steel"] == "yes")


def problem(typ, width, nominal):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    page = f"(2019 US catalog p.{TYPES[typ]['page']})"
    name = f"{typ}{width}-{nominal}"
    if width not in WIDTHS:
        return f"{name}: W {width} mm is not listed {page}; listed: {', '.join(WIDTHS)}"
    if nominal not in WIDTHS[width]:
        text = f"{name}: {nominal} is not listed for W {width} mm {page}; listed: {', '.join(WIDTHS[width])}"
        near = nominal.removesuffix("W")
        return text + (f"; did you mean {typ}{width}-{near}?" if near != nominal and offered(typ, f"{width}-{near}") else "")
    if not offered(typ, f"{width}-{nominal}"):
        aluminum = FLANGED if TYPES[typ]["flanged"] == "yes" else PLAIN
        return f"{name}: this size is not offered as {typ}, only as {aluminum} {page}; did you mean {aluminum}{width}-{nominal}?"
    return ""


def parse(code: str, **opts) -> Idler:
    if opts:
        raise ValueError("MISUMI smooth idlers have no order options")
    text = code.strip()
    if m := OTHER.match(text):
        kind = NOT_MODELED[m[1].upper()]
        raise ValueError(f"{m[1].upper()}: resin idlers are not modeled, only the metal types {', '.join(TYPES)} (2019 US catalog p.{kind['page']})")
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()

    def read_code(whole):
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _idler(typ, *parts.groups())

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _idler(typ, width, nominal):
    if message := problem(typ, width, nominal):
        raise ValueError(message)
    kind, row = TYPES[typ], SIZES[f"{width}-{nominal}"]
    bearing = BEARINGS[row["bearing"]]
    return Idler(code=f"{typ}{row['key']}", part_type=typ, key=row["key"], double=row["table"] == "both", flanged=kind["flanged"] == "yes",
                 W=float(row["W"]), D=row["D"], F=row["F"], A=row["A"], S=row["S"], d=row["d"], B=row["B"], bearing=row["bearing"] + "ZZ",
                 bearing_od=bearing["D"], ring=row[kind["ring"]] or "none", material=kind["material"], page=str(row["page"]), source=row["source"],
                 bearing_page=str(bearing["page"]), bearing_source=bearing["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["AFBD9-20", "AFDF11-15"]:
        print(parse(c))
