"""MISUMI stopper bolts, stopper screws and locating bolts (2019 US catalog p.1696 and p.1697): ordering-code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, the spread 2019_US_1696_001.pdf.
Codes: <type><M>-<L>, and <type><M>-LC<L> for the 1 mm length alteration of the stopper bolts.
Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAMES = {"strcb-stopper-bolt": "MISUMI STRCB, STRB and STRC stopper bolts", "strcb-stopper-screw": "MISUMI STSCC stopper screws",
         "strcb-round-head": "MISUMI STCB, STBB and STBC round head locating bolts",
         "strcb-round-tip": "MISUMI STCA and STBA round tip locating bolts"}


def _rows(name):
    return read_csv(DATA / name)


def _by_m(name):
    return {int(r["M"]): {k: (num(v) if v != "" else None) for k, v in r.items()} for r in _rows(name)}


TYPES = {r["key"]: r for r in _rows("types.csv")}
GROUPS = {r["key"]: r["lengths"].split("|") for r in _rows("lengths.csv")}
STOPPER, ROUND_HEAD, ROUND_TIP = _by_m("stopper.csv"), _by_m("round-head.csv"), _by_m("round-tip.csv")
NUT, SCREW, CHAMFERS = _by_m("nut.csv"), _by_m("screw.csv"), _by_m("chamfers.csv")

CODE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[0-9]))?([0-9]{{1,8}})(?:-([A-Z0-9.]{{1,8}}))?$",
                  re.I)


@dataclass
class Part:
    code: str
    part_type: str
    design: str
    size: int              # M
    length: int            # L, or the altered LC
    socket: bool
    fine: bool
    row: dict              # the printed row of the size
    kind: dict
    source: str = "S1"

    @property
    def page(self):
        return page_number(self.part_type)

    @property
    def pitch(self):
        return pitch_of(self.part_type, self.size)


def page_number(typ):
    return "1696" if "round" in TYPES[typ]["design"] else "1697"


def page_of(typ):
    return f"(2019 US catalog p.{page_number(typ)})"


def sizes(typ):
    return TYPES[typ]["sizes"].split("|") if TYPES[typ]["sizes"] else []


def lengths_of(typ, size):
    if size not in sizes(typ):
        return []
    group = TYPES[typ]["group"]
    if group == "ST":                   # a printed range in 5 mm steps
        row = STOPPER[int(size)]
        return [str(n) for n in range(row["length_min"], row["length_max"] + 1, 5)]
    return GROUPS[group + size]


def table_of(typ):
    return {"strcb-stopper-bolt": STOPPER, "strcb-stopper-screw": SCREW, "strcb-round-head": ROUND_HEAD,
            "strcb-round-tip": ROUND_TIP}[TYPES[typ]["design"]]


def pitch_of(typ, size):
    row = table_of(typ)[int(size)]
    if TYPES[typ]["design"] == "strcb-stopper-screw":
        return row["pitch"]
    return row["pitch_fine" if TYPES[typ]["thread"] == "F" else "pitch_coarse"]


def valid(typ, size, length):
    return length in lengths_of(typ, size)


def digits(text):
    return bool(text) and all(c in "0123456789" for c in text)


def whole(text):
    """Digits with no leading zero."""
    return digits(text) and not text.startswith("0")


def split_sizes(typ, run):
    """Every real code that has one hyphen more than a run of digits."""
    return [f"{typ}{run[:i]}-{run[i:]}" for i in range(1, len(run)) if valid(typ, run[:i], run[i:])]


def m3_text(typ, length):
    other = TYPES[typ]["m3"]
    text = "; M3 is made with coarse thread only and only as STRB3 and STRN3"
    if other == "other" or not valid(other, "3", length):
        return text
    return f"{text}; did you mean {other}3-{length}?"


def m16_text(typ, length):
    base = TYPES[typ]["base"]
    if not base or not valid(base, "16", length):
        return ""
    return f"; M16 is listed only for STCB, STBB, STCA and STBA; did you mean {base}16-{length}?"


def unlisted_size(typ, size, length, name):
    text = f"{name}: M{size} is not listed for {typ} {page_of(typ)}; listed: {', '.join(sizes(typ))}"
    if size == "3" and TYPES[typ]["m3"]:
        return text + m3_text(typ, length)
    if size == "16":
        return text + m16_text(typ, length)
    return text


def lc_problem(typ, size, length, name):
    value = length[2:]
    if TYPES[typ]["group"] != "ST":
        text = f"{name}: the alteration LC is offered only for the stopper bolts (2019 US catalog p.1697)"
        if not valid(typ, size, value):
            return text
        return f"{text}; did you mean {typ}{size}-{value}?"
    if not whole(value) or len(value) > 3:
        return f"{name}: LC is a whole number of mm (1 mm steps), such as LC22 {page_of(typ)}"
    listed = lengths_of(typ, size)
    low, high = listed[0], listed[-1]
    if int(low) < int(value) < int(high):
        return ""
    text = f"{name}: LC must be more than {low} and less than {high} mm for {typ}{size}"
    if not valid(typ, size, value):
        return text
    return f"{text}; did you mean {typ}{size}-{value}?"


def between(typ, size, length):
    if TYPES[typ]["group"] != "ST" or not whole(length) or len(length) > 3:
        return False
    listed = lengths_of(typ, size)
    return int(listed[0]) < int(length) < int(listed[-1])


def length_problem(typ, size, length, name):
    text = f"{name}: L {length} mm is not listed for {typ}{size} {page_of(typ)}; listed: {', '.join(lengths_of(typ, size))}"
    if between(typ, size, length):
        return f"{text}; a length between the listed ones is the alteration LC: did you mean {typ}{size}-LC{length}?"
    base = TYPES[typ]["base"]
    if not base or not valid(base, size, length):
        return text
    return f"{text}; listed for {base} (black oxide): did you mean {base}{size}-{length}?"


def missing_type(typ, size, length, name):
    other = TYPES[typ]["base"]
    text = f"{name}: there is no {typ}, the fine thread hex socket round head has no black oxide type {page_of(typ)}"
    if not valid(other, size, length):
        return text
    return f"{text}; did you mean {other}{size}-{length}?"


def problem(typ, size, length):
    """Why the catalog does not offer the code, or "" when it does. The four generator.rhai readers give the same words."""
    name = typ + size + (f"-{length}" if length else "")
    if not sizes(typ):
        return missing_type(typ, size, length, name)
    if size not in sizes(typ):
        found = split_sizes(typ, size) if not length else []
        if found:
            return f"{name}: did you mean {' or '.join(found)}?"
        return unlisted_size(typ, size, length, name)
    if not length:
        listed = lengths_of(typ, size)
        return f"{name}: L is missing {page_of(typ)}; listed: {', '.join(listed)}, such as {typ}{size}-{listed[0]}"
    if length.startswith("LC"):
        return lc_problem(typ, size, length, name)
    if valid(typ, size, length):
        return ""
    return length_problem(typ, size, length, name)


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI stopper bolts have no order options")
    text = code.strip().upper()
    if not (m := CODE.match(text)):
        raise ValueError(f"`{text}` is not a MISUMI stopper bolt or locating bolt ordering code")
    typ, size, length = m[1].upper(), m[2], (m[3] or "").upper()
    if message := problem(typ, size, length):
        raise ValueError(message)
    kind = TYPES[typ]
    return Part(code=f"{typ}{size}-{length}", part_type=typ, design=kind["design"], size=int(size),
                length=int(length.removeprefix("LC")), socket=kind["socket"] == "yes", fine=kind["thread"] == "F",
                row=table_of(typ)[int(size)], kind=kind)
