"""MISUMI adjusting stopper screws ANB, ANFB (hexagon socket), ANS (wrench flats), HANS, HANB (hexagon socket and flats at the tip), ANH
(hexagon head) and ANK (knurled knob) with their material and thread variants: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1694 "Adjusting Stopper Screws, Hex
Socket Head Type / With Wrench Flats" and p.1695 "Wrench Flats with Hex Socket / Hex Bolt / Knurled Knob Type". Codes: <type><M>-<L>.
Fine and coarse thread are separate types, not an option. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ANB, ANS, HANS, ANH and ANK adjusting stopper screw"
SOCKET, FLAT, PILOT, BOLT, KNOB = "anb-socket-screw", "anb-flat-screw", "anb-pilot-screw", "anb-hex-bolt", "anb-knob-screw"
FILES = {SOCKET: "socket.csv", FLAT: "flat.csv", PILOT: "pilot.csv", BOLT: "bolt.csv", KNOB: "knob.csv"}


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {design: _load(name) for design, name in FILES.items()}      # 8F: M8 fine thread, 8C: M8 coarse thread
LENGTHS = _load("lengths.csv")                                       # STD-8: the lengths of M8 in the list STD; several types share a list
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

# SolidCraft takes one separator between the type and the size, and ignores case; the hyphen before L is part of the code.
_NAMES = "|".join(sorted(TYPES, key=len, reverse=True))
CODE = re.compile(rf"^({_NAMES})(?:[ \-_/.](?=[0-9]))?([0-9]{{1,8}})(?:-([0-9.]{{1,8}}))?$", re.I)
WHOLE = re.compile(r"[1-9][0-9]*")


@dataclass
class Part:
    code: str
    part_type: str
    design: str
    key: str              # the row of the size table
    row: dict
    kind: dict
    length: int
    source: str = "S1"
    page: str = ""


def page(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def sizes(typ):
    return str(TYPES[typ]["sizes"]).split("|")


def row_key(typ, size):
    return size + TYPES[typ]["thread"]


def length_row(typ, size):
    return LENGTHS[f"{TYPES[typ]['list']}-{size}"]


def lengths(typ, size):
    return str(length_row(typ, size)["lengths"]).split("|")


def in_range(row, length):
    return row["l_min"] <= int(length) <= row["l_max"]


def offered(typ, size, length):
    if size not in sizes(typ):
        return False
    if TYPES[typ]["mode"] == "selectable":
        return length in lengths(typ, size)
    return bool(WHOLE.fullmatch(length)) and in_range(length_row(typ, size), length)


def split_sizes(typ, run):
    """Every real code that has one hyphen more than a run of digits."""
    return [f"{typ}{run[:i]}-{run[i:]}" for i in range(1, len(run)) if offered(typ, run[:i], run[i:])]


def unlisted_size(typ, size, name):
    text = f"{name}: M{size} is not listed for {typ} {page(typ)}; listed: {', '.join(sizes(typ))}"
    other = TYPES[typ]["coarse"]
    if other and size in sizes(other):
        return text + f"; M{size} is printed with coarse thread only: {other}{size}"
    return text


def length_problem(typ, size, length, name):
    row, configurable = length_row(typ, size), TYPES[typ]["mode"] == "configurable"
    if not length:
        text = f"{name}: L is missing {page(typ)}; "
        if configurable:
            return text + f"{row['l_min']} to {row['l_max']} mm in 1 mm steps, such as {typ}{size}-{row['l_min']}"
        listed = lengths(typ, size)
        return text + f"listed: {', '.join(listed)}, such as {typ}{size}-{listed[0]}"
    if offered(typ, size, length):
        return ""
    if configurable:
        if not WHOLE.fullmatch(length):
            return f"{name}: L {length} is not a whole number of millimeters {page(typ)}"
        return f"{name}: L {length} mm is outside the printed range {row['l_min']} to {row['l_max']} mm of {typ}{size} {page(typ)}"
    text = f"{name}: L {length} mm is not listed for {typ}{size} {page(typ)}; listed: {', '.join(lengths(typ, size))}"
    other = TYPES[typ]["sibling"]
    return text + f"; did you mean {other}{size}-{length}?" if other and offered(other, size, length) else text


def problem(typ, size, length):
    """Why the catalog does not offer the code, or "" when it does. The five generator.rhai readers give the same words."""
    name = typ + size + (f"-{length}" if length else "")
    if size in sizes(typ):
        return length_problem(typ, size, length, name)
    found = [] if length else split_sizes(typ, size)
    return f"{name}: did you mean {' or '.join(found)}?" if found else unlisted_size(typ, size, name)


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI adjusting stopper screws have no order options")
    text = code.strip()
    if not (m := CODE.match(text)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, size, length = m[1].upper(), m[2], m[3] or ""
    if message := problem(typ, size, length):
        raise ValueError(message)
    kind, key = TYPES[typ], row_key(typ, size)
    return Part(code=f"{typ}{size}-{length}", part_type=typ, design=kind["design"], key=key, row=SIZES[kind["design"]][key], kind=kind,
                length=int(length), page=str(kind["page"]))
