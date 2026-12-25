"""MISUMI press-fit height adjusting pins (JPAT, JPAM, JPATF, JPAMF and their material forms): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1639, upper half.
Code: <type><d>-<L> with D fixed by d, or <F type><d>-<L>-<D>. Public catalog page only; no MISUMI CAD.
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
SIZES = _load("sizes.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
PAGE = "1639"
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
    shank_d: int          # d
    shank_l: int          # l
    length: float         # L, the head
    outer: int            # D
    chamfer: float
    grade: str            # tolerance grade of d
    material: str
    surface: str
    page: str = PAGE
    source: str = "S1"


def whole(typ, rest):
    return typ + rest


def unprinted(code):
    return said(code, "not written as the catalog prints it, such as JPAT8-15.00 or, with D, JPATF8-15.00-12", PAGE)


def read_rest(typ, rest):
    """[d, L] or [d, L, D] as written, None when the code has another shape."""
    parts = rest.split("-")
    if len(parts) != (3 if TYPES[typ]["form"] == "configurable" else 2):
        return None
    return parts if all(re.fullmatch(r"[0-9][0-9.]*", p) for p in parts) else None


def head_range(d):
    """D of the configurable types: 5 to 30 mm and d < D < 5d."""
    return max(DRAWING["D_min"], d + 1), min(DRAWING["D_max"], DRAWING["D_factor"] * d - 1)


def problem(typ, rest, read):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    code, size = whole(typ, rest), read[0]
    if size not in SIZES:
        return said(code, f"d {size} is not listed; listed: {', '.join(SIZES)}", PAGE)
    row, of = SIZES[size], f" for d {size}"
    low, high = scaled(row["l_min"], 2), scaled(row["l_max"], 2)
    if not within(units(read[1], 2), low, high):
        return said(code, outside("L", read[1], of, low, high, 2, "0.01"), PAGE)
    if len(read) == 3 and not within(units(read[2], 0), *head_range(int(size))):
        return said(code, outside("D", read[2], of, *head_range(int(size)), 0, "1"), PAGE)
    return ""


def _pin(typ, read):
    row, kind, d = SIZES[read[0]], TYPES[typ], int(read[0])
    length = units(read[1], 2)
    outer = units(read[2], 0) if len(read) == 3 else row["D"]
    number = f"{typ}{d}-{written(length, 2)}" + (f"-{outer}" if len(read) == 3 else "")
    return Pin(code=number, part_type=typ, shank_d=d, shank_l=row["l"], length=length / 100, outer=outer,
               chamfer=DRAWING["chamfer_small" if outer - d == 1 else "chamfer"], grade=kind["grade"], material=kind["material"],
               surface=kind["surface"])


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI press-fit height adjusting pins have no order options")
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
    for c in sys.argv[1:] or ["JPAT8-15.00", "JPATF8-15.00-12"]:
        print(parse(c))
