"""MISUMI threaded stopper blocks: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1700 (L-shaped types) and
p.1701 (T-shaped, side counterbored and two-hole types). Public catalog pages only; no MISUMI CAD.

Codes: <type><M>-<H> (for example AJLTT5-15) and, for the two-hole type, <type><No>-<M|MS|D><size>-<MA|MSA|DA><size>-H<H>
(AJWM2-M8-MSA12-H30). The page prints a table for the Bottom Mounting Type (AJLN, AJLS) but no drawing of it, so those are refused.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI threaded stopper block"
DESIGNS = ("parallel", "perpendicular", "t-shaped", "side-counterbored", "two-hole")


def _number(value):
    try:
        number = float(value)
    except ValueError:
        return value
    return int(number) if number == int(number) and "." not in value else number


def _load(name, key):
    return {r[key]: {k: _number(v) if k not in ("heights", "key") and not k.endswith("_list") else v for k, v in r.items()}
            for r in read_csv(DATA / name)}


TYPES = _load("types.csv", "key")
SIZES = {d: _load(f"{d}.csv", "M") for d in DESIGNS[:4]}
TWO = _load("two-hole.csv", "No")
PITCH = _load("two-hole-pitch.csv", "M")
TAPS = _load("taps.csv", "key")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv", "key").items()}

NO_DRAWING = ("the page prints a table for the Bottom Mounting Type but no drawing of it, so its letters cannot be tied to features "
              "and it is not made (2019 US catalog p.1700)")
UNLISTED = {
    "AJLSTTS": "the page prints no stainless steel type with a fine thread (2019 US catalog p.1700); printed stainless: AJLTTS (coarse)",
    "AJLCTYS": "the page prints no stainless steel type of the perpendicular block (2019 US catalog p.1700); printed: AJLCTY, AJLCTYM",
    **{t: NO_DRAWING for t in ("AJLN", "AJLNM", "AJLNS", "AJLS", "AJLSS")},
}
NAMES = sorted([*TYPES, *UNLISTED], key=len, reverse=True)

SHAPE = re.compile(r"^([0-9]{1,3})-([0-9]{1,3})$")
TWO_SHAPE = re.compile(r"^([0-9])-([A-Z]{1,3}[0-9]{1,3})-([A-Z]{1,3}[0-9]{1,3})-(H?[0-9]{1,3})$")
HOLE = re.compile(r"^(M|MS|MSA|MA|D|DA)([0-9]+)$")
TYPE = re.compile(rf"^({'|'.join(NAMES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Block:
    code: str
    part_type: str
    design: str
    key: str               # the configuration row: the M size (F for a fine thread), or the two-hole No.
    height: int            # H
    row: dict = field(default_factory=dict)
    material: str = ""
    surface: str = ""
    page: int = 1700
    source: str = "S1"
    holes: tuple = ()      # two-hole: (letters, size) of the left and the right hole


def heights(row):
    return str(row["heights"]).split("|")


def _page(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def problem(typ, m, h):
    """Why the catalog does not offer <typ><m>-<h>, or "". The readers give the same words."""
    name = f"{typ}{m}-{h}"
    sizes = SIZES[TYPES[typ]["design"]]
    listed = [str(k) for k in sizes]
    if m not in listed:
        return f"{name}: M{m} is not listed {_page(typ)}; listed: {', '.join(listed)}"
    row = sizes[m]
    if h not in heights(row):
        return f"{name}: H {h} mm is not offered for M{m} {_page(typ)}; printed: {', '.join(heights(row))}"
    return ""


def hole_list(row, letters):
    """The sizes the No. offers for one way of writing a hole."""
    column = {"M": "M_list", "MS": "MS_list", "D": "M_list", "MA": "MA_list", "MSA": "MA_list", "DA": "MA_list"}[letters]
    return str(row[column]).split("|")


def two_problem(typ, no, left, right, h):
    name = f"{typ}{no}-{left}-{right}-{h}"
    page = _page(typ)
    if no not in [str(k) for k in TWO]:
        return f"{name}: No. {no} is not listed {page}; listed: {', '.join(str(k) for k in TWO)}"
    row = TWO[no]
    for text, allowed, where in ((left, ("M", "MS", "D"), "first"), (right, ("MA", "MSA", "DA"), "second")):
        m = HOLE.match(text)
        if not m or m[1] not in allowed:
            return f"{name}: the {where} hole is written {', '.join(allowed[:2])} or {allowed[2]} and its size {page}"
        letters, size = m[1], m[2]
        if size == "14" and letters in ("M", "D") and str(no) == "2":
            return f"{name}: {text} is not offered: (14) is for MS, the fine thread, only {page}"
        if size not in hole_list(row, letters):
            return f"{name}: {text} is not listed for No. {no} {page}; listed: {', '.join(hole_list(row, letters))}"
    if not h.startswith("H"):
        return f"{name}: H is written H{h} {page}"
    if h[1:] not in heights(row):
        return f"{name}: H {h[1:]} mm is not offered for No. {no} {page}; printed: {', '.join(heights(row))}"
    return ""


def split_type(whole):
    """(type, rest) of the longest type name the text starts with, a separator after it removed."""
    if not (m := TYPE.match(whole)):
        raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
    return m[1].upper(), m[2].upper()


def _read(whole):
    typ, rest = split_type(whole)
    if typ in UNLISTED:
        raise ValueError(f"{typ}{rest}: {UNLISTED[typ]}")
    kind = TYPES[typ]
    two = kind["design"] == "two-hole"
    if not (m := (TWO_SHAPE if two else SHAPE).match(rest)):
        raise NotPrinted(f"`{typ}{rest}` is not a {NAME} ordering code")
    if message := (two_problem if two else problem)(typ, *m.groups()):
        raise ValueError(message)
    common = dict(part_type=typ, design=kind["design"], material=kind["material"], surface=kind["surface"], page=kind["page"],
                  source=kind["source"])
    if two:
        no, left, right, h = m.groups()
        return Block(code=f"{typ}{no}-{left}-{right}-{h}", key=no, height=int(h[1:]), row=TWO[no],
                     holes=tuple(HOLE.match(t).groups() for t in (left, right)), **common)
    size, h = m.groups()
    row = SIZES[kind["design"]][size]
    return Block(code=f"{typ}{size}-{h}", key=size + ("F" if kind["thread"] == "fine" else ""), height=int(h), row=row, **common)


def parse(code: str, **opts) -> Block:
    if opts:
        raise ValueError("MISUMI threaded stopper blocks have no order options")
    text = code.strip().upper()
    typ, rest = split_type(text)
    return hyphen.parse(typ + rest, _read, NotPrinted)


def thread_of(part, letters=None, size=None):
    """(designation, tap drill) of the threaded hole; (None, size) for a plain hole written D or DA."""
    if letters is None:
        tap = TAPS[part.key]
    elif letters.startswith("D"):
        return None, int(size)
    else:
        tap = TAPS[size + ("F" if "S" in letters else "")]
    return tap["designation"], tap["tap"]


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["AJLTT5-15", "AJWM2-M8-MSA12-H30"]:
        print(parse(c))
