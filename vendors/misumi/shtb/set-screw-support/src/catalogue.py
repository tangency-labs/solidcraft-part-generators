"""MISUMI T-shaped machined shaft supports with set screw (SHTB, SHTM, SHTS, SHTA): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.306 (standard and wide type); S2, p.2409,
the coarse pitch of the threads. Code: <type><D>-<H>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI T-shaped set screw shaft supports"
PAGE = "(2019 US catalog p.306)"


def _load(name, key="key"):
    return {str(r[key]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
NOT_PRINTED = _load("not-printed-types.csv")
STANDARD = _load("standard-sizes.csv", "D")
WIDE = _load("wide-sizes.csv", "D")
THREADS = _load("threads.csv")

# SolidCraft takes one separator between the type and D, and ignores case; the other hyphen is part of the code.
TYPE = re.compile(rf"^({'|'.join(sorted([*TYPES, *NOT_PRINTED], key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]+)-([0-9][0-9.]*)$")
HEIGHT = re.compile(r"^([1-9][0-9]*)(?:\.([0-9]))?$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass(frozen=True)
class Support:
    code: str
    part_type: str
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
    @property
    def screws(self): return self.spec["screws"] if self.series == "wide" else 1
    @property
    def holes(self): return self.spec["holes"] if self.series == "wide" else 2


def printed(text):
    return [] if text in ("", None) else str(text).split("|")


def sizes(typ):
    """The D printed for a type."""
    if TYPES[typ]["series"] == "wide":
        return list(WIDE)
    if TYPES[typ]["series"] == "dowel":
        return [d for d in STANDARD if 8 <= int(d) <= 40]
    return list(STANDARD)


def heights(typ, size):
    """The listed H of a type with listed heights; those in parentheses are not for the dowel hole types."""
    series = TYPES[typ]["series"]
    if series == "wide":
        return printed(WIDE[size]["heights"])
    row = STANDARD[size]
    listed = printed(row["heights"])
    if series == "dowel":
        return [h for h in listed if h not in printed(row["heights_no_dowel"])]
    return listed


def tenths(text):
    """27.5 as 275; None when it is not a height in 0.1 mm steps."""
    m = HEIGHT.match(text)
    return 10 * int(m[1]) + int(m[2] or 0) if m else None


def plain(value):
    return str(value // 10) + (f".{value % 10}" if value % 10 else "")


def span(size):
    return STANDARD[size]["h_min"], STANDARD[size]["h_max"]


def in_span(size, value):
    low, high = span(size)
    return 10 * low <= value <= 10 * high


def near(typ, size, height):
    """The code that gives this height, as the end of a refusal, or nothing."""
    value = tenths(height)
    if value is None:
        return ""
    text = plain(value)
    series = TYPES[typ]["series"]
    if TYPES[typ]["mode"] == "configurable":
        base = typ[:-1]
        return f"; order {base}{size}-{text}" if text in heights(base, size) else ""
    if text in heights(typ, size):
        return f"; order {typ}{size}-{text}"
    if series == "standard" and in_span(size, value):
        return f"; order {typ}H{size}-{text}"
    return ""


def size_problem(typ, size, height, name):
    text = f"{name}: D {size} mm is not listed for {typ} {PAGE}; listed: {', '.join(sizes(typ))}"
    if TYPES[typ]["series"] != "dowel" or size not in STANDARD:
        return text
    base = typ[:-1]
    value = tenths(height)
    if value is None or plain(value) not in heights(base, size):
        return text
    return f"{text}; without dowel hole order {base}{size}-{plain(value)}"


def configurable_problem(typ, size, height, name):
    value = tenths(height)
    if value is None:
        return f"{name}: H {height} is not a height in 0.1 mm steps, such as 25 or 25.6 {PAGE}"
    if in_span(size, value):
        return ""
    low, high = span(size)
    return f"{name}: H must be from {low} to {high} mm for {typ}{size} {PAGE}" + near(typ, size, height)


def listed_problem(typ, size, height, name):
    listed = heights(typ, size)
    if height in listed:
        return ""
    if TYPES[typ]["series"] == "dowel" and height in printed(STANDARD[size]["heights_no_dowel"]):
        return f"{name}: H {height} mm is printed in parentheses, for the types without dowel hole only {PAGE}; order {typ[:-1]}{size}-{height}"
    if not listed:
        low, high = span(size)
        text = f"{name}: no selectable H is printed for D {size}; {typ}H{size} takes {low} to {high} mm {PAGE}"
    else:
        text = f"{name}: H {height} mm is not listed for {typ}{size} {PAGE}; listed: {', '.join(listed)}"
    return text + near(typ, size, height)


def problem(typ, size, height):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"{typ}{size}-{height}"
    if size not in sizes(typ):
        return size_problem(typ, size, height, name)
    if TYPES[typ]["mode"] == "configurable":
        return configurable_problem(typ, size, height, name)
    return listed_problem(typ, size, height, name)


def known_type(typ, rest):
    """SHTB with K8-20 is SHTBK, which the page prints, or a type it does not print; SHTBT and the like are not read here."""
    more = re.match(r"[^0-9]*", rest)[0]
    longer = typ if typ in NOT_PRINTED else typ + more
    if longer in NOT_PRINTED:
        row = NOT_PRINTED[longer]
        raise ValueError(f"{longer} is not a printed type: {row['reason']}; nearest: {row['nearest']} (2019 US catalog p.{row['page']})")
    if more:
        raise NotPrinted(f"`{typ}{rest}` is not a {NAME} ordering code")


def parse(code: str, **opts) -> Support:
    if opts:
        raise ValueError("MISUMI T-shaped set screw shaft supports have no order options")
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
            raise NotPrinted(f"{whole}: expected a code like {typ}{size}-{span_sample(typ, size)}: type, D, then - and H as printed {PAGE}")
        return _support(typ, parts[1], parts[2])

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def span_sample(typ, size):
    return str(WIDE[size]["heights"]).split("|")[0] if TYPES[typ]["series"] == "wide" else str(heights(typ.removesuffix("H"), size)[0])


def _support(typ, size, height):
    if message := problem(typ, size, height):
        raise ValueError(message)
    kind = TYPES[typ]
    value = tenths(height)
    table = WIDE if kind["series"] == "wide" else STANDARD
    return Support(code=f"{typ}{size}-{plain(value)}", part_type=typ, series=kind["series"], size=size, height=value / 10,
                   spec=table[size], kind=kind)
