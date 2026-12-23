"""MISUMI leveling bolts FJKB, FJKBF, FJKBB, FJKBS (square end), FJKC, FJKCF, FJKCS (hexagon end) and FJKF (flanged tip):
ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.3181 "Leveling Bolts" (the
right page of the file 2019_US_3180.pdf). Codes: <type><M> for the fixed lengths, <type><M>-<L> for the selectable ones.
Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI FJKB, FJKC and FJKF leveling bolts"
PAGE = "(2019 US catalog p.3181)"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {"squared-bolt": _load("squared.csv"), "hex-bolt": _load("hex.csv"), "flanged-bolt": _load("flanged.csv")}
LENGTHS = {k: str(r["lengths"]).split("|") for k, r in _load("lengths.csv").items()}
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

# SolidCraft takes one separator between the type and the size, and ignores case; the hyphen before L is part of the code.
CODE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[0-9]))?([0-9]{{1,8}})(?:-([0-9.]{{1,8}}))?$", re.I)


@dataclass
class Bolt:
    code: str
    part_type: str
    design: str
    key: str              # the row of the size table
    size: int             # M
    length: int           # L
    row: dict
    kind: dict
    source: str = "S1"
    page: str = "3181"


def sizes(typ):
    return str(TYPES[typ]["sizes"]).split("|")


def row_key(typ, size):
    """FJKBB is the fine thread type: its M24 and M30 have their own rows; its M20 is the row FJKB prints (x2.5 in both columns)."""
    return size + "F" if typ == "FJKBB" and size != "20" else size


def row_of(typ, size):
    return SIZES[TYPES[typ]["design"]][row_key(typ, size)]


def fixed_length(typ, size):
    """The printed L of a fixed length type; the flanged type has none."""
    return str(row_of(typ, size)["L"])


def valid(typ, size, length):
    if size not in sizes(typ):
        return False
    if TYPES[typ]["selectable"] == "yes":
        return length in LENGTHS.get(typ + size, [])
    return length == ""


def split_sizes(typ, run):
    """Every real code that has one hyphen more than a run of digits."""
    return [f"{typ}{run[:i]}-{run[i:]}" for i in range(1, len(run)) if valid(typ, run[:i], run[i:])]


def unlisted_size(typ, size, name):
    text = f"{name}: M{size} is not listed for {typ} {PAGE}; listed: {', '.join(sizes(typ))}"
    if typ in ("FJKB", "FJKBS") and size == "30":
        return text + "; M30 is made with fine thread only: FJKBB30"
    if typ == "FJKBB" and size in ("12", "16"):
        return text + f"; did you mean FJKB{size} (coarse thread)?"
    if typ == "FJKBF" and size == "24":
        return text + "; M24 is made with the fixed L of 112 mm: FJKB24"
    return text


def problem(typ, size, length):
    """Why the catalog does not offer the code, or "" when it does. The three generator.rhai readers give the same words."""
    name = typ + size + (f"-{length}" if length else "")
    if size not in sizes(typ):
        found = split_sizes(typ, size) if not length else []
        if found:
            return f"{name}: did you mean {' or '.join(found)}?"
        return unlisted_size(typ, size, name)
    if TYPES[typ]["selectable"] == "yes":
        return selectable_problem(typ, size, length, name)
    if not length:
        return ""
    fixed = fixed_length(typ, size)
    text = f"{name}: L of {typ}{size} is fixed at {fixed} mm and is not part of the code {PAGE}"
    if length == fixed:
        return text + f"; did you mean {typ}{size}?"
    sibling = TYPES[typ]["sibling"]
    if sibling and length in LENGTHS.get(f"{sibling}{size}", []):
        return text + f"; did you mean {sibling}{size}-{length}?"
    return text


def selectable_problem(typ, size, length, name):
    listed = LENGTHS[typ + size]
    if not length:
        return f"{name}: L is missing {PAGE}; listed: {', '.join(listed)}, such as {typ}{size}-{listed[0]}"
    if length in listed:
        return ""
    text = f"{name}: L {length} mm is not listed for {typ}{size} {PAGE}; listed: {', '.join(listed)}"
    for other, kind in TYPES.items():
        if kind["sibling"] == typ and size in sizes(other) and length == fixed_length(other, size):
            return text + f"; did you mean {other}{size} (L {length})?"
    return text


def parse(code: str, **opts) -> Bolt:
    if opts:
        raise ValueError("MISUMI leveling bolts have no order options")
    text = code.strip()
    if not (m := CODE.match(text)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, size, length = m[1].upper(), m[2], m[3] or ""
    if message := problem(typ, size, length):
        raise ValueError(message)
    kind = TYPES[typ]
    row = row_of(typ, size)
    return Bolt(code=typ + size + (f"-{length}" if length else ""), part_type=typ, design=kind["design"], key=row_key(typ, size),
                size=int(size), length=int(length or row["L"]), row=row, kind=kind)
