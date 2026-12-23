"""MISUMI miniature linear guides with standard, short and wide blocks (SSEB, SSEBS, SSEBM, their 2-block, cut-to-length, V and Z types):
ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml), MISUMI FA catalog 2019 US: S1, pp.614 and 615 (standard blocks); S2,
pp.610 and 611 (short blocks); S3, pp.618 and 619 (wide blocks): types, drawings, dimensions, length ranges, alterations, shortest rails for 3 and 4
blocks; S4, pp.608 and 609 (greases, number of rail holes and end distance of a rail cut to length, plated types); S5 to S7, the first files of
the same pages, only for the types that left the newest ones.
Code: <type>[-MX]<H>[L|G]-<L>[-<alteration>]. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI miniature linear guide"
BLOCK_GAP = 5.0          # mm between neighboring blocks as drawn; an illustration, not a catalog dimension


def _load(name):
    return {str(r["key"]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


BLOCKS = _load("blocks.csv")
SIZES = _load("sizes.csv")               # key: the block (its first type) and H, for example SSEBS10
OPTIONS = _load("options.csv")
SCALED = _load("scaled.csv")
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
    block: str               # SSEB standard, SSEBS short, SSEBM wide
    row: str                 # the row of the size table: block and printed H
    height: str
    mx: bool                 # the lubrication unit: the same dimensions, not drawn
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
    scaled: dict
    source: str
    page: str
    page2: str               # the facing page with the alterations


def heights(block):
    return [str(r["H"]) for r in SIZES.values() if r["block"] == block]


def alterations(block):
    return [k for k, a in ALTERATIONS.items() if block in a["blocks"].split("|")]


def catalog_length(typ, h, alt):
    """(blocks, shortest L, longest L, page) for the type and alteration; the shortest is None where the page has a dash."""
    kind = TYPES[typ]
    key = kind["block"] + h
    size, option, block = SIZES[key], OPTIONS[key], BLOCKS[kind["block"]]
    longest = size["L_max"]
    if size["L_max_high"] and kind["grade"] == "high" and kind["length"] == "selectable":
        longest = size["L_max_high"]                       # p.614: longer rails for the high grade
    if alt in ("B3", "B4"):
        return int(alt[1]), option["L_min" + alt[1]], longest, block["page2"]
    return kind["blocks"], size["L_min2"] if kind["blocks"] == 2 else size["L_min"], longest, block["page"]


def holes_of(typ, h, length):
    """The number of rail holes: from L = 2 G + (M - 1) F for a selectable length, from the p.608 table for a length that is cut;
    None where the page has no such rail."""
    size = SIZES[TYPES[typ]["block"] + h]
    if TYPES[typ]["length"] == "selectable":
        steps = (length - 2 * size["G"]) / size["F"]
        return int(steps) + 1 if steps == int(steps) else None
    return next((r["M"] for r in HOLES if str(r["H"]) == h and r["l_min"] <= length <= r["l_max"]), None)


def _name(typ, mx, h, grease, length, alt):
    return f"{typ}{mx}{h}{grease}-{length}" + (f"-{alt}" if alt else "")


def _fits(typ, h, value, alt):
    _, low, high, _ = catalog_length(typ, h, alt)
    return low <= value <= high and holes_of(typ, h, value) is not None


def _order(typ, mx, h, grease, length, alt):
    """"; order <code>" when the same guide is offered as `typ` (the other length type of the same block and grade), else nothing."""
    offered = not alteration_problem("", typ, h, length, alt) and _fits(typ, h, int(length), alt)
    return f"; order {_name(typ, mx, h, grease, length, alt)}" if offered else ""


def problem(typ, mx, h, grease, length, alt):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name, kind = _name(typ, mx, h, grease, length, alt), TYPES[typ]
    block = BLOCKS[kind["block"]]
    page = f"(2019 US catalog p.{block['page']})"
    if h not in heights(kind["block"]):
        return f"{name}: H {h} is not printed for the {block['name']} blocks {page}; printed: {', '.join(heights(kind['block']))}"
    if h == "6" and kind["grade"] != "high":
        return f"{name}: H 6 is printed for the high grade types only {page}; the high grade type is {kind['high_grade']}"
    if mx and SIZES[kind["block"] + h]["mx"] != "yes":
        plain = (typ, "", h, grease, length, alt)
        without = "" if problem(*plain) else f"; without it: {_name(*plain)}"
        return f"{name}: the lubrication unit MX is not printed for the {block['name']} blocks of H {h} {page}{without}"
    if grease and grease not in GREASES:
        return f"{name}: grease {grease} is not printed; printed: {', '.join(GREASES)} (2019 US catalog p.608)"
    if grease and mx:
        return f"{name}: the greases {', '.join(GREASES)} are not offered with the lubrication unit MX (2019 US catalog p.608)"
    if "." in length:
        return f"{name}: L {length} is not a whole number of mm (2019 US catalog p.608)"
    return alteration_problem(name, typ, h, length, alt) or length_problem(name, typ, mx, h, grease, length, alt)


def length_problem(name, typ, mx, h, grease, length, alt):
    kind, value = TYPES[typ], int(length)
    blocks, low, high, page = catalog_length(typ, h, alt)
    cut = kind["length"] == "configurable"
    near = kind["selectable"] if cut else kind["configurable"]
    if not low <= value <= high:
        order = _order(near, mx, h, grease, length, alt) if cut else ""
        return (f"{name}: L {length} mm is outside the printed range {low} to {high} mm for H {h} with {blocks} "
                f"block{'s' if blocks > 1 else ''} (2019 US catalog p.{page}){order}")
    if holes_of(typ, h, value):
        return ""
    order = _order(near, mx, h, grease, length, alt)
    if cut:
        return f"{name}: L {length} mm is not in the table of rails cut to length (2019 US catalog p.608){order}"
    return (f"{name}: L {length} mm is not a selectable length: {low} to {high} mm in steps of the hole pitch {SIZES[kind['block'] + h]['F']} mm "
            f"(2019 US catalog p.{page}){order}")


def alteration_problem(name, typ, h, length, alt):
    if not alt:
        return ""
    kind = TYPES[typ]
    page, option = f"(2019 US catalog p.{BLOCKS[kind['block']]['page2']})", OPTIONS[kind["block"] + h]
    if alt not in alterations(kind["block"]):
        return f"{name}: alteration {alt} is not printed; printed: {', '.join(alterations(kind['block']))} {page}"
    if ALTERATIONS[alt]["modeled"] != "yes":
        return f"{name}: alteration {alt} is not modeled: {ALTERATIONS[alt]['meaning']} {page}"
    if alt in ("LLC", "RLC"):
        if kind["length"] != "selectable":
            return f"{name}: {alt} is printed for the selectable lengths only {page}; the selectable type is {kind['selectable']}"
        if option["cut"] is None:
            return f"{name}: {alt} is not printed for H {h} {page}"
        if int(length) == option["no_cut_L"]:
            return f"{name}: {alt} is not applicable to L {length} of H {h} {page}"
    if alt in ("B3", "B4"):
        if kind["blocks"] != 1:
            return f"{name}: {alt} is printed for the 1-block types only {page}"
        if option["L_min" + alt[1]] is None:
            return f"{name}: {alt} is not printed for H {h} {page}"
    return ""


def _strict(rest):
    """The fields of `rest`, written exactly as printed, or None."""
    m = REST.match(rest)
    return m.groups("") if m else None


def _offered(typ, rest):
    fields = _strict(rest)
    return bool(fields) and not problem(typ, *fields)


def _precision(typ, rest):
    """The refusal of the grade V on a short or wide block, else ""."""
    kind = TYPES[typ]
    if not rest.startswith("V") or kind["block"] == "SSEB" or kind["grade"] != "high":
        return ""
    order = f"; order {typ}{rest[1:]}" if _offered(typ, rest[1:]) else ""
    return (f"{typ}{rest}: the precision grade V is printed for the standard blocks only (2019 US catalog p.{BLOCKS[kind['block']]['page']}); "
            f"the high grade type is {typ}{order}")


def _unread(typ, rest):
    """The refusal of a code that is not written as printed: the type written in two pieces, one missing hyphen, or no code at all."""
    if rest.startswith("MX-"):                                            # the hyphen of -MX stands behind it
        rest = "-MX" + rest[3:]
    whole = typ + rest
    for other in sorted(TYPES, key=len, reverse=True):
        if other != typ and whole.startswith(other) and _offered(other, whole[len(other):]):
            return f"{typ}-{rest}: did you mean {whole}?"
    typ = next(t for t in sorted(TYPES, key=len, reverse=True) if whole.startswith(t))
    rest = re.sub(r"^-(?!MX)(?=[A-Z0-9])", "", whole[len(typ):])          # one separator after the type is not part of the code
    if rest.startswith("MX-"):                                            # the hyphen of -MX stands behind it
        rest = "-MX" + rest[3:]
    rest = re.sub(r"^-MX-(?=[A-Z0-9])", "-MX", rest)
    if message := _precision(typ, rest):
        return message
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
        raise ValueError(f"{other}: {row['reason']} (2019 US catalog p.{row['page']}); {row['offer']}: {order}")
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), (m[2] or "").upper() + m[3].upper()
    fields = _strict(rest)
    if not fields:
        raise NotPrinted(_unread(typ, rest))
    if message := problem(typ, *fields):
        raise ValueError(message)
    mx, h, grease, length, alt = fields
    kind = TYPES[typ]
    key, block = kind["block"] + h, BLOCKS[kind["block"]]
    size, option, value = SIZES[key], OPTIONS[key], int(length)
    holes = holes_of(typ, h, value)
    end = (value - (holes - 1) * size["F"]) / 2
    cut = option["cut"] if alt in ("LLC", "RLC") else 0
    return Guide(code=typ + rest, part_type=typ, block=kind["block"], row=key, height=h, mx=bool(mx), grease=grease, ordered_length=value, alteration=alt,
                 blocks=catalog_length(typ, h, alt)[0], rail_length=value - cut, holes=holes, end_left=option["N"] if alt == "LLC" else end,
                 end_right=option["N"] if alt == "RLC" else end, tapped=option["MC"] if alt == "MC" else "", size=size, scaled=SCALED[key],
                 source=size["source"], page=str(block["page"]), page2=str(block["page2"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SSEB10-275", "SSE2BSL16-450-MC"]:
        print(parse(c))
