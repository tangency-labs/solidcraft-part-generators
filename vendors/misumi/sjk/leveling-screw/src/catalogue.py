"""MISUMI screw jacks SJKB, SJKN, SJKS; leveling screws LVW, LVFW, LVGB (and their M and S types); leveling bolts LVB, LVFB, LLVB; lock nuts
LVN: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1714 "Screw Jacks / Leveling Screws"
and p.1715 "Leveling Bolts / Lock Nuts". Codes: SJK<type><B>-<S>[-NR], <type><M>-<L>, and <type><M> for the lock nuts.
Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI SJK, LVW, LVG, LVB, LLVB and LVN leveling part"
JACK, SOCKET, FLAT, BOLT, NUT = "sjk-screw-jack", "sjk-socket-screw", "sjk-flat-screw", "sjk-hex-bolt", "sjk-lock-nut"
FILES = {JACK: "jack.csv", SOCKET: "socket.csv", FLAT: "flat.csv", BOLT: "bolt.csv", NUT: "nut.csv"}


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {design: _load(name) for design, name in FILES.items()}
STROKES = _load("strokes.csv")
MISPRINTS = {k: r["meant"] for k, r in _load("misprints.csv").items()}      # the heads LNV and LNVM of the lock nut size table
NOT_OFFERED = tuple(MISPRINTS)                                              # read only so that they reach their refusal
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
JACK_THREADS = {str(r["M"]): k for k, r in SIZES[JACK].items()}

# SolidCraft takes one separator between the type and the size, and ignores case; the hyphens before S, L and NR are part of the code.
_NAMES = "|".join(sorted([*TYPES, *MISPRINTS], key=len, reverse=True))
CODE = re.compile(rf"^({_NAMES})(?:[ \-_/.](?=[0-9]))?([0-9]{{1,8}})(?:-([0-9.]{{1,8}}))?(?:(-|[ _/.]?)([A-Z]{{1,8}}))?$", re.I)
WHOLE = re.compile(r"[1-9][0-9]*")


@dataclass
class Part:
    code: str
    part_type: str
    design: str
    key: str              # the row of the size table
    row: dict
    kind: dict
    length: int = 0       # L of a screw or bolt; the stroke S of a screw jack
    nr: bool = False
    limits: tuple = field(default=())     # printed range of L of a screw jack
    source: str = "S1"
    page: str = ""


def page(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def sizes(typ):
    return str(TYPES[typ]["sizes"]).split("|")


def row_key(typ, size):
    """The thick bolts LLVB (T) and LVGS with its stainless washers (S) have their own rows."""
    return size + (TYPES[typ]["suffix"] or "")


def row_of(typ, size):
    return SIZES[TYPES[typ]["design"]][row_key(typ, size)]


def lengths(typ, size):
    return str(row_of(typ, size)["lengths"]).split("|")


def in_range(row, length):
    return row["l_min"] <= int(length) <= row["l_max"]


def offered(typ, size, length):
    if size not in sizes(typ):
        return False
    if TYPES[typ]["mode"] == "selectable":
        return length in lengths(typ, size)
    return bool(WHOLE.fullmatch(length)) and in_range(row_of(typ, size), length)


def split_sizes(typ, run):
    """Every real code that has one hyphen more than a run of digits."""
    return [f"{typ}{run[:i]}-{run[i:]}" for i in range(1, len(run)) if offered(typ, run[:i], run[i:])]


def unlisted_size(typ, size, name):
    jack = TYPES[typ]["design"] == JACK
    shown = f"B {size} mm" if jack else f"M{size}"
    text = f"{name}: {shown} is not listed for {typ} {page(typ)}; listed: {', '.join(sizes(typ))}"
    if jack and size in JACK_THREADS:
        return text + f"; the code has the width B, not the thread M{size}: did you mean {typ}{JACK_THREADS[size]}?"
    return text


def jack_problem(typ, size, stroke, alt, name):
    listed = lengths(typ, size)
    if not stroke:
        return f"{name}: S is missing {page(typ)}; listed: {', '.join(listed)}, such as {typ}{size}-{listed[0]}"
    if stroke not in listed:
        return f"{name}: S {stroke} mm is not listed for {typ}{size} {page(typ)}; listed: {', '.join(listed)}"
    if alt not in ("", "NR"):
        return f"{name}: alteration {alt} is not printed {page(typ)}; printed: NR"
    return ""


def nut_problem(typ, size, length, name):
    if length:
        return f"{name}: a lock nut has no length in its code {page(typ)}; did you mean {typ}{size}?"
    return ""


def misprinted(typ, size, length, name):
    meant = MISPRINTS[typ]
    text = f"{name}: the type is {meant} {page(meant)}; only the head of the size table reads {typ}"
    return text if length or size not in sizes(meant) else text + f"; did you mean {meant}{size}?"


def length_problem(typ, size, length, name):
    row, configurable = row_of(typ, size), TYPES[typ]["mode"] == "configurable"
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


def problem(typ, size, length, alt=""):
    """Why the catalog does not offer the code, or "" when it does. The five generator.rhai readers give the same words."""
    name = typ + size + (f"-{length}" if length else "") + (f"-{alt}" if alt else "")
    if typ in MISPRINTS:
        return misprinted(typ, size, length, name)
    design = TYPES[typ]["design"]
    if size not in sizes(typ):
        found = split_sizes(typ, size) if not length and not alt and design != NUT else []
        return f"{name}: did you mean {' or '.join(found)}?" if found else unlisted_size(typ, size, name)
    if design == JACK:
        return jack_problem(typ, size, length, alt, name)
    if design == NUT:
        return nut_problem(typ, size, length, name)
    return length_problem(typ, size, length, name)


def readable(match):
    """Whether the design of the type has a field for everything that was written."""
    typ, length, hyphen, alt = match[1].upper(), match[3] or "", match[4], match[5]
    if typ in TYPES and TYPES[typ]["design"] == JACK:
        return "." not in length and (not alt or hyphen == "-" or bool(length))
    return not alt


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI leveling parts have no order options")
    text = code.strip()
    if not (m := CODE.match(text)) or not readable(m):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, size, length, alt = m[1].upper(), m[2], m[3] or "", (m[5] or "").upper()
    if message := problem(typ, size, length, alt):
        raise ValueError(message)
    if alt and m[4] != "-":
        whole = f"{typ}{size}-{length}"
        raise ValueError(f"{whole}{alt}: did you mean {whole}-{alt}?")
    kind, stroke = TYPES[typ], STROKES.get(length, {}) if TYPES[typ]["design"] == JACK else {}
    return Part(code=typ + size + (f"-{length}" if length else "") + (f"-{alt}" if alt else ""), part_type=typ, design=kind["design"],
                key=row_key(typ, size), row=row_of(typ, size), kind=kind, length=int(length or 0), nr=alt == "NR",
                limits=(stroke["L_min"], stroke["L_max"]) if stroke else (), page=str(kind["page"]))
