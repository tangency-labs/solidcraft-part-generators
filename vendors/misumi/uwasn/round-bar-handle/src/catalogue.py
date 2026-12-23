"""MISUMI round bar handles (UGFN, UWASN, UWASNB, UWANSS, UWANG, UWANSG, USAST, USASTS): code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.3240 and 3241 "Handles".
Code: <type><L>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI round bar handle"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {family: _load(family + ".csv") for family in ("ugfn", "uwasn", "uwang", "usast")}
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
SCALED = {k: r["value"] for k, r in _load("scaled.csv").items()}
# Spellings the page does not print, each with the printed type it stands next to.
NEAR = {("UWASN", "SS"): "UWANSS", ("UWANG", "S"): "UWANSG", ("UWANG", "SS"): "UWANSG",
        ("USAST", "SS"): "USASTS", ("USASTS", "S"): "USASTS"}
# SolidCraft takes one separator between an offered type and what follows it.
TYPE = re.compile(r"^(%s)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$" % "|".join(sorted(TYPES, key=len, reverse=True)), re.I)
DIGITS = re.compile(r"^[0-9]{1,3}$")


@dataclass
class Handle:
    code: str
    part_type: str
    family: str             # ugfn (tapped), uwasn (tabs), uwang (pedestals) or usast (oval grip, tabs)
    key: str
    length: float           # L
    overall: float          # L1
    span: float             # L2, tab and oval handles
    pitch: float            # P, pedestal handles only
    bend: float             # centerline radius: scaled, or R11 less half the section (USAST)
    material: str
    surface: str
    accessory: str
    page: str
    source: str


def problem(typ, length):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    family = TYPES[typ]["family"]
    if length in SIZES[family]:
        return ""
    page = TYPES[typ]["page"]
    return f"{typ}{length}: L {length} mm is not listed for {typ} (2019 US catalog p.{page:g}); listed: {', '.join(SIZES[family])}"


def parse(code: str, **opts) -> Handle:
    if opts:
        raise ValueError("MISUMI round bar handles have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    for (base, extra), near in NEAR.items():
        length = rest[len(extra):]
        if typ == base and rest.startswith(extra) and DIGITS.match(length) and not problem(near, length):
            raise ValueError(f"{typ}{rest}: the page prints this handle as {near}; did you mean {near}{length}?")
    if not DIGITS.match(rest):
        raise ValueError(f"`{typ}{rest}` is not a {NAME} ordering code")
    if message := problem(typ, rest):
        raise ValueError(message)
    kind = TYPES[typ]
    family = kind["family"]
    row = SIZES[family][rest]
    return Handle(code=typ + rest, part_type=typ, family=family, key=rest, length=row["L"], overall=row["L1"], span=row.get("L2", 0),
                  pitch=row.get("P", 0), bend=DRAWING["usast_outer_r"] - DRAWING["usast_t"] / 2 if family == "usast" else SCALED[family + "_bend"], material=kind["material"], surface=kind["surface"],
                  accessory=kind["accessory"], page=f"{row['page']:g}", source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["UWASN110", "UGFN70"]:
        print(parse(c))
