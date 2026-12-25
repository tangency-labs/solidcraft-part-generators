"""MISUMI tapped height adjusting pins, hex (JPRM), round (JPHUF) and round with wrench flats (JPHUW): ordering codes and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1640.
Codes: <type><B or D>-<L>, with -W<W> for the wrench flats. Public catalog page only; no MISUMI CAD.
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
HEXES = _load("hex.csv")
ROUNDS = _load("round.csv")
FLATS = {k: r for k, r in ROUNDS.items() if r["W_min"]}
DRILLS = _load("tap-drills.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
PAGE = "1640"
SIZES = {"hex": HEXES, "round": ROUNDS, "flats": FLATS}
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
    shape: str            # hex, round or flats
    row: str              # configuration row: B of the hex, F<D> round, W<D> with flats
    outer: int            # B of the hex (across the flats), D of the others
    length: float         # L
    flats: int            # W, 0 without wrench flats
    chamfer: float        # both outer edges of the round body, 0 for the hex
    thread: str
    thread_l: int
    tap_drill: float
    material: str
    surface: str
    page: str = PAGE
    source: str = "S1"


def whole(typ, rest):
    return typ + rest


def unprinted(code):
    return said(code, "not written as the catalog prints it, such as JPRM8-20.00, JPHUF6-20.00 or, with wrench flats, BJPHUW10-17.00-W8", PAGE)


def read_rest(typ, rest):
    """[size, L, W or ""] as written, None when the code has another shape."""
    m = re.fullmatch(r"([0-9][0-9.]*)-([0-9][0-9.]*)(?:-W([0-9][0-9.]*))?", rest)
    if not m or bool(m[3]) != (TYPES[typ]["shape"] == "flats"):
        return None
    return [m[1], m[2], m[3] or ""]


def problem(typ, rest, read):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    code, shape = whole(typ, rest), TYPES[typ]["shape"]
    size, length, width = read
    letter, row = "B" if shape == "hex" else "D", SIZES[shape].get(size)
    if row is None:
        return said(code, f"{letter} {size} is not listed for {typ}; listed: {', '.join(SIZES[shape])}", PAGE)
    of = f" for {letter} {size}"
    low, high = scaled(row["L_min"], 2), scaled(row["L_max"], 2)
    if not within(units(length, 2), low, high):
        return said(code, outside("L", length, of, low, high, 2, "0.01"), PAGE)
    if width and not within(units(width, 0), row["W_min"], row["W_max"]):
        return said(code, outside("W", width, of, row["W_min"], row["W_max"], 0, "1"), PAGE)
    return ""


def _pin(typ, read):
    kind = TYPES[typ]
    shape, row = kind["shape"], SIZES[kind["shape"]][read[0]]
    length, width = units(read[1], 2), units(read[2], 0) if read[2] else 0
    outer = row["B" if shape == "hex" else "D"]
    chamfer = 0 if shape == "hex" else DRAWING["chamfer_small" if width == outer - 1 else "chamfer"]
    return Pin(code=f"{typ}{read[0]}-{written(length, 2)}" + (f"-W{width}" if width else ""), part_type=typ, shape=shape,
               row={"hex": "", "round": "F", "flats": "W"}[shape] + read[0], outer=outer, length=length / 100, flats=width, chamfer=chamfer,
               thread=row["M"], thread_l=row["l"], tap_drill=DRILLS[row["M"]]["drill"], material=kind["material"], surface=kind["surface"])


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI tapped height adjusting pins have no order options")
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
    for c in sys.argv[1:] or ["JPRM8-20.00", "JPHUF6-20.00", "BJPHUW10-17.00-W8"]:
        print(parse(c))
