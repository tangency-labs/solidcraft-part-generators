"""MISUMI flanged centering pins (CMPA, BCMPA, SCMPA): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1634, lower half.
Code: <type>-D<D>-P<P>-L<L>-B<B>, with -NTP for the tap in the head. Public catalog page only; no MISUMI CAD.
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
CLASSES = _load("classes.csv")
TAPS = _load("taps.csv")
DRILLS = _load("tap-drills.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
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
    shank_d: float        # D
    head_d: float         # P
    shank_l: float        # L
    head_b: float         # B
    chamfer: float        # C, the shank end and the outer edge of the head
    row: str              # configuration row: the chamfer, and the thread of a tapped pin
    thread: str           # "" without the NTP tap
    tap_depth: float      # printed Mx3, or the whole pin when that is shorter
    tap_drill: float
    material: str
    surface: str
    page: str = PAGE
    source: str = "S1"


def whole(typ, rest):
    return typ + "-" + rest


def unprinted(code):
    return said(code, "not written as the catalog prints it, such as CMPA-D5.0-P7.0-L9.0-B1.5 or, tapped, CMPA-D6.0-P7.0-L9.0-B1.5-NTP", PAGE)


def read_rest(typ, rest):
    """[D, P, L, B] or [D, P, L, B, "NTP"] as written, None when the code has another shape."""
    parts = rest.split("-")
    if len(parts) not in (4, 5) or parts[4:] not in ([], ["NTP"]):
        return None
    found = [re.fullmatch(letter + r"([0-9][0-9.]*)", part) for letter, part in zip("DPLB", parts)]
    return [m[1] for m in found] + parts[4:] if all(found) else None


def class_of(head):
    """The printed size class of P (tenths of a millimeter), None outside the table."""
    return next((k for k, r in CLASSES.items() if scaled(r["P_min"], 1) <= head <= scaled(r["P_max"], 1)), None)


def tap_of(shank):
    return next((k for k, r in TAPS.items() if scaled(r["D_min"], 1) <= shank <= scaled(r["D_max"], 1)), None)


def problem(typ, rest, read):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    code = whole(typ, rest)
    shank, head, length, flange = (units(text, 1) for text in read[:4])
    row = CLASSES.get(class_of(head) if head is not None else None)
    if row is None:
        ends = [scaled(r[k], 1) for r in CLASSES.values() for k in ("P_min", "P_max")]
        return said(code, outside("P", read[1], "", min(ends), max(ends), 1, "0.1"), PAGE)
    of = f" for P {read[1]}"
    low, high = scaled(row["D_min"], 1), min(scaled(row["D_max"], 1), head - scaled(DRAWING["D_below_P"], 1))
    if not within(shank, low, high):
        return said(code, outside("D", read[0], of, low, high, 1, "0.1"), PAGE)
    low, high = scaled(row["L_min"], 1), min(scaled(row["L_max"], 1), DRAWING["L_factor"] * shank)
    if not within(length, low, high):
        return said(code, outside("L", read[2], f" for D {read[0]}", low, high, 1, "0.1"), PAGE)
    low, high = scaled(row["B_min"], 1), min(scaled(row["B_max"], 1), DRAWING["B_factor"] * head)
    if not within(flange, low, high):
        return said(code, outside("B", read[3], of, low, high, 1, "0.1"), PAGE)
    if len(read) == 5 and tap_of(shank) is None:
        return said(code, "the NTP tap is printed for D 6.0 and more", PAGE)
    return ""


def _pin(typ, read):
    shank, head, length, flange = (units(text, 1) for text in read[:4])
    name = class_of(head)
    size = tap_of(shank) if len(read) == 5 else ""
    number = f"{typ}-D{written(shank, 1)}-P{written(head, 1)}-L{written(length, 1)}-B{written(flange, 1)}" + ("-NTP" if size else "")
    return Pin(code=number, part_type=typ, shank_d=shank / 10, head_d=head / 10, shank_l=length / 10, head_b=flange / 10, chamfer=CLASSES[name]["C"],
               row=name + (f"-{size}" if size else ""), thread=size,
               tap_depth=min(DRAWING["tap_factor"] * TAPS[size]["M"], (length + flange) / 10) if size else 0,
               tap_drill=DRILLS[size]["drill"] if size else 0, material=TYPES[typ]["material"], surface=TYPES[typ]["surface"])


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI flanged centering pins have no order options")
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
    for c in sys.argv[1:] or ["CMPA-D5.0-P7.0-L9.0-B1.5", "CMPA-D6.0-P7.0-L9.0-B1.5-NTP"]:
        print(parse(c))
