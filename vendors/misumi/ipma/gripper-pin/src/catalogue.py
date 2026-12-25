"""MISUMI locating pins for grippers, stepped (IPMA), counterbored (IPZA) and tapped (IPTA): ordering codes and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1634, upper half.
Codes: <IPMA><D>-P<P>-L<L>-B<B>, <IPZA><No.>-D<D>-L<L>, <IPTA><M>-D<D>-L<L>. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"


def _load(name):
    return {r["key"]: {k: num(v) if k != "key" else v for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {"stepped": _load("stepped.csv"), "counterbored": _load("counterbored.csv"), "tapped": _load("tapped.csv")}
DRILLS = _load("tap-drills.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
LETTERS = {"stepped": "PLB", "counterbored": "DL", "tapped": "DL"}
NUMBERED = {"stepped": "D", "counterbored": "No.", "tapped": "M"}      # what the number behind the type is
PAGE = "1634"
# SolidCraft takes one separator between the type and the rest, and ignores case; the other hyphens are part of the code.
CODE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,39}})$", re.I)


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


def units(text, places):
    """12.5 with 2 places is 1250; None when it is not a number with that many decimals at most."""
    m = re.fullmatch(r"(0|[1-9][0-9]{0,3})(?:\.([0-9]+))?", text)
    if not m or len(m[2] or "") > places:
        return None
    return int(m[1] + (m[2] or "").ljust(places, "0"))


def written(value, places):
    """1250 with 2 places is 12.50."""
    if not places:
        return str(value)
    text = str(value).rjust(places + 1, "0")
    return f"{text[:-places]}.{text[-places:]}"


def scaled(value, places):
    """A printed number of data/ in the same whole units."""
    return round(value * 10 ** places)


def said(code, why, page):
    return f"{code}: {why} (2019 US catalog p.{page})"


def outside(letter, text, of, low, high, places, step):
    return f"{letter} {text} is not offered{of}: {written(low, places)} to {written(high, places)} in {step} mm steps"


def within(value, low, high):
    return value is not None and low <= value <= high


@dataclass
class Pin:
    code: str
    part_type: str
    shape: str            # stepped, counterbored or tapped
    size: str             # configuration row: D, No. or M as printed
    outer: float          # P of the stepped pins, D of the others
    length: float         # L; without the head for the stepped pins
    shank_d: int = 0      # stepped: D
    head_b: float = 0     # stepped: B
    hole: float = 0       # counterbored: d1
    counterbore: float = 0    # d2
    depth: float = 0      # H
    thread: str = ""      # tapped: M3, M4 or M5
    thread_l: float = 0   # Mx2, or L when that is shorter
    tap_drill: float = 0
    material: str = ""
    surface: str = ""
    page: str = PAGE
    source: str = "S1"


def whole(typ, rest):
    return typ + rest


def unprinted(code):
    return said(code, "not written as the catalog prints it, such as IPMA8-P13.0-L9.0-B1.5, IPZA4-D17.0-L7.0 or IPTA4-D17.0-L7.0", PAGE)


def read_rest(typ, rest):
    """[size, P, L, B] or [size, D, L] as written, None when the code has another shape."""
    size, *parts = rest.split("-")
    letters = LETTERS[TYPES[typ]["shape"]]
    if not re.fullmatch(r"[0-9][0-9.]*", size) or len(parts) != len(letters):
        return None
    found = [re.fullmatch(letter + r"([0-9][0-9.]*)", part) for letter, part in zip(letters, parts)]
    return [size, *[m[1] for m in found]] if all(found) else None


def problem(typ, rest, read):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    code, shape = whole(typ, rest), TYPES[typ]["shape"]
    row, name = SIZES[shape].get(read[0]), f"{NUMBERED[shape]} {read[0]}"
    if row is None:
        return said(code, f"{name} is not listed for {typ}; listed: {', '.join(SIZES[shape])}", PAGE)
    for letter, text in zip(LETTERS[shape], read[1:]):
        low, high = scaled(row[letter + "_min"], 1), scaled(row[letter + "_max"], 1)
        if not within(units(text, 1), low, high):
            return said(code, outside(letter, text, f" for {name}", low, high, 1, "0.1"), PAGE)
    return ""


def _pin(typ, read):
    kind = TYPES[typ]
    shape, row = kind["shape"], SIZES[kind["shape"]][read[0]]
    values = [units(text, 1) for text in read[1:]]
    number = typ + read[0] + "".join(f"-{letter}{written(v, 1)}" for letter, v in zip(LETTERS[shape], values))
    more = {}
    if shape == "stepped":
        more = dict(shank_d=row["D"], head_b=values[2] / 10)
    elif shape == "counterbored":
        more = dict(hole=row["d1"], counterbore=row["d2"], depth=row["H"])
    else:
        more = dict(thread=f"M{row['M']}", thread_l=min(DRAWING["tap_factor"] * row["M"], values[1] / 10), tap_drill=DRILLS[read[0]]["drill"])
    return Pin(code=number, part_type=typ, shape=shape, size=read[0], outer=values[0] / 10, length=values[1] / 10, material=kind["material"],
               surface=kind["surface"], **more)


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI locating pins for grippers have no order options")
    text = code.strip()
    if not (m := CODE.match(text)):
        raise NotPrinted(unprinted(text.upper()))
    typ, rest = m[1].upper(), m[2].upper()
    lead = whole(typ, "")

    def read_code(given):
        """`given` starts with the type, which is known, so a hyphen inside it never makes another type."""
        inner = given[len(lead):] if given.startswith(lead) else ""
        read = read_rest(typ, inner)
        if read is None:
            raise NotPrinted(unprinted(given))
        if message := problem(typ, inner, read):
            raise ValueError(message)
        return _pin(typ, read)

    return hyphen.parse(whole(typ, rest), read_code, NotPrinted)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["IPMA8-P13.0-L9.0-B1.5", "IPZA4-D17.0-L7.0", "IPTA4-D17.0-L7.0"]:
        print(parse(c))
