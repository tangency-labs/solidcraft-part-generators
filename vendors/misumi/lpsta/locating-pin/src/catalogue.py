"""MISUMI straight locating pins, tapered or spherical tip, standard and tapped: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1612 (tapered tip) and p.1613
(spherical tip). Code: <type><tolerance><D>-L<L>-E<E>-A<A>, with -MH for the tap in the tip, or <type><tolerance><D>-L<L>.
Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"


def _load(name):
    return {r["key"]: {k: num(v) if k != "key" else v for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")              # D6: standard, T6: tapped
TIP_TAPS = _load("tip-taps.csv")
LIMITS = _load("tolerances.csv")
ANGLES = _load("angles.csv")
DRILLS = _load("tap-drills.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
GRADES = {"M": "m6", "P": "p6", "G": "g6", "H": "h7"}
PAGES = "1612, 1613"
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
    tip: str              # taper or sphere
    row: str              # configuration row: D6, T6 (tapped), with -MH for the tap in the tip
    pin_d: int            # D
    length: float         # L, without the tip
    chamfer: float        # C, the back end
    tip_l: float          # E, or D/2 for the sphere
    angle: int            # A, 0 for the sphere
    tip_d: float          # D - 2 E tan A, 0 for the sphere
    thread: str           # back end, "" for the standard types
    thread_l: float
    tip_thread: str       # MH, "" without it
    tip_thread_l: float
    grade: str            # printed tolerance of D
    material: str
    surface: str
    page: str
    source: str = "S1"


def whole(typ, rest):
    return typ + rest


def unprinted(code):
    return said(code, "not written as the catalog prints it, such as LPSTAM6-L14.0-E2.5-A30 or, with the spherical tip, LPSQAM6-L14.0", PAGES)


def read_rest(typ, rest):
    """[grade, D, L, E, A, "MH" or "", an alteration that is not modeled or ""] as written, None when the code has another shape."""
    first, *parts = rest.split("-")
    letters = "LEA" if TYPES[typ]["tip"] == "taper" else "L"
    size = re.fullmatch(r"([MPGH])([0-9]+)", first)
    found = [re.fullmatch(letter + r"([0-9][0-9.]*)", part) for letter, part in zip(letters, parts)]
    if not size or len(found) < len(letters) or not all(found):
        return None
    tapping = other = ""
    for part in parts[len(letters):]:
        if part == "MH" and not tapping:
            tapping = part
        elif not re.fullmatch(r"GDC|AC|DK[MPGH][0-9][0-9.]*", part):
            return None
        else:
            other = other or part
    return [size[1], size[2], *[m[1] for m in found], *[""] * (3 - len(found)), tapping, other]


def longest_tip(d, angle, least):
    """The largest E, in tenths of a millimeter, that leaves the tip at least `least` wide."""
    return min(scaled(DRAWING["E_max"], 1), math.floor((d - least) / (2 * ANGLES[angle]["tan"]) * 10 + 1e-6))


def problem(typ, rest, read):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    code, kind, page = whole(typ, rest), TYPES[typ], str(TYPES[typ]["page"])
    grade, size, length, tip, angle, tapping, other = read
    letter = "T" if kind["form"] == "tapped" else "D"
    row = SIZES.get(letter + size)
    if row is None:
        return said(code, f"D {size} is not listed for the {kind['form']} type; listed: {', '.join(k[1:] for k in SIZES if k[0] == letter)}", page)
    low, high = scaled(row["L_min"], 1), scaled(row["L_max"], 1)
    if not within(units(length, 1), low, high):
        return said(code, outside("L", length, f" for D {size}", low, high, 1, "0.1"), page)
    if kind["tip"] == "taper" and (wrong := tip_problem(size, length, tip, angle, tapping)):
        return said(code, wrong, page)
    if kind["tip"] == "sphere" and tapping:
        return said(code, "MH, the tap in the tip, is printed for the tapered tip only", page)
    if other:
        return said(code, f"the alteration {other} is printed but not modeled; order the pin without it", page)
    return ""


def tip_problem(size, length, tip, angle, tapping):
    if angle not in ANGLES:
        return f"A {angle} is not listed; listed: {', '.join(ANGLES)}"
    of, first = f" for D {size} and A {angle}", scaled(DRAWING["E_min"], 1)
    last = longest_tip(int(size), angle, DRAWING["tip_min"])
    if last < first:
        return f"A {angle} is not offered for D {size}: even E 0.5 leaves less than the printed tip of 0.73 mm"
    if not within(units(tip, 1), first, last):
        return outside("E", tip, of, first, last, 1, "0.1")
    if not tapping:
        return ""
    if size not in TIP_TAPS:
        return f"MH is not offered for D {size}: printed for D {', '.join(TIP_TAPS)}"
    tap = TIP_TAPS[size]
    last = longest_tip(int(size), angle, tap["size"] + DRAWING["tap_wall"])
    if last < first:
        return f"MH is not offered{of}: even E 0.5 leaves less than the thread + 2 mm at the tip"
    if units(tip, 1) > last:
        return outside("E", tip, of + " with MH", first, last, 1, "0.1")
    if units(length, 1) + units(tip, 1) < 10 * (tap["l2"] + DRAWING["tap_rest"]):
        return f"MH needs L + E of {tap['l2'] + DRAWING['tap_rest']} mm or more for D {size}"
    return ""


def _pin(typ, read):
    grade, size, length, tip, angle, tapping, _ = read
    kind = TYPES[typ]
    row = ("T" if kind["form"] == "tapped" else "D") + size
    of, d = SIZES[row], SIZES[row]["D"]
    number = f"{typ}{grade}{size}-L{written(units(length, 1), 1)}"
    tip_l, tip_d = d / 2, 0
    if kind["tip"] == "taper":
        tip_l = units(tip, 1) / 10
        tip_d = d - 2 * tip_l * ANGLES[angle]["tan"]
        number += f"-E{written(units(tip, 1), 1)}-A{angle}" + ("-MH" if tapping else "")
    second = TIP_TAPS[size] if tapping else {"M": "", "l2": 0}
    return Pin(code=number, part_type=typ, tip=kind["tip"], row=row + ("-MH" if tapping else ""), pin_d=d, length=units(length, 1) / 10,
               chamfer=of["C"], tip_l=tip_l, angle=int(angle or 0), tip_d=tip_d, thread=of["M"] or "", thread_l=of["l"] or 0,
               tip_thread=second["M"], tip_thread_l=second["l2"], grade=GRADES[grade], material=kind["material"], surface=kind["surface"],
               page=str(kind["page"]))


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI straight locating pins have no order options")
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
    for c in sys.argv[1:] or ["LPSTAM6-L14.0-E2.5-A30", "BLPSQTAG8-L29.3"]:
        print(parse(c))
