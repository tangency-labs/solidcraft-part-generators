"""MISUMI shoulder bolts, low head shoulder screws and MSBY: ordering-code reading and catalog dimensions.

Source: S1, MISUMI FA catalog 2019 US, pp.2414-2415. Every number is in data/*.csv, each row citing sources.toml. Public catalog pages only.
Codes: <type><D>-<L> (GMSB, LMSB and MSBY types), <type><D>-<L>-F<F>-M<M> (GDMSB types), <type><D>-<L>-<F> (FMSB types).
The words and the order of every refusal are the ones parametric/*/generator.rhai gives.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from math import ceil, floor
from pathlib import Path

from runtime.hyphen import parse as parse_hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
THREADS = _load("config-threads.csv")
LENGTHS = _load("lengths.csv")
NOT_AVAILABLE = _load("not-available.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
DIGITS = "0123456789"
SEPARATED = re.compile(r"^([A-Za-z]+)[ \-_/.](?=[0-9])")
SOCKET, KNURLED = "gmsb-socket-head", "gmsb-knurled-head"
LISTED = ("GMSB", "LMSB", "MSBY")           # families with a listed L; GDMSB and FMSB are configurable


class Unread(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Screw:
    code: str
    part_type: str
    family: str
    design: str
    row: str                   # configuration row
    D: float                   # shoulder diameter
    L: float                   # shoulder length, from the seat
    E: float                   # whole head, the MSBY collar included
    F: float                   # thread end, from the shoulder end face to the tip
    A: float                   # head diameter
    B: float | None            # hex socket across flats
    C: float | None            # hex socket depth
    M: float
    P: float
    T: float | None            # largest diameter of the undercut under the head
    equal: bool                # M = D: no step between shoulder and thread
    collar_d: float | None     # MSBY
    collar_w: float | None     # MSBY
    tolerance: str             # e9, g6 or h7
    D_upper: float
    D_lower: float
    material: str
    hardness: str
    strength_class: str
    surface: str
    identification: str
    page: str
    source: str


def design_of(typ):
    return KNURLED if TYPES[typ]["family"] == "MSBY" else SOCKET


def pitches():
    """{M: printed pitch}, from the D by M cells and the tables with one thread per D."""
    out = {r["M"]: r["P"] for r in [*SIZES.values(), *THREADS.values()] if r["M"]}
    return dict(sorted(out.items(), key=lambda item: float(item[0])))


def lengths(typ, d):
    """The L a type is offered in at this D: the listed ones less those whose mark leaves the type out."""
    kind, row = TYPES[typ], LENGTHS.get(f"{TYPES[typ]['length_table']}-{d}")
    if row is None or f"{typ}-{d}" in NOT_AVAILABLE:
        return []
    listed, marked = row["lengths"].split("|"), row["marked"].split("|")
    if typ == "SGMSB":                                          # "Dimensions in ( ) are only available for GMSB"
        return [v for v in listed if v not in marked]
    if kind["family"] == "LMSB" and kind["tolerance"] != "e9":  # "g6 and h7 tolerance is only applicable to sizes marked with *"
        return [v for v in listed if v in marked]
    return listed


def offered_sizes(typ):
    family = TYPES[typ]["family"]
    sizes = [r["D"] for r in SIZES.values() if r["family"] == family]
    return [d for d in sizes if family not in LISTED or lengths(typ, d)]


def thread_sizes(d):
    return [r["M"] for r in THREADS.values() if r["D"] == d]


def f_range(family, d):
    """The printed F range in mm; for the FMSB types M <= F <= M x 3 in whole millimeters."""
    row = SIZES[f"{family}-{d}"]
    if family == "FMSB":
        return ceil(float(row["M"])), floor(float(row["M"]) * float(DRAWING["f_high"]))
    return int(row["f_min"]), int(row["f_max"])


def near_types(typ):
    """The types to name when this one lacks a D or L: for LMSB types the configurable one with the same head and tolerance, for GMSB types
    those of the same table, first the same tolerance, then the same material."""
    kind = TYPES[typ]
    if kind["family"] == "LMSB":
        return ["F" + typ[1:]]
    if kind["family"] != "GMSB":
        return []
    others = [t for t, k in TYPES.items() if k["family"] == "GMSB" and t != typ]
    return sorted(others, key=lambda t: (TYPES[t]["tolerance"] != kind["tolerance"], TYPES[t]["material"] != kind["material"]))


def parse(code: str, **opts) -> Screw:
    if opts:
        raise ValueError("MISUMI shoulder screws have no order options")
    # SolidCraft takes one separator between the type and D; the other hyphens are part of the code.
    return parse_hyphen(SEPARATED.sub(r"\1", code.strip()), _read, Unread)


def _digits(text):
    return bool(text) and all(c in DIGITS for c in text)


def _whole(text):
    return _digits(text) and len(text) < 6 and not (len(text) > 1 and text[0] == "0")


def _tenths(text):
    """The number in tenths, or None when it is not written with at most one decimal."""
    parts = text.split(".")
    if len(parts) > 2 or not _whole(parts[0]):
        return None
    if len(parts) == 1:
        return int(parts[0]) * 10
    if len(parts[1]) != 1 or not _digits(parts[1]):
        return None
    return int(parts[0]) * 10 + int(parts[1])


def _short(tenths):
    return str(tenths // 10) + (f".{tenths % 10}" if tenths % 10 else "")


def _split(text):
    for i, c in enumerate(text):
        if c in DIGITS:
            return text[:i], text[i:]
    return text, ""


def _page(typ):
    return f" (2019 US catalog p.{TYPES[typ]['page']})"


def _near(typ, d, length):
    """"; the nearest offered code is ..." for a D or L this type lacks, or ""."""
    for other in near_types(typ):
        code = f"{other}{d}-{length}"
        if TYPES[other]["family"] == "FMSB":
            row = SIZES.get(f"LMSB-{d}")
            if row is None:
                continue
            code += "-" + row["F"]
            if _config_fault(code, other, [d, length, row["F"]]) is None:
                return f"; the nearest offered code is {code}"
        elif length in lengths(other, d):
            return f"; the nearest offered code is {code}"
    return ""


def _no_size(typ, d):
    return f"{typ}{d}: the page lists no D{d} for {typ}; it is offered as D {', '.join(offered_sizes(typ))}{_page(typ)}"


def _listed_fault(text, typ, parts):
    if len(parts) != 2 or _tenths(parts[0]) is None or _tenths(parts[1]) is None:
        return Unread(f"{typ} is ordered as {typ}<D>-<L>{_page(typ)}")
    d, length = parts
    if f"{typ}-{d}" in NOT_AVAILABLE:
        return ValueError(f"{text}: {typ} is printed as not available for D{d}{_page(typ)}{_near(typ, d, length)}")
    if d not in offered_sizes(typ):
        return ValueError(_no_size(typ, d))
    listed = lengths(typ, d)
    if length in listed:
        return None
    tail = f"{_page(typ)}; listed: {', '.join(listed)}{_near(typ, d, length)}"
    if length in LENGTHS[f"{TYPES[typ]['length_table']}-{d}"]["lengths"].split("|"):
        if typ == "SGMSB":
            return ValueError(f"{text}: L {length} of D{d} is printed in parentheses, for GMSB only{tail}")
        return ValueError(f"{text}: L {length} of D{d} has no asterisk, so it is not offered in {TYPES[typ]['tolerance']}{tail}")
    return ValueError(f"{text}: {length} mm is not a listed L of {typ}{d}{tail}")


def _respelled(typ, parts, letters):
    """The code with the letters it lacks (F and M) or has too many (FMSB types), when that is a real one."""
    if len(parts) != len(letters) + 2:
        return None
    fixed = parts[:2] + [c + p.lstrip("FM") for p, c in zip(parts[2:], letters)]
    if fixed == parts or _config_fault("", typ, fixed) is not None:
        return None
    return typ + "-".join(fixed)


def _config_fault(text, typ, parts):
    family, page = TYPES[typ]["family"], _page(typ)
    letters = ["F", "M"] if family == "GDMSB" else [""]
    usage = f"{typ} is ordered as {typ}<D>-<L>" + ("-F<F>-M<M>" if family == "GDMSB" else "-<F>") + "; L takes 0.1 mm steps" + page
    if len(parts) != len(letters) + 2 or not all(p.startswith(c) for p, c in zip(parts[2:], letters)):
        return Unread(usage)
    d = parts[0]
    values = [p[len(c):] for p, c in zip(parts[2:], letters)]
    l10, f10 = _tenths(parts[1]), _tenths(values[0])
    if _tenths(d) is None or l10 is None or f10 is None or (family == "GDMSB" and not _whole(values[1])):
        return Unread(usage)
    if d not in offered_sizes(typ):
        return ValueError(_no_size(typ, d))
    row = SIZES[f"{family}-{d}"]
    if family == "GDMSB" and values[1] not in thread_sizes(d):
        return ValueError(f"{text}: M{values[1]} is not offered for D{d}{page}; M is one of {', '.join(thread_sizes(d))}")
    if not int(row["l_min"]) * 10 <= l10 <= int(row["l_max"]) * 10:
        return ValueError(f"{text}: L must be {row['l_min']} to {row['l_max']} for D{d}{page}")
    low, high = f_range(family, d)
    step = 5 if family == "GDMSB" else 10
    if f10 % step or not low * 10 <= f10 <= high * 10:
        return ValueError(f"{text}: F must be {low} to {high} in {_short(step)} mm steps for D{d}{page}")
    if l10 + f10 > int(row["lf_max"]) * 10:
        return ValueError(f"{text}: L + F is {_short(l10 + f10)} mm, more than the {row['lf_max']} mm printed for D{d}{page}")
    return None


def _read(code: str) -> Screw:
    text = code.strip().upper()
    typ, rest = _split(text)
    kind = TYPES.get(typ)
    if kind is None or not rest:
        raise ValueError(f"`{text}` is not a MISUMI shoulder screw ordering code")
    parts = rest.split("-")
    if kind["family"] in LISTED:
        fault = _listed_fault(text, typ, parts)
    else:
        fault = _config_fault(text, typ, parts)
        if isinstance(fault, Unread):
            fixed = _respelled(typ, parts, ["F", "M"] if kind["family"] == "GDMSB" else [""])
            if fixed:
                fault = ValueError(f"{text}: did you mean {fixed}?")
    if fault is not None:
        raise fault
    return _screw(typ, kind, parts)


def _screw(typ, kind, parts):
    family, d = kind["family"], parts[0]
    row, l10 = SIZES[f"{family}-{d}"], _tenths(parts[1])
    code, name = f"{typ}{d}-{_short(l10)}", f"{family}-{d}"
    f10, m, pitch = None, row["M"], row["P"]
    if family == "GDMSB":
        f10, m = _tenths(parts[2][1:]), parts[3][1:]
        name += "-" + m
        pitch = THREADS[name]["P"]
        code += f"-F{_short(f10)}-M{m}"
    elif family == "FMSB":
        f10 = _tenths(parts[2])
        code += "-" + _short(f10)
    tol, some = kind["tolerance"], lambda column: float(row[column]) if row[column] else None
    big = family == "MSBY"
    return Screw(code=code, part_type=typ, family=family, design=design_of(typ), row=name, D=float(d), L=l10 / 10, E=float(row["E"]),
                 F=float(row["F"]) if f10 is None else f10 / 10, A=float(row["A"]), B=some("B"), C=some("C"), M=float(m), P=float(pitch),
                 T=some("T"), equal=m == d, collar_d=float(d) + float(DRAWING["collar_add"]) if big else None,
                 collar_w=float(DRAWING["collar_w"]) if big else None, tolerance=tol, D_upper=float(row[tol + "_upper"]),
                 D_lower=float(row[tol + "_lower"]), material=kind["material"], hardness=kind["hardness"],
                 strength_class=kind["strength_class"], surface=kind["surface"], identification=kind["identification"], page=kind["page"],
                 source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["GMSB10-50", "HDSMSB6.5-30-F12-M5"]:
        print(parse(c))
