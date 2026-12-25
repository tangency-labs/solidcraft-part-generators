"""MISUMI long nuts for HFS6 aluminum extrusions: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, "Long Nuts", S1 p.2763.
Codes: {type}-L without holes, {type}-L-M-N-P-S with a configurable pitch, {type}-L-M-XA to XE with configurable hole positions.
Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI HFS6 long nuts"
SPOTS = ("XA", "XB", "XC", "XD", "XE")


def _load(name, key="key"):
    return {r[key]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
REFUSED = _load("refused.csv")
SECTIONS = _load("sections.csv")
SCALED = _load("scaled.csv")
LIMITS = {name: row["value"] for name, row in _load("limits.csv", "name").items()}
NUMBER = "|".join(sorted([*TYPES, *REFUSED], key=len, reverse=True))
PRINTED = re.compile(rf"^({NUMBER})(?:-([A-Z0-9][A-Z0-9.-]{{0,59}}))?$")
JOINED = re.compile(rf"^({NUMBER})[ _/.]?([A-Z0-9][A-Z0-9.-]{{0,59}})$")          # SolidCraft takes one other separator here
WHOLE = r"([1-9][0-9]{0,3})"
FORMS = {"plain": re.compile(rf"{WHOLE}"), "pitch": re.compile(rf"{WHOLE}-M{WHOLE}-N{WHOLE}-P{WHOLE}-{WHOLE}"),
         "spots": re.compile(rf"{WHOLE}-M{WHOLE}-XA{WHOLE}(?:-XB{WHOLE}(?:-XC{WHOLE}(?:-XD{WHOLE}(?:-XE{WHOLE})?)?)?)?")}


@dataclass
class LongNut:
    code: str
    part_type: str
    form: str
    section: str
    length: int
    thread: int                 # 0 without holes
    holes: tuple                # distance of each tapped hole from the end x = 0
    neck_w: float               # A
    width: float                # B
    flange_h: float             # E
    plate_t: float              # T
    material: str
    surface: str
    page: str
    source: str

    @property
    def back_w(self):
        """Width of the back between the flanks: scaled from the drawing, not printed."""
        return SCALED[self.section]["bottom_w"]


def page_of(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def written(typ, code):
    return f"{code}: the code is {TYPES[typ]['order']}, for example {TYPES[typ]['example']} {page_of(typ)}"


def between(what, value, low, high):
    return "" if low <= value <= high else f"{what} {value} is outside {low} to {high} mm"


def pitch_problem(length, m, first, pitch, holes):
    edge, two = LIMITS["edge"], LIMITS["pitch_per_m"] * m
    if found := between("N", first, edge, length - edge) or between("P", pitch, two, length - two):
        return found
    low, high = LIMITS["holes_min"], LIMITS["holes_max"]
    if not low <= holes <= high:
        return f"S {holes} is outside {low} to {high} tapped holes"
    last = first + (holes - 1) * pitch
    return "" if last <= length - edge else f"the last hole would be at {last} mm, past L - 5 = {length - edge} mm"


def spots_problem(length, m, spots):
    edge, before = LIMITS["edge"], None
    for name, spot in zip(SPOTS, spots):
        if found := between(name, spot, edge, length - edge):
            return found
        if before and spot <= before[1]:
            return f"{name} must be larger than {before[0]}, as drawn"
        if before and spot - before[1] <= m:
            return f"the holes {before[0]} and {name} would run into each other"
        before = name, spot
    return ""


def read(typ, rest):
    """(why the catalog does not offer the code or "", L, M, the hole places)."""
    code, kind = f"{typ}-{rest}", TYPES[typ]
    m = FORMS[kind["form"]].fullmatch(rest)
    if not m:
        return written(typ, code), 0, 0, ()
    length, *more = [int(v) for v in m.groups() if v]
    thread, more = (more[0], more[1:]) if more else (0, [])
    found = between("L", length, kind["l_min"], kind["l_max"])
    sizes = LIMITS["threads"].split("|")
    if not found and thread and f"M{thread}" not in sizes:
        found = f"M{thread} is not listed, listed: {', '.join(sizes)}"
    if kind["form"] == "pitch":
        found = found or pitch_problem(length, thread, *more)
        places = [more[0] + i * more[1] for i in range(more[2])] if not found else ()
    else:
        found, places = found or spots_problem(length, thread, more), more
    return f"{code}: {found} {page_of(typ)}" if found else "", length, thread, tuple(places)


def parse(code: str, **opts) -> LongNut:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    printed = PRINTED.match(text)
    if not (m := printed or JOINED.match(text)):
        raise ValueError(f"`{text}` is not an ordering code of the {NAME}")
    typ, rest = m[1], m[2] or ""
    if typ in REFUSED:
        raise ValueError(f"{typ}: {REFUSED[typ]['why']}")
    if not printed:
        if not read(typ, rest)[0]:
            raise ValueError(f"{typ}{rest}: did you mean {typ}-{rest}?")
        raise ValueError(f"`{typ}{rest}` is not an ordering code of the {NAME}")
    if not rest:
        raise ValueError(written(typ, typ))
    problem, length, thread, places = read(typ, rest)
    if problem:
        raise ValueError(problem)
    kind = TYPES[typ]
    size = SECTIONS[kind["section"]]
    return LongNut(code=text, part_type=typ, form=kind["form"], section=kind["section"], length=length, thread=thread, holes=places,
                   neck_w=size["neck_w"], width=size["width"], flange_h=size["flange_h"], plate_t=size["plate_t"], material=kind["material"],
                   surface=kind["surface"], page=str(kind["page"]), source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HNTLF6-1800", "HNTLP6-200-M3-N10-P30-7", "HNTLS6-1050-M5-XA20-XB105"]:
        print(parse(c))
