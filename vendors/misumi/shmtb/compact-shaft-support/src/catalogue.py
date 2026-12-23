"""MISUMI compact machined shaft supports (SHMT set screw, SHMW side slit, SHMP split): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.310-311; S2, p.2409, the coarse pitch of the
set screw threads. Code: <type><D>-<H>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI compact shaft supports"


def _load(name, key="key"):
    return {str(r[key]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
NOT_PRINTED = _load("not-printed-types.csv")
THREADS = _load("threads.csv")
TABLES = {("set-screw", "standard"): _load("set-screw-sizes.csv", "D"), ("set-screw", "wide"): _load("set-screw-wide-sizes.csv", "D"),
          ("slit", "standard"): _load("slit-sizes.csv", "D"), ("split", "standard"): _load("split-sizes.csv", "D"),
          ("split", "dowel"): _load("split-sizes.csv", "D"), ("split", "wide"): _load("split-wide-sizes.csv", "D")}
PAGES = {"set-screw": "(2019 US catalog p.310)", "slit": "(2019 US catalog p.310)", "split": "(2019 US catalog p.311)"}
PAGE_NUMBER = {"set-screw": 310, "slit": 310, "split": 311}

# SolidCraft takes one separator between the type and D, and ignores case; the other hyphen is part of the code.
TYPE = re.compile(rf"^({'|'.join(sorted([*TYPES, *NOT_PRINTED], key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]+)-([0-9][0-9.]*)$")
HEIGHT = re.compile(r"^([1-9][0-9]*)(?:\.0)?$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass(frozen=True)
class Support:
    code: str
    part_type: str
    shape: str              # set-screw, slit or split
    series: str             # standard, dowel or wide
    size: str
    height: float
    spec: dict              # the printed row of this D
    kind: dict              # the printed row of this type

    @property
    def row(self):
        """The recipe's configuration row."""
        return {"standard": "", "dowel": "K", "wide": "W"}[self.series] + self.size

    @property
    def dowel(self): return self.series == "dowel"


def printed(text):
    return [] if text in ("", None) else str(text).split("|")


def table(typ):
    return TABLES[TYPES[typ]["shape"], TYPES[typ]["series"]]


def sizes(typ):
    """The D printed for a type: the split table prints no dowel hole for D 6."""
    if TYPES[typ]["series"] == "dowel":
        return [d for d, row in table(typ).items() if row["Q"] is not None]
    return list(table(typ))


def heights(typ, size):
    """The listed H; those in parentheses are not for the dowel hole types."""
    row = table(typ)[size]
    listed = printed(row["heights"])
    if TYPES[typ]["series"] == "dowel":
        return [h for h in listed if h not in printed(row["heights_no_dowel"])]
    return listed


def plain(text):
    """25.0 as 25; any other text as it is."""
    m = HEIGHT.match(text)
    return m[1] if m else text


def page_of(typ):
    return PAGES[TYPES[typ]["shape"]]


def size_problem(typ, size, height, name):
    text = f"{name}: D {size} mm is not listed for {typ} {page_of(typ)}; listed: {', '.join(sizes(typ))}"
    if TYPES[typ]["series"] != "dowel" or size not in table(typ):
        return text
    base = typ[:-1]
    if plain(height) not in heights(base, size):
        return text
    return f"{text}; without dowel hole order {base}{size}-{plain(height)}"


def listed_problem(typ, size, height, name):
    listed = heights(typ, size)
    if height in listed:
        return ""
    if TYPES[typ]["series"] == "dowel" and plain(height) in printed(table(typ)[size]["heights_no_dowel"]):
        return (f"{name}: H {height} mm is printed in parentheses, for the types without dowel hole only {page_of(typ)}"
                f"; order {typ[:-1]}{size}-{plain(height)}")
    text = f"{name}: H {height} mm is not listed for {typ}{size} {page_of(typ)}; listed: {', '.join(listed)}"
    return text + (f"; order {typ}{size}-{plain(height)}" if plain(height) in listed else "")


def problem(typ, size, height):
    """Why the catalog does not offer the code, or "" when it does. The design's generator.rhai gives the same words."""
    name = f"{typ}{size}-{height}"
    if size not in sizes(typ):
        return size_problem(typ, size, height, name)
    return listed_problem(typ, size, height, name)


def known_type(typ, rest):
    """SHMPB with K8-20 is SHMPBK, which the page prints, or a type it does not print."""
    more = re.match(r"[A-Z]*", rest)[0]
    longer = typ if typ in NOT_PRINTED else typ + more
    if longer in NOT_PRINTED:
        row = NOT_PRINTED[longer]
        raise ValueError(f"{longer} is not a printed type: {row['reason']}; nearest: {row['nearest']} (2019 US catalog p.{PAGE_NUMBER[row['shape']]})")
    if more:
        raise NotPrinted(f"`{typ}{rest}` is not a {NAME} ordering code")


def parse(code: str, **opts) -> Support:
    if opts:
        raise ValueError("MISUMI compact shaft supports have no order options")
    text = code.strip().upper()
    m = TYPE.match(text) if text.isascii() else None
    if not m:
        raise NotPrinted(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m.groups()
    known_type(typ, rest)

    def read_code(whole):
        parts = REST.match(whole[len(typ):])
        if not parts:
            size = sizes(typ)[0]
            raise NotPrinted(f"{whole}: expected a code like {typ}{size}-{heights(typ, size)[0]}: type, D, then - and H as printed {page_of(typ)}")
        return _support(typ, parts[1], parts[2])

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _support(typ, size, height):
    if message := problem(typ, size, height):
        raise ValueError(message)
    kind = TYPES[typ]
    return Support(code=f"{typ}{size}-{height}", part_type=typ, shape=kind["shape"], series=kind["series"], size=size, height=float(height),
                   spec=table(typ)[size], kind=kind)
