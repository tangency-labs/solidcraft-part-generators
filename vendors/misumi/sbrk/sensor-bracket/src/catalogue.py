"""MISUMI sensor brackets, flag rods and disc flags (SBRK, DSB, DGSF, DGM, DGMS, DSS, DMG, DMGFS, DSG, DMS, DMSL): code parser and dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2166 (brackets and rods) and p.2167
(discs); S2409 and S2431, the coarse pitches behind the tap drills. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI sensor brackets and flags"


def _load(name):
    return {str(r["key"]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
BRACKETS = _load("brackets.csv")
RODS = _load("rods.csv")
DISCS = _load("discs.csv")
SLITS = _load("slits.csv")
SCALED = _load("scaled.csv")
THREADS = _load("threads.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
FINITE = {**BRACKETS, **DISCS, **SLITS}
REASON = ("no diameter is printed for the counterbore and the passage of the clamp screw, and scaled from the drawing the passage of D 30 is "
          "smaller than its M5 screw (2019 US catalog p.2167); the slit discs are made for D 40 and 50")

# SolidCraft takes one separator between the type and the size, and ignores case. A run of separators or one at an end is no code.
CODE = re.compile(r"^(" + "|".join(sorted(TYPES, key=len, reverse=True)) + r")[ \-_/.]?([A-Z0-9.-]{1,40})$", re.I)
BROKEN = re.compile(r"[ \-_/.]{2}|[ \-_/.]$")
COUNT = re.compile(r"^(0|[1-9][0-9]{0,3})$")


@dataclass
class Part:
    code: str
    part_type: str
    base: str              # the type without the K of black oxide
    figure: str            # bracket, flag-bracket, flag-rod, set-disc or slit-disc
    row: str               # configuration row of the design
    size: dict             # the printed row
    material: str
    surface: str
    accessory: str
    page: str
    source: str
    length: int = 0        # L of the rods
    flat_x: int = 0        # start of the wrench flats of the rods, from the end away from the thread; S on DGMS
    scaled: dict = field(default_factory=dict)


def made(row):
    return row.get("made", "yes") == "yes"


def offered(typ):
    return ", ".join(k for k, r in FINITE.items() if r["part_type"] == typ and made(r))


def rod_problem(typ, rest):
    """Why the page does not offer this rod, or "". The code reader of the design gives the same words."""
    kind, code, parts = TYPES[typ], typ + rest, rest.split("-")
    page = f" (2019 US catalog p.{kind['page']})"
    if len(parts) != (3 if kind["base"] == "DGMS" else 2) or not all(COUNT.match(p) for p in parts):
        return f"{code}: write {kind['form']} in whole mm{page}"
    row = RODS.get(kind["base"] + parts[0])
    if row is None:
        return f"{code}: M{parts[0]} is not offered for {typ}; printed: M10, M12, M16{page}"
    length = int(parts[1])
    if not row["L_min"] <= length <= row["L_max"] or length % 5:
        return f"{code}: L {length} is not offered; printed for M{row['M']}: {row['L_min']} to {row['L_max']} mm in 5 mm steps{page}"
    if len(parts) == 3 and int(parts[2]) > length - DRAWING["rod_flat"]:
        return f"{code}: S {parts[2]} is not offered; printed: 0 to L - 10, here {length - DRAWING['rod_flat']} mm{page}"
    return ""


def problem(typ, rest):
    if TYPES[typ]["figure"] == "flag-rod":
        return rod_problem(typ, rest)
    row = FINITE.get(typ + rest)
    if row is None or row["part_type"] != typ:
        return f"{typ}{rest}: not in the table of {typ} (2019 US catalog p.{TYPES[typ]['page']}); offered: {offered(typ)}"
    return "" if made(row) else f"{typ}{rest}: {REASON}"


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI sensor brackets and flags have no order options")
    text = code.strip().upper()
    m = CODE.match(text)
    if not m or BROKEN.search(text):
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m[1], m[2]
    message = problem(typ, rest)
    if message:
        raise ValueError(message)
    kind = TYPES[typ]
    out = Part(code=typ + rest, part_type=typ, base=kind["base"], figure=kind["figure"], row=typ + rest, size={}, material=kind["material"],
               surface=kind["surface"], accessory=kind["accessory"], page=str(kind["page"]), source=kind["source"])
    if out.figure == "flag-rod":
        parts = [int(p) for p in rest.split("-")]
        out.row, out.length = f"{out.base}{parts[0]}", parts[1]
        out.size = RODS[out.row]
        if out.base == "DGSF":
            out.flat_x = out.length - DRAWING["dgsf_flat_gap"] - DRAWING["rod_flat"]
        elif out.base == "DGMS":
            out.flat_x = parts[2]
    else:
        out.size = FINITE[out.row]
        if out.figure == "slit-disc":
            out.scaled = SCALED[out.size["figure"]]
    return out


def extent(part):
    """(X, Y, Z) box size, for the preview camera."""
    if part.figure == "bracket":
        return DRAWING["sbrk_width"], DRAWING["sbrk_depth"], DRAWING["sbrk_height"]
    if part.figure == "flag-bracket":
        return DRAWING["dsb_depth"], DRAWING["dsb_width"], DRAWING["dsb_height"]
    if part.figure == "flag-rod":
        return part.length + part.size["tail"], part.size["M"], part.size["M"]
    return part.size["D"], part.size["D"], DRAWING["disc_width"]


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SBRK4-8", "DSB12", "DGSF10-150", "DGMS16-300-100", "DMG30-10", "DMSL50-12"]:
        print(parse(c))
