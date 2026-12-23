"""MISUMI TBN (rubber) and TUN (polyurethane) MXL, XL, L and H endless timing belts: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1434 (drawing, profile
table, MXL lengths) and p.1435 (XL, L and H lengths, part number example). A code is offered where the page prints a dot for that
belt number and width. Code: TBN<belt number>-<width code>, for example TBN210MXL-025. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI TBN / TUN timing belt"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


BELTS = _load("belts.csv")
TYPES = _load("types.csv")
UNCLEAR = _load("unclear.csv")
TAKEN = _load("taken.csv")               # lengths taken as teeth x pitch where the table prints another
WIDTHS = {r["code"]: r for r in _load("widths.csv").values()}

START = re.compile(r"^(TBN|TUN)[ \-_/.]?(.*)$", re.I)
REST = re.compile(r"^([1-9][0-9]{1,3})(MXL|XL|L|H)-([0-9]{2,4})$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Belt:
    code: str
    maker: str
    family: str
    belt: str
    width_code: str
    width: float
    length: float
    teeth: int
    pitch: float
    H: float
    material: str
    page: str
    source: str = "S1"
    printed: float = 0.0              # the length the table prints


def page_of(family):
    return "1434" if family == "MXL" else "1435"


def widths_of(row, maker):
    value = row[maker.lower()]
    return [] if value == "none" else value.split("|")


def offered(maker, number, family, width):
    key = f"{number}{family}"
    return (key in BELTS and width in widths_of(BELTS[key], maker) and f"{maker}{key}-{width}" not in UNCLEAR
            and f"{maker}-{family}-{width}" not in UNCLEAR)


def numbers(maker, family, width):
    """The belt numbers offered in this width, rising."""
    return sorted(int(r["belt_no"]) for r in BELTS.values() if r["family"] == family and offered(maker, int(r["belt_no"]), family, width))


def nearest(maker, number, family, width):
    """The offered codes of this width with the closest belt numbers below and above."""
    listed = numbers(maker, family, width)
    near = [n for n in listed if n < number][-1:] + [n for n in listed if n > number][:1]
    found = [f"{maker}{n}{family}-{width}" for n in near]
    return "; nearest offered: " + ", ".join(found) if found else ""


def problem(maker, rest):
    """Why the catalog does not offer the code, or "" when it does. The design's generator.rhai gives the same words. None means
    the text is not written as a code."""
    got = REST.match(rest)
    if not got:
        return None
    number, family, width = got.groups()
    name, belt = maker + rest, number + family
    page = f"(2019 US catalog p.{page_of(family)})"
    kind = f"{maker}-{family}"
    if kind not in TYPES:
        return f"{name}: polyurethane (TUN) is not offered for H belts, only rubber (TBN) {page}"
    listed = TYPES[kind]["widths"].split("|")
    if width not in listed:
        return f"{name}: {maker} {family} has no width {width} {page}; listed: {', '.join(listed)}"
    if f"{kind}-{width}" in UNCLEAR:
        return f"{name} is left out: {UNCLEAR[f'{kind}-{width}']['reason']} {page}"
    if belt not in BELTS:
        return f"{name}: {belt} is not a listed belt number {page}" + nearest(maker, int(number), family, width)
    if name in UNCLEAR:
        return f"{name} is left out: {UNCLEAR[name]['reason']} {page}"
    printed = widths_of(BELTS[belt], maker)
    if width not in printed:
        have = ", ".join(printed) if printed else "none"
        return (f"{name}: no dot is printed for {maker} {belt} in width {width} {page}; widths printed for it: {have}"
                + nearest(maker, int(number), family, width))
    return ""


def parse(code: str, **opts) -> Belt:
    if opts:
        raise ValueError(f"{NAME}s have no order options")
    if not (match := START.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    maker, rest = match[1].upper(), match[2].upper()

    def read_code(whole):
        message = problem(maker, whole[len(maker):]) if whole.startswith(maker) else None
        if message is None:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        if message:
            raise ValueError(message)
        return _belt(maker, whole[len(maker):])

    try:
        return read_code(maker + rest)
    except NotPrinted:
        # runtime.hyphen never suggests a number with a leading zero; every width code here has one
        written = maker + rest
        codes = []
        for at in range(len(maker) + 1, len(written)):
            candidate = written[:at] + "-" + written[at:]
            if "-" not in (written[at - 1], written[at]) and problem(maker, candidate[len(maker):]) == "":
                codes.append(candidate)
        if not codes:
            raise
        raise NotPrinted(hyphen.message(written, codes)) from None


def _belt(maker, rest):
    number, family, width = REST.match(rest).groups()
    row, kind = BELTS[number + family], TYPES[f"{maker}-{family}"]
    return Belt(code=maker + rest, maker=maker, family=family, belt=number + family, width_code=width,
                width=float(WIDTHS[width]["width_mm"]), length=float(TAKEN.get(number + family, row)["length"]), teeth=int(row["teeth"]),
                pitch=float(kind["pitch"]), H=float(kind["H"]), material=kind["material"], page=row["page"], source=row["source"], printed=float(row["length"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["TBN210MXL-025", "TUN210L-050"]:
        print(parse(c))
