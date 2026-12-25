"""MISUMI small diameter locating pins, four tip shapes: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1617.
Codes: <type>-D<D>-L<L>, with -E<E> for the tapered types that let E be chosen; the tolerance types have their letter behind the type,
<type><P|Q|R|H>-D<D>-L<L>. -CC is the larger chamfer on the back end. Public catalog page only; no MISUMI CAD.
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
SELECTABLE = {k: dict(r, L=[num(v) for v in str(r["L"]).split("|")]) for k, r in _load("selectable.csv").items()}
RANGES = _load("ranges.csv")
NOSES = _load("noses.csv")
LIMITS = _load("tolerances.csv")
CHAMFERS = {k: r["C"] for k, r in _load("chamfers.csv").items()}
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
PAGE = "1617"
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
    tip: str              # flat, sphere, tapered or taper-r
    row: str              # configuration row: the back chamfer, for taper-r the nose radius
    pin_d: float          # D
    length: float         # L, tip included
    chamfer: float        # back end
    tip_l: float          # E of the tapered tip, the chamfer of the flat one, 0 for the round tips
    tip_d: float          # diameter of the end face, 0 for the round tips
    nose: float           # R of taper-r, D/2 of the sphere, 0 for the others
    grade: str            # tolerance letter, or "fixed"
    material: str
    page: str = PAGE
    source: str = "S1"


def whole(typ, rest):
    """The tolerance letter follows the type without a hyphen."""
    return typ + ("" if TYPES[typ]["group"] == "tolerance" else "-") + rest


def unprinted(code):
    return said(code, "not written as the catalog prints it, such as SPKS-D1-L5, SXST-D1.5-L5.0-E1.0 or, with a tolerance letter, SPPTP-D0.55-L5.0", PAGE)


def read_rest(typ, rest):
    """[tolerance letter or "", D, L, E or "", "CC", "GDC" or ""] as written, None when the code has another shape."""
    kind, parts, letter = TYPES[typ], rest.split("-"), ""
    if kind["group"] == "tolerance":
        letter = parts.pop(0)
        if letter not in ("P", "Q", "R", "H"):
            return None
    letters = "DLE" if kind["tip"] == "tapered" and kind["group"] != "selectable" else "DL"
    if not len(letters) <= len(parts) <= len(letters) + 1 or parts[len(letters):] not in ([], ["CC"], ["GDC"]):
        return None
    found = [re.fullmatch(name + r"([0-9][0-9.]*)", part) for name, part in zip(letters, parts)]
    if not all(found):
        return None
    return [letter, *[m[1] for m in found], *[""] * (3 - len(found)), "".join(parts[len(letters):])]


def plain(value):
    """Tenths of a millimeter as the selectable types write them: 15 is 1.5, 10 is 1."""
    return written(value, 1).removesuffix(".0")


def nose_of(hundredths):
    return next(k for k, r in NOSES.items() if hundredths <= scaled(r["D_max"], 2))


def shortest(kind, hundredths, step):
    """The smallest L in tenths of a millimeter, on the printed step."""
    low = scaled(RANGES[kind["group"]]["L_min"], 1)
    if kind["tip"] == "taper-r":
        rest = (scaled(DRAWING["nose_D"], 2) * hundredths - scaled(DRAWING["nose_R"], 2) * 10 * scaled(NOSES[nose_of(hundredths)]["R"], 1)
                + 10000 * DRAWING["nose_rest"])                # ten-thousandths of a millimeter
        low = max(low, -(-rest // (1000 * step)) * step)
    return low


def problem(typ, rest, read):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    code, kind = whole(typ, rest), TYPES[typ]
    _, d_text, l_text, e_text, alteration = read
    if kind["group"] == "selectable":
        row = SELECTABLE.get(plain(units(d_text, 1) or 0))
        if row is None:
            return said(code, f"D {d_text} is not listed for the L selectable types; listed: {', '.join(SELECTABLE)}", PAGE)
        if units(l_text, 1) not in [scaled(v, 1) for v in row["L"]]:
            return said(code, f"L {l_text} is not listed for D {d_text}; listed: {', '.join(map(str, row['L']))}", PAGE)
        return said(code, f"the alteration {alteration} is not offered for the L selectable types", PAGE) if alteration else ""
    row, places = RANGES[kind["group"]], 2 if kind["group"] == "tolerance" else 1
    d, length, tip = units(d_text, places), units(l_text, 1), units(e_text, 1) if e_text else 0
    low, high = scaled(kind["D_min"], places), scaled(row["D_max"], places)
    if not within(d, low, high):
        return said(code, outside("D", d_text, f" for {typ}", low, high, places, str(row["D_step"])), PAGE)
    hundredths, of, step = d * 10 ** (2 - places), f" for D {d_text}", scaled(row["L_step"], 1)
    low, high = shortest(kind, hundredths, step), scaled(row["L_max"], 1)
    if not within(length, low, high) or length % step:
        return said(code, outside("L", l_text, of, low, high, 1, written(step, 1)), PAGE)
    if e_text:
        step = scaled(row["E_step"], 1)
        low, high = scaled(row["E_min"], 1), min(scaled(row["E_max"], 1), hundredths // 10, length - scaled(DRAWING["E_rest"], 1)) // step * step
        if not within(tip, low, high) or tip % step:
            return said(code, outside("E", e_text, f"{of} and L {l_text}", low, high, 1, written(step, 1)), PAGE)
    if alteration == "GDC":
        return said(code, "the alteration GDC is printed but not modeled; order the pin without it", PAGE)
    if alteration and hundredths < scaled(DRAWING["cc_min"], 2):
        return said(code, "the alteration CC needs D 1.5 or more", PAGE)
    return ""


def _pin(typ, read):
    letter, d_text, l_text, e_text, alteration = read
    kind, length = TYPES[typ], units(l_text, 1)
    places = 2 if kind["group"] == "tolerance" else 1
    d = units(d_text, places) / 10 ** places
    if kind["group"] == "selectable":
        rest = f"D{plain(units(d_text, 1))}-L{plain(length)}"
        tip_l = SELECTABLE[plain(units(d_text, 1))]["E"]
    else:
        rest = (f"{letter}-" if letter else "") + f"D{written(units(d_text, places), places)}-L{written(length, 1)}"
        tip_l = units(e_text, 1) / 10 if e_text else 0
    if e_text:
        rest += f"-E{written(units(e_text, 1), 1)}"
    row = "C0.3" if alteration else "C0.1"
    chamfer, nose, tip_d = CHAMFERS[row], 0, 0
    if kind["tip"] == "flat":
        tip_l, tip_d = CHAMFERS["C0.1"], d - 2 * CHAMFERS["C0.1"]
    elif kind["tip"] == "tapered":
        tip_d = d - 2 * tip_l * DRAWING["tan"]
    elif kind["tip"] == "sphere":
        tip_l, nose = 0, d / 2
    else:
        row = nose_of(round(d * 100))
        nose = NOSES[row]["R"]
        row += "-CC" if alteration else ""
    return Pin(code=whole(typ, rest) + ("-CC" if alteration else ""), part_type=typ, tip=kind["tip"], row=row, pin_d=d, length=length / 10,
               chamfer=chamfer, tip_l=tip_l, tip_d=tip_d, nose=nose, grade=letter or "fixed", material=kind["material"])


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI small diameter locating pins have no order options")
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
    for c in sys.argv[1:] or ["SPKS-D1-L5", "SXST-D1.5-L5.0-E1.0", "SPPTP-D0.55-L5.0"]:
        print(parse(c))
