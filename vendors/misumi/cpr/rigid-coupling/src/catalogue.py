"""MISUMI rigid couplings CPR, CPRS (set screw) and CPRC, CPRSC (clamping): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1125, the right page of the PDF
2019_US_1124.pdf (p.1124, the left page, is the slit coupling family, which is not this generator). Public catalog pages only; no MISUMI CAD.
Code: <type><D>-<d1>-<d2>, for example CPRC25-8-10.

Letters, as the drawings show them. L is the overall length along the shaft and D the outer diameter. d1 is the bore of the left end of the
side view and d2 of the right end, with d1 at most d2. F runs from each end face to the screw axis. A, on the clamping types, runs from the
shaft axis to the clamp screw axis in the end view; t is the width of the cut across the middle. M is the coarse thread of the screws.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI rigid coupling"
PAGE = "(2019 US catalog p.1125)"


def _load(name, key="D"):
    return {r[key]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv", "key")
SIZES = {"set-screw": _load("set_screw_sizes.csv"), "clamp": _load("clamp_sizes.csv")}
SCALED = {"set-screw": _load("set_screw_scaled.csv"), "clamp": _load("clamp_scaled.csv")}
FIGURE = {k: float(r["value"]) for k, r in _load("figure.csv", "key").items()}


def sizes_of(typ):
    return TYPES[typ]["sizes"].split("|")


def bores(design, size):
    """The listed bores of a size, as printed."""
    return [v for k, v in SIZES[design][size].items() if re.fullmatch(r"b[0-9]+", k) and v]


@dataclass
class Coupling:
    code: str
    type: str
    design: str
    size: str
    d1: int
    d2: int
    D: float
    L: float
    F: float
    M: str
    A: float = 0         # clamping types only
    t: float = 0         # clamping types only
    source: str = "S1"
    page: str = "1125"

    @property
    def thread(self):
        return float(self.M[1:])


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


CODE = re.compile(r"(CPRSC|CPRS|CPRC|CPR)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,39})", re.I | re.A)
FIELD = re.compile(r"[0-9]{1,2}(?:\.[0-9]{1,2})?")


def _bore(typ, size, letter, field, number):
    listed = bores(TYPES[typ]["design"], size)
    if field in listed:
        return int(field)
    short = field.rstrip("0").rstrip(".") if "." in field else field
    short = short.lstrip("0")
    if short in listed:
        raise ValueError(f"{number}: write {letter} as {short}, as printed {PAGE}")
    raise ValueError(f"{number}: bore {letter} {field} mm is not listed for {typ}{size}; listed: {', '.join(listed)} {PAGE}")


def _unlisted_size(typ, size, first, second, number):
    text = f"{number}: D {size} is not listed for {typ}; listed: {', '.join(sizes_of(typ))} {PAGE}"
    other = typ.replace("S", "")
    if other != typ and size in sizes_of(other):
        listed = bores(TYPES[typ]["design"], size)
        text = f"{number}: {typ} is not available for D {size} {PAGE}; listed: {', '.join(sizes_of(typ))}"
        if first in listed and second in listed and int(first) <= int(second):
            text += f"; {other}{size}-{first}-{second} is offered in {TYPES[other]['material']}"
    return text


def parse(code: str, **opts) -> Coupling:
    if opts:
        raise ValueError("MISUMI rigid couplings have no order options")
    text = code.strip().upper()
    if not CODE.fullmatch(text):
        raise NotPrinted(f"`{text}` is not a {NAME} ordering code")
    return hyphen.parse(text, _read, NotPrinted)


def _read(text):
    m = CODE.fullmatch(text)
    if not m:
        raise NotPrinted(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    number = typ + rest
    parts = rest.split("-")
    if len(parts) != 3 or not re.fullmatch(r"[0-9]{2}", parts[0]) or not all(FIELD.fullmatch(p) for p in parts[1:]):
        raise NotPrinted(f"`{number}` is not a {NAME} ordering code; write {typ}<D>-<d1>-<d2>, such as {typ}25-8-10")
    size = parts[0]
    if size not in sizes_of(typ):
        raise ValueError(_unlisted_size(typ, size, parts[1], parts[2], number))
    d1 = _bore(typ, size, "d1", parts[1], number)
    d2 = _bore(typ, size, "d2", parts[2], number)
    if d1 > d2:
        raise ValueError(f"{number}: the smaller bore comes first (d1 ≤ d2): did you mean {typ}{size}-{d2}-{d1}?")
    design = TYPES[typ]["design"]
    row = SIZES[design][size]
    extra = {"A": float(row["A"]), "t": float(row["t"])} if design == "clamp" else {}
    return Coupling(code=f"{typ}{size}-{d1}-{d2}", type=typ, design=design, size=size, d1=d1, d2=d2, D=float(size), L=float(row["L"]),
                    F=float(row["F"]), M=row["M"], **extra)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["CPR25-8-10", "CPRC25-8-10"]:
        print(parse(c))
