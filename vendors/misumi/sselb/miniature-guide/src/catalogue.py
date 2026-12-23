"""MISUMI miniature linear guides with long blocks (SSELB, SSEL2B, SSELBL, SSEL2BL and their V and Z grades): ordering-code parser and
catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.620 (types, drawing, dimensions,
length range) and p.621 (part number example, alterations, shortest rails for 3 and 4 blocks); S2, pp.608 and 609 (greases, number of rail
holes and end distance of a rail cut to length, plated types); S3, the first file of p.620, only for the types that left the newest one.
Code: <type>[-MX]<H>[L|G]-<L>[-<alteration>]. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI miniature linear guide with long blocks"
BLOCK_GAP = 5.0          # mm between neighboring blocks as drawn; an illustration, not a catalog dimension


def _load(name, key="key"):
    return {str(r[key]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv", "H")
OPTIONS = _load("options.csv", "H")
HOLES = list(_load("holes.csv").values())
TYPES = _load("types.csv")
ALTERATIONS = _load("alterations.csv")
NOT_MODELED = _load("not_modeled.csv")
GREASES = _load("greases.csv")


def _either(names):
    return "|".join(sorted(names, key=len, reverse=True))


# SolidCraft takes one separator after the type and after MX, and ignores case; every other hyphen is part of the code.
_TAIL = r"(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{0,39})$"
TYPE = re.compile(rf"^({_either(TYPES)})(-MX)?{_TAIL}", re.I)
OTHER = re.compile(rf"^({_either(NOT_MODELED)})(-MX)?{_TAIL}", re.I)
REST = re.compile(r"^(-MX)?([1-9][0-9]?)([A-Z]?)-([1-9][0-9.]{0,5})(?:-([A-Z0-9]{1,8}))?$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Guide:
    code: str
    part_type: str
    height: str              # H as printed: the row of the size table
    mx: bool
    grease: str
    ordered_length: int      # L in the code
    alteration: str
    blocks: int
    rail_length: float       # L less the cut of LLC or RLC
    holes: int
    end_left: float          # x = 0, the LLC end
    end_right: float         # the RLC end
    tapped: str              # the rail thread of alteration MC, else ""
    size: dict
    source: str
    page: str


def catalog_length(typ, h, length, alt):
    """(blocks, shortest L, longest L, page) for the type and alteration; the shortest is None where the page has a dash."""
    size, option = SIZES[h], OPTIONS[h]
    if alt == "B3":
        return 3, option["L_min3"], size["L_max"], 621
    if alt == "B4":
        return 4, option["L_min4"], size["L_max"], 621
    blocks = TYPES[typ]["blocks"]
    return blocks, size["L_min2"] if blocks == 2 else size["L_min"], size["L_max"], 620


def holes_of(typ, h, length):
    """The number of rail holes: from L = 2 G + (M - 1) F for a selectable length, from the p.608 table for a length that is cut;
    None where the page has no such rail."""
    size = SIZES[h]
    if TYPES[typ]["length"] == "selectable":
        steps = (length - 2 * size["G"]) / size["F"]
        return int(steps) + 1 if steps == int(steps) else None
    return next((r["M"] for r in HOLES if str(r["H"]) == h and r["l_min"] <= length <= r["l_max"]), None)


def problem(typ, mx, h, grease, length, alt):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"{typ}{mx}{h}{grease}-{length}" + (f"-{alt}" if alt else "")
    kind = TYPES[typ]
    if h not in SIZES:
        return f"{name}: H {h} is not printed (2019 US catalog p.620); printed: {', '.join(SIZES)}"
    if h == "6" and kind["grade"] != "high":
        return f"{name}: H 6 is printed for the high grade types only (2019 US catalog p.620); the high grade type is {kind['high_grade']}"
    if mx and SIZES[h]["mx"] != "yes":
        return f"{name}: the lubrication unit MX is not printed for H {h} (2019 US catalog p.620)"
    if grease and grease not in GREASES:
        return f"{name}: grease {grease} is not printed; printed: {', '.join(GREASES)} (2019 US catalog p.608)"
    if grease and mx:
        return f"{name}: the greases {', '.join(GREASES)} are not offered with the lubrication unit MX (2019 US catalog p.608)"
    if "." in length:
        return f"{name}: L {length} is not a whole number of mm (2019 US catalog p.608)"
    if message := alteration_problem(name, typ, h, alt):
        return message
    value = int(length)
    blocks, low, high, page = catalog_length(typ, h, value, alt)
    if not low <= value <= high:
        return (f"{name}: L {length} mm is outside the printed range {low} to {high} mm for H {h} with {blocks} "
                f"block{'s' if blocks > 1 else ''} (2019 US catalog p.{page})")
    if holes_of(typ, h, value) is None:
        if kind["length"] == "selectable":
            return (f"{name}: L {length} mm is not a selectable length: {low} to {high} mm in steps of the hole pitch {SIZES[h]['F']} mm "
                    f"(2019 US catalog p.620); {kind['configurable']} is the type cut to length")
        return f"{name}: L {length} mm is not in the table of rails cut to length (2019 US catalog p.608); order {kind['selectable']}{mx}{h}{grease}-{length}"
    return ""


def alteration_problem(name, typ, h, alt):
    if not alt:
        return ""
    page = "(2019 US catalog p.621)"
    if alt not in ALTERATIONS:
        return f"{name}: alteration {alt} is not printed; printed: {', '.join(ALTERATIONS)} {page}"
    if ALTERATIONS[alt]["modeled"] != "yes":
        return f"{name}: alteration {alt} is not modeled: {ALTERATIONS[alt]['meaning']} {page}"
    if alt in ("LLC", "RLC"):
        if TYPES[typ]["length"] != "selectable":
            return f"{name}: {alt} is printed for the selectable lengths only {page}; the selectable type is {TYPES[typ]['selectable']}"
        if OPTIONS[h]["cut"] is None:
            return f"{name}: {alt} is not printed for H {h} {page}"
    if alt in ("B3", "B4"):
        if TYPES[typ]["blocks"] != 1:
            return f"{name}: {alt} is printed for the 1-block types only {page}"
        if OPTIONS[h]["L_min" + alt[1]] is None:
            return f"{name}: {alt} is not printed for H {h} {page}"
    return ""


def _strict(typ, rest):
    """The fields of `rest`, written exactly as printed, or None."""
    m = REST.match(rest)
    return m.groups("") if m else None


def _offered(typ, rest):
    fields = _strict(typ, rest)
    return bool(fields) and not problem(typ, *fields)


def _unread(typ, rest):
    """The refusal of a code that is not written as printed: the type written in two pieces, one missing hyphen, or no code at all."""
    whole = typ + rest
    for other in sorted(TYPES, key=len, reverse=True):
        if other != typ and whole.startswith(other) and _offered(other, whole[len(other):]):
            return f"{typ}-{rest}: did you mean {whole}?"
    typ = next(t for t in sorted(TYPES, key=len, reverse=True) if whole.startswith(t))
    rest = re.sub(r"^-(?!MX)(?=[A-Z0-9])", "", whole[len(typ):])          # one separator after the type is not part of the code
    if rest.startswith("MX-"):                                            # the hyphen of -MX stands behind it
        rest = "-MX" + rest[3:]
        if _offered(typ, rest):
            return f"{typ}MX-{rest[3:]}: did you mean {typ}{rest}?"
    rest = re.sub(r"^-MX-(?=[A-Z0-9])", "-MX", rest)
    whole = typ + rest
    if _offered(typ, rest):
        return f"{typ}: did you mean {whole}?"

    def read(code):
        if not (code.startswith(typ) and _offered(typ, code[len(typ):])):
            raise ValueError
    codes = hyphen.suggestions(whole, read)
    return hyphen.message(whole, codes) if codes else f"`{whole}` is not a {NAME} ordering code"


def parse(code: str, **opts) -> Guide:
    if opts:
        raise ValueError("MISUMI miniature linear guides have no order options")
    text = code.strip()
    if m := OTHER.match(text):
        other, rest = m[1].upper(), (m[2] or "").upper() + m[3].upper()
        row = NOT_MODELED[other]
        order = row["near"] + rest if _offered(row["near"], rest) else row["near"]
        raise ValueError(f"{other}: {row['reason']} (2019 US catalog p.{row['page']}); the same dimensions in stainless steel: {order}")
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), (m[2] or "").upper() + m[3].upper()
    fields = _strict(typ, rest)
    if not fields:
        raise NotPrinted(_unread(typ, rest))
    if message := problem(typ, *fields):
        raise ValueError(message)
    mx, h, grease, length, alt = fields
    size, option, value = SIZES[h], OPTIONS[h], int(length)
    blocks, *_, page = catalog_length(typ, h, value, alt)
    holes = holes_of(typ, h, value)
    end = (value - (holes - 1) * size["F"]) / 2
    cut = option["cut"] if alt in ("LLC", "RLC") else 0
    pages = ["620"] + (["608"] if TYPES[typ]["length"] == "configurable" else []) + (["621"] if alt else [])
    return Guide(code=typ + rest, part_type=typ, height=h, mx=bool(mx), grease=grease, ordered_length=value, alteration=alt, blocks=blocks,
                 rail_length=value - cut, holes=holes, end_left=option["N"] if alt == "LLC" else end,
                 end_right=option["N"] if alt == "RLC" else end, tapped=option["MC"] if alt == "MC" else "", size=size,
                 source=size["source"], page=", ".join(pages))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SSELB10-275", "SSEL2BL16-450-MC"]:
        print(parse(c))
