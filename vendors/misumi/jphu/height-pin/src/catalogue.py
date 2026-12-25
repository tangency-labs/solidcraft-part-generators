"""MISUMI counterbored height adjusting pins (JPHU, JPHUZ and their material forms): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1639, lower half.
Code: <type><No.>-<L> with D fixed by the No., or <Z type><No.>-<L>-<D>. Public catalog page only; no MISUMI CAD.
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
# SolidCraft takes one separator between the type and the No., and ignores case; the No. is a whole number without a leading zero.
CODE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[0-9]))?"
                  r"((?:0|[1-9][0-9]{0,2})(?:-[A-Z0-9][A-Z0-9.\-]{0,39})?)$", re.I)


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
    size: str
    length: float
    outer: int            # D
    hole: float           # d1, through
    counterbore: float    # d2
    depth: int            # H
    chamfer: float        # the largest printed value
    screw: str
    material: str
    surface: str
    page: str = PAGE
    source: str = "S1"


def whole(typ, rest):
    return typ + rest


def unprinted(code):
    return said(code, "not written as the catalog prints it, such as JPHU3-10.00 or, with D, JPHUZ5-10.00-20", PAGE)


def read_rest(typ, rest):
    """[No., L] or [No., L, D] as written, None when the code has another shape."""
    parts = rest.split("-")
    if len(parts) != (3 if TYPES[typ]["form"] == "configurable" else 2):
        return None
    return parts if all(re.fullmatch(r"[0-9][0-9.]*", p) for p in parts) else None


def problem(typ, rest, read):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    code, size = whole(typ, rest), read[0]
    if size not in SIZES:
        return said(code, f"No. {size} is not listed; listed: {', '.join(SIZES)}", PAGE)
    row, of = SIZES[size], f" for No. {size}"
    low, high = scaled(row["l_min"], 2), scaled(row["l_max"], 2)
    if not within(units(read[1], 2), low, high):
        return said(code, outside("L", read[1], of, low, high, 2, "0.01"), PAGE)
    if len(read) == 3 and not within(units(read[2], 0), row["D_min"], row["D_max"]):
        return said(code, outside("D", read[2], of, row["D_min"], row["D_max"], 0, "1"), PAGE)
    return ""


def _pin(typ, read):
    row, kind = SIZES[read[0]], TYPES[typ]
    length = units(read[1], 2)
    outer = units(read[2], 0) if len(read) == 3 else row["D"]
    number = f"{typ}{read[0]}-{written(length, 2)}" + (f"-{outer}" if len(read) == 3 else "")
    return Pin(code=number, part_type=typ, size=read[0], length=length / 100, outer=outer, hole=row["d1"], counterbore=row["d2"],
               depth=row["H"], chamfer=DRAWING["chamfer"], screw=row["screw"], material=kind["material"], surface=kind["surface"])


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI counterbored height adjusting pins have no order options")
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
    for c in sys.argv[1:] or ["JPHU3-10.00", "JPHUZ5-10.00-20"]:
        print(parse(c))
