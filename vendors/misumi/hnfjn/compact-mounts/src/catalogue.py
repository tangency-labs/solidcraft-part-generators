"""MISUMI compact swivel leveling mounts (HNFJN, HNFJR), door caster kits (SQCM) and space saving anchor feet (HFDANK).

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.2930-2931. Codes:
HNFJN28-8-50 (type, pad D, thread M, stud length A), SQCM6, HFDANK8 and HFDANK8-SET. HFSANK and HFSANKW are refused: the page
draws them only as isometric sketches. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"


def _load(name):
    return {str(r["key"]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
MOUNTS = _load("mounts.csv")
DOOR = _load("door.csv")
ANCHOR = _load("anchor.csv")
DRAWN = _load("anchor-drawn.csv")
PAD = _load("pad.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
ALTERATIONS = ("SET", "SST")


@dataclass
class Part:
    code: str
    part_type: str
    design: str
    key: str
    row: dict
    length: float = 0.0          # A of the leveling mounts
    alteration: str = ""
    source: str = "S1"
    page: int = 2930


def _text(value):
    return f"{value:g}" if isinstance(value, float) else str(value)


def _join(items):
    return ", ".join(str(i) for i in items)


def _sizes(column, **where):
    out = []
    for row in MOUNTS.values():
        if all(_text(row[k]) == v for k, v in where.items()) and _text(row[column]) not in out:
            out.append(_text(row[column]))
    return out


def lengths(key):
    return str(MOUNTS[key]["A"]).split("|")


def leveling(typ, rest, name):
    m = re.fullmatch(r"(\d{1,3})(?:-(\d{1,3})(?:-(\d{1,4}))?)?", rest)
    if not m:
        raise ValueError(f"`{name}` is not a MISUMI {typ} ordering code, written like {typ}28-8-50 (2019 US catalog p.2930)")
    d, mm, length = m[1], m[2], m[3]
    threads = _sizes("M", D=d)
    if not threads:
        raise ValueError(f"{name}: D {d} is not listed for {typ} (2019 US catalog p.2930); listed: {_join(_sizes('D'))}")
    if mm is None:
        key = f"{d}-{threads[0]}"
        raise ValueError(f"{name}: M and A are missing; printed for {typ}{d}: M {_join(threads)}, such as "
                         f"{typ}{key}-{lengths(key)[0]} (2019 US catalog p.2930)")
    if mm not in threads:
        text = f"{name}: M{mm} is not listed for {typ}{d} (2019 US catalog p.2930); printed: M{', M'.join(threads)}"
        key = f"{d}-{threads[0]}"
        if len(threads) == 1 and length in lengths(key):
            text += f"; did you mean {typ}{key}-{length}?"
        raise ValueError(text)
    key = f"{d}-{mm}"
    if length is None:
        raise ValueError(f"{name}: A is missing (2019 US catalog p.2930); listed: {_join(lengths(key))}, such as "
                         f"{typ}{key}-{lengths(key)[0]}")
    if length not in lengths(key):
        text = f"{name}: A {length} is not listed for {typ}{key} (2019 US catalog p.2930); listed: {_join(lengths(key))}"
        other = [t for t in threads if t != mm and length in lengths(f"{d}-{t}")]
        if other:
            text += f"; did you mean {typ}{d}-{other[0]}-{length}?"
        raise ValueError(text)
    return Part(name, typ, "hnfjn-leveling-mount", key, MOUNTS[key], length=float(length))


def door(typ, rest, name):
    m = re.fullmatch(r"(\d{1,2})(?:-([A-Z]{2,4}))?", rest)
    if not m:
        raise ValueError(f"`{name}` is not a MISUMI SQCM ordering code, written like SQCM6 (2019 US catalog p.2930)")
    size, alt = m[1], m[2]
    if size not in DOOR:
        raise ValueError(f"{name}: No. {size} is not listed for SQCM (2019 US catalog p.2930); listed: {_join(DOOR)}")
    if alt:
        raise ValueError(f"{name}: no alteration is printed for SQCM; SET and SST are printed for the anchors only "
                         f"(2019 US catalog p.2931); did you mean SQCM{size}?")
    return Part(name, typ, "hnfjn-door-caster", size, DOOR[size])


def anchor(typ, rest, name):
    if typ != "HFDANK":
        raise ValueError(f"{name}: {typ} is not modeled: {TYPES[typ]['reason']} (2019 US catalog p.2931)")
    m = re.fullmatch(r"(\d{1,2})(?:-([A-Z]{2,4}))?", rest)
    if not m:
        glued = re.fullmatch(r"(\d)(SET|SST)", rest)
        if glued and glued[1] in ANCHOR:
            raise ValueError(f"{name}: did you mean HFDANK{glued[1]}-{glued[2]}?")
        raise ValueError(f"`{name}` is not a MISUMI HFDANK ordering code, written like HFDANK6 or HFDANK6-SET "
                         "(2019 US catalog p.2931)")
    size, alt = m[1], m[2] or ""
    if size not in ANCHOR:
        raise ValueError(f"{name}: No. {size} is not listed for HFDANK (2019 US catalog p.2931); listed: {_join(ANCHOR)}")
    if alt and alt not in ALTERATIONS:
        raise ValueError(f"{name}: alteration {alt} is not printed for HFDANK (2019 US catalog p.2931); printed: SET, SST")
    return Part(name, typ, "hnfjn-anchor-foot", size, ANCHOR[size], alteration=alt, page=2931)


def parse(code: str) -> Part:
    name = code.strip().upper()
    for typ in sorted(TYPES, key=len, reverse=True):
        if name.startswith(typ) and len(name) > len(typ):
            rest = name[len(typ):]
            read = {"hnfjn-leveling-mount": leveling, "hnfjn-door-caster": door, "hnfjn-anchor-foot": anchor}[TYPES[typ]["design"]]
            return read(typ, rest, name)
    raise ValueError(f"`{name}` is not a MISUMI HNFJN, HNFJR, SQCM or HFDANK ordering code")
