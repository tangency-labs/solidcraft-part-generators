"""MISUMI shafts for tension, push and pull type: ordering-code parser and catalog dimensions.

Source (every printed number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.896, "Shaft for Tension -
Push Type / Pull Type". Codes: <type><D>-<L>-F<F> (push, SFMRPS20-250-F30) and <type><D>-<L>-F<F>-T<T> (pull, SFMRPL12-300-F15-T7).
Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the same codes with the same words.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as parse_hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = ("sfmrps-push", "sfmrps-pull")
SIZES = {r["key"]: r for r in read_csv(DATA / "sizes.csv")}
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
CHAMFER = float({r["key"]: r for r in read_csv(DATA / "rules.csv")}["chamfer"]["value"])
# Tap drills, appearance only: the nominal diameter minus the coarse pitch, as a drill size. M2.6 gets no thread feature.
TAP_DRILL = {2.6: 2.1, 4: 3.3, 5: 4.2, 6: 5.0, 8: 6.8, 10: 8.5, 12: 10.2}
ALTERATIONS = ("FC", "WFC", "SC", "TA", "TB")          # printed, change the shape, not drawn
PAGE = " (2019 US catalog pp.896-897)"
DIGITS = "0123456789"


class Unread(ValueError):
    """The code is not written as the catalog prints it."""


@dataclass
class Shaft:
    code: str
    part_type: str
    design: str
    no: str
    D: float
    W: float                   # across the two flats at each end
    L: float                   # round length between the flats
    F: float                   # length of the flats, end face to step
    T: float | None            # end face to the axis of the tapped hole; None for push
    M: float | None            # tapped through hole at each end; None for push
    D_upper: float
    D_lower: float
    material: str
    surface: str
    page: str
    source: str

    @property
    def total(self):           # (Y)
        return self.L + 2 * self.F


def parse(code: str, **opts) -> Shaft:
    if opts:
        raise ValueError("MISUMI shafts for tension have no order options")
    return parse_hyphen(code, _read, Unread)


def _digits(text):
    return bool(text) and all(c in DIGITS for c in text)


def _whole(text):
    return _digits(text) and not (len(text) > 1 and text[0] == "0")


def _number(text):
    parts = text.split(".")
    return len(parts) < 3 and all(_digits(p) for p in parts)


def _lettered(text, letter):
    return text.startswith(letter) and _number(text[len(letter):])


def _split(text):
    """(type, rest): the letters, then everything from the first digit."""
    for i, c in enumerate(text):
        if c in DIGITS:
            return text[:i], text[i:]
    return text, ""


def _tenths(text):
    """250.5 is 2505."""
    whole, _, part = text.partition(".")
    return int(whole) * 10 + int(part or 0)


def _shown(count):
    return f"{count // 10}.{count % 10}" if count % 10 else str(count // 10)


def _taken(rest, pull):
    """The fields of a code behind its type; None when it is not written as the page prints it."""
    parts = rest.split("-")
    if not _whole(parts[0]) or len(parts) < 3:
        return None
    if not (_number(parts[1]) and _lettered(parts[2], "F")):
        return None
    got = {"no": parts[0], "L": parts[1], "F": parts[2][1:], "T": ""}
    left = parts[3:]
    if left and _lettered(left[0], "T"):
        got["T"], left = left[0][1:], left[1:]
    if pull and not got["T"]:
        return None
    got["options"] = left
    return got


def _check_row(typ, kind, no):
    if no not in SIZES:
        raise ValueError(f"{typ}{no}: D {no} is not listed for {typ}; the page lists 6, 8, 10, 12, 15, 20, 25, 30 and 35{PAGE}")
    least = kind["d_least"]
    if int(no) < int(least):
        raise ValueError(f"{typ}{no}: D {no} is not available for {typ}, which starts at D {least}{PAGE}")
    return SIZES[no]


def _check_length(text, typ, row, letter, value):
    whole, dot, part = value.partition(".")
    if not _whole(whole):
        raise ValueError(f"{text}: {letter} is written without a leading zero{PAGE}")
    if len(part) > 1:
        raise ValueError(f"{text}: {letter} takes 0.1 mm steps{PAGE}")
    if part == "0":
        raise ValueError(f"{text}: {letter} is written without a trailing zero{PAGE}")
    low, high = row[letter.lower() + "_min"], row[letter.lower() + "_max"]
    if len(value) > 9 or not _tenths(low) <= _tenths(value) <= _tenths(high):
        raise ValueError(f"{text}: {letter} must be {low} to {high} for {typ}{row['key']}{PAGE}")


def _check_options(text, typ, options):
    for option in options:
        for printed in ALTERATIONS:
            if option.startswith(printed):
                raise ValueError(f"{text}: the alteration {printed} is printed but not modeled{PAGE}")
        raise Unread(f"{text}: {option} is not an alteration of {typ}; the page lists FC, WFC, SC, TA and TB{PAGE}")


def _read(code: str) -> Shaft:
    text = code.strip().upper()
    typ, rest = _split(text)
    kind = TYPES.get(typ)
    if kind is None or not rest:
        raise ValueError(f"`{text}` is not a MISUMI shaft for tension ordering code")
    pull = kind["design"] == "sfmrps-pull"
    got = _taken(rest, pull)
    if got is None:
        raise Unread(f"{typ} is ordered as {typ}<D>-<L>-F<F>{'-T<T>' if pull else ''}{PAGE}")
    no = got["no"]
    row = _check_row(typ, kind, no)
    for letter in ("L", "F"):
        _check_length(text, typ, row, letter, got[letter])
    total = _tenths(got["L"]) + 2 * _tenths(got["F"])
    if total > _tenths(row["y_max"]):
        raise ValueError(f"{text}: L + 2F is {_shown(total)}; (Y) is at most {row['y_max']} for D {no}{PAGE}")
    name = f"{typ}{no}-{got['L']}-F{got['F']}"
    if pull:
        _check_length(text, typ, row, "T", got["T"])
        name += f"-T{got['T']}"
    elif got["T"]:
        raise ValueError(f"{text}: the push types have no tapped holes and take no T{PAGE}; did you mean {name}?")
    _check_options(text, typ, got["options"])
    return Shaft(code=name, part_type=typ, design=kind["design"], no=no, D=float(row["D"]), W=float(row["W"]), L=float(got["L"]),
                 F=float(got["F"]), T=float(got["T"]) if pull else None, M=float(row["M"]) if pull else None, D_upper=float(row["D_upper"]),
                 D_lower=float(row["D_lower"]), material=kind["material"], surface=kind["surface"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SFMRPS20-250-F30", "SFMRPL12-300-F15-T7"]:
        print(parse(c))
