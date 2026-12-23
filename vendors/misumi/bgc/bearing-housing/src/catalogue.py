"""MISUMI bearings with housings, thrust types (p.970) and short double types (p.971): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml):
  - S1: MISUMI FA catalog 2019 US, the spread 2019_US_0970.pdf: p.970 (thrust) and p.971 (short double bearings, retained)
Codes: <type><d> for the thrust types; <type><bearing><seal>[-NA] for the short double types. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import fieldtemplate
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = ("short-double", "thrust")
PAGES = {"thrust": "970", "short-double": "971"}
# SolidCraft's answer to a code that none of the templates reads: it names the generator's first design.
FIRST_NAME = "MISUMI short double bearings with housing"


def _rows(name):
    with_key = read_csv(DATA / (name + ".csv"))
    return {str(r["key"]): r for r in with_key}


SIZES = {design: _rows(design) for design in DESIGNS}
TYPES, SEALS = _rows("types"), _rows("seals")
DRAWING = {r["key"]: float(r["value"]) for r in _rows("drawing").values()}
APPEARANCE = {r["name"]: r["value"] for r in read_csv(DATA / "appearance.csv")}


def cited(design):
    return f" (2019 US catalog p.{PAGES[design]})"


def words(items, last=" or "):
    items = list(items)
    return ", ".join(items[:-1]) + last + items[-1] if len(items) > 1 else items[0]


def sold(typ, key):
    return key in TYPES[typ]["sizes"].split("|")


def others(typ, key):
    """The types of the same design and shape that the page does offer at this size."""
    kind = TYPES[typ]
    return [t for t, row in TYPES.items() if row["design"] == kind["design"] and row["shape"] == kind["shape"] and sold(t, key)]


def digits(text):
    return text != "" and all(c in "0123456789" for c in text)


def thrust_problem(typ, rest):
    """Why <typ><rest> is not a thrust code of p.970; "" when it is one."""
    name = typ + rest
    head, dash, _ = rest.partition("-")
    form = f"{name}: expected a code like {typ}12: the type, then the shaft bore d in mm" + cited("thrust")
    if not digits(head) or len(head) > 2:
        return form
    if head.startswith("0"):
        short = head.lstrip("0")
        return f"{name}: did you mean {typ}{short}?" if short in SIZES["thrust"] and sold(typ, short) else form
    if head not in SIZES["thrust"]:
        return f"{typ}{head}: d must be one of {words(SIZES['thrust'])} mm" + cited("thrust")
    if not sold(typ, head):
        offer = words(t + head for t in others(typ, head))
        return f"{typ}{head}: the Available Types table has a dash for {typ} at d {head}; did you mean {offer}?" + cited("thrust")
    if dash:
        return f"{name}: the page prints no alteration for the thrust types; did you mean {typ}{head}?" + cited("thrust")
    return ""


def split_short(rest):
    """-> (bearing digits, what follows them)."""
    cut = 0
    while cut < len(rest) and digits(rest[cut]):
        cut += 1
    return rest[:cut], rest[cut:]


def short_problem(typ, rest):
    """Why <typ><rest> is not a short double code of p.971; "" when it is one."""
    name = typ + rest
    brg, more = split_short(rest)
    form = f"{name}: expected a code like {typ}6000ZZ: the type, a bearing number, the seal ZZ, VV or DD, then -NA if wanted" + cited("short-double")
    if len(brg) < 3 or len(brg) > 4:
        return form
    if brg not in SIZES["short-double"]:
        return f"{name}: the page has no bearing {brg}; the bearings are {words(SIZES['short-double'], ' and ')}" + cited("short-double")
    if not sold(typ, brg):
        seal = more[:2] if more[:2] in SEALS else "ZZ"
        offer = words(t + brg + seal for t in others(typ, brg))
        return f"{name}: the Available Types table has a dash for {typ} at bearing {brg}; did you mean {offer}?" + cited("short-double")
    allowed = [typ + brg + s for s in SEALS if brg not in SEALS[s]["not_for"].split("|")]
    if more == "":
        return f"{name}: the seal is missing: did you mean {words(allowed)}?" + cited("short-double")
    if more.startswith("-") and more[1:3] in SEALS:
        return f"{name}: did you mean {typ}{brg}{more[1:]}?" if short_problem(typ, brg + more[1:]) == "" else form
    seal, tail = more[:2], more[2:]
    if seal not in SEALS:
        return form
    if brg in SEALS[seal]["not_for"].split("|"):
        return f"{name}: bearing {brg} is not available with the seal {seal}; did you mean {words(allowed)}?" + cited("short-double")
    if tail == "NA":
        return f"{name}: did you mean {typ}{brg}{seal}-NA?"
    if tail not in ("", "-NA"):
        return f"{name}: the only alteration the page prints is NA: {typ}{brg}{seal}-NA" + cited("short-double")
    return ""


@dataclass
class Housed:
    code: str
    part_type: str
    design: str
    shape: str
    key: str
    seal: str
    alteration: str
    row: dict
    housing_material: str
    bearing_material: str
    source: str
    page: str

    def v(self, column):
        """A printed number of the size row; None where the page prints a dash."""
        cell = self.row.get(column)
        return None if cell in (None, "") else float(cell)


def split_code(code):
    """-> (type, the rest in capitals) as SolidCraft's template reads it, or None."""
    text = code.strip()
    for typ in sorted(TYPES, key=len, reverse=True):
        if text[:len(typ)].upper() != typ:
            continue
        rest = text[len(typ):]
        if rest[:1] and rest[0] in fieldtemplate.SEPARATORS:
            rest = rest[1:]
        if re.fullmatch(r"[A-Za-z0-9.\-]{1,32}", rest):
            return typ, rest.upper()
    return None


def parse(code: str, **opts) -> Housed:
    if opts:
        raise ValueError("MISUMI bearings with housings have no order options")
    found = split_code(code)
    if found is None:
        raise ValueError(fieldtemplate.default_no_match(code.strip(), FIRST_NAME))
    typ, rest = found
    kind = TYPES[typ]
    design = kind["design"]
    why = (thrust_problem if design == "thrust" else short_problem)(typ, rest)
    if why:
        raise ValueError(why)
    if design == "thrust":
        key, seal, alteration, material = rest, "", "", ""
    else:
        key, more = split_short(rest)
        seal, alteration = more[:2], more[3:]
        material = SEALS[seal]["bearing_material"] or kind["bearing_material"]
    row = SIZES[design][key]
    return Housed(code=typ + rest, part_type=typ, design=design, shape=kind["shape"], key=key, seal=seal, alteration=alteration, row=row,
                  housing_material=kind["housing_material"], bearing_material=material, source=row["source"], page=str(row["page"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BGCSB20", "BGRE6000VV-NA"]:
        print(parse(c))
