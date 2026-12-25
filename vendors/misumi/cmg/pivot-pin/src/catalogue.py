"""MISUMI precision pivot pins, cotter pin: ordering-code parser and catalog dimensions.

Source (every printed number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.938, "Precision Pivot Pins -
Cotter Pin". Codes: <type><D>-<L>, for example CMG8-30, and for the types with configurable L <type><D>-<L>[-NC<N>], for
example CLGN15-120.3-NC3. Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the same codes with the same words.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as parse_hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = ("cmg-pin",)
SIZES = {r["key"]: r for r in read_csv(DATA / "sizes.csv")}
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
PAGE = " (2019 US catalog p.938)"
DIGITS = "0123456789"


class Unread(ValueError):
    """The code is not written as the catalog prints it."""


@dataclass
class Pin:
    code: str
    part_type: str
    design: str
    no: str
    D: float
    L: float                   # between the near walls of the two holes
    N: float                   # end face to the axis of the hole; NC when ordered
    d: float                   # the two cross holes
    D_upper: float
    D_lower: float
    material: str
    surface: str
    page: str
    source: str

    @property
    def total(self):           # L1 = L + 2N + d
        return self.L + 2 * self.N + self.d


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI precision pivot pins have no order options")
    return parse_hyphen(code, _read, Unread)


def _digits(text):
    return bool(text) and all(c in DIGITS for c in text)


def _whole(text):
    return _digits(text) and not (len(text) > 1 and text[0] == "0")


def _number(text):
    parts = text.split(".")
    return len(parts) < 3 and all(_digits(p) for p in parts)


def _split(text):
    """(type, rest): the letters, then everything from the first digit."""
    for i, c in enumerate(text):
        if c in DIGITS:
            return text[:i], text[i:]
    return text, ""


def _tenths(text):
    """120.3 is 1203."""
    whole, _, part = text.partition(".")
    return int(whole) * 10 + int(part or 0)


def _joined(names, last):
    return last.join(filter(None, [", ".join(names[:-1]), names[-1]]))


def _taken(rest):
    """(D, L, options) behind the type; None when the code is not written as the page prints it."""
    parts = rest.split("-")
    if not _whole(parts[0]) or len(parts) < 2 or not _number(parts[1]):
        return None
    return parts[0], parts[1], parts[2:]


def _check_row(typ, kind, no):
    listed = [k for k, r in SIZES.items() if kind["length"] == "configurable" or r["pick"] != "-"]
    if no not in listed:
        raise ValueError(f"{typ}{no}: D {no} is not listed for {typ}; the page lists {_joined(listed, ' and ')}{PAGE}")
    return SIZES[no]


def _check_range(start, value, low, high, name):
    """0.1 mm steps, written the short way, in the printed range."""
    whole, _, part = value.partition(".")
    if not _whole(whole):
        raise ValueError(f"{start} is written without a leading zero{PAGE}")
    if len(part) > 1:
        raise ValueError(f"{start} takes 0.1 mm steps{PAGE}")
    if part == "0":
        raise ValueError(f"{start} is written without a trailing zero{PAGE}")
    if len(value) > 9 or not _tenths(low) <= _tenths(value) <= _tenths(high):
        raise ValueError(f"{start} must be {low} to {high} for {name}{PAGE}")


def _check_length(text, typ, kind, row, value):
    no = row["key"]
    if kind["length"] == "configurable":
        return _check_range(f"{text}: L", value, row["l_min"], row["l_max"], typ + no)
    listed = row["pick"].split(" ")
    if value not in listed:
        raise ValueError(f"{text}: L must be {_joined(listed, ' or ')} for {typ}{no}{PAGE}")
    if typ == "CMG" and row["starred"] == value:
        raise ValueError(f"{text}: the page marks L {value} as not available for CMG{no}; CMGH{no}-{value} and SCMG{no}-{value} are offered{PAGE}")


def _check_options(text, typ, kind, row, options):
    """The N of the row, or the NC of the code."""
    place = None
    for option in options:
        if not (option.startswith("NC") and _number(option[2:])):
            raise Unread(f"{text}: {option} is not an alteration of {typ}; the page lists NC{PAGE}")
        if kind["length"] != "configurable":
            raise ValueError(f"{text}: NC is for the types with configurable L, not for {typ}{PAGE}")
        if place is not None:
            raise ValueError(f"{text}: duplicate NC{PAGE}")
        place = option[2:]
        listed = row["nc"].split(" ")
        if place not in listed:
            raise ValueError(f"{text}: NC must be {_joined(listed, ' or ')} for D {row['key']}{PAGE}")
    return place


def _read(code: str) -> Pin:
    text = code.strip().upper()
    typ, rest = _split(text)
    kind = TYPES.get(typ)
    if kind is None or not rest:
        raise ValueError(f"`{text}` is not a MISUMI precision pivot pin (cotter pin) ordering code")
    got = _taken(rest)
    if got is None:
        raise Unread(f"{typ} is ordered as {typ}<D>-<L>{'[-NC<N>]' if kind['length'] == 'configurable' else ''}{PAGE}")
    no, length, options = got
    row = _check_row(typ, kind, no)
    _check_length(text, typ, kind, row, length)
    place = _check_options(text, typ, kind, row, options)
    number = f"{typ}{no}-{length}" + (f"-NC{place}" if place else "")
    own = {"d": float(row["d"])}
    return Pin(code=number, part_type=typ, design=DESIGNS[0], no=no, D=float(row["D"]), L=float(length), N=float(place or row["N"]), **own,
               D_upper=float(row["D_upper"]), D_lower=float(row["D_lower"]), material=kind["material"], surface=kind["surface"],
               page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["CMG8-30", "CLGN15-120.3", "CLGN15-120.3-NC3"]:
        print(parse(c))
