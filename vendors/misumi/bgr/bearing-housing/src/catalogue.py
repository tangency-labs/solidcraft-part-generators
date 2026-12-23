"""MISUMI bearings with housings, standard with pilot, retained (pp.966-967): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml):
  - S1: MISUMI FA catalog 2019 US, the spread 2019_US_0966.pdf: pp.966-967
Codes: <type><bearing><seal>[-NA]. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import fieldtemplate
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = ("retained",)
# SolidCraft's answer to a code that none of the templates reads: it names the generator's first design.
FIRST_NAME = "MISUMI bearings with housing, with pilot, retained"
CITED = " (2019 US catalog pp.966-967)"


def _rows(name, column="key"):
    return {str(r[column]): r for r in read_csv(DATA / (name + ".csv"))}


SIZES, SCALED = _rows("sizes"), _rows("scaled")
TYPES, SEALS = _rows("types"), _rows("seals")
APPEARANCE = {r["name"]: float(r["value"]) for r in read_csv(DATA / "appearance.csv")}


def words(items, last=" or "):
    items = list(items)
    return ", ".join(items[:-1]) + last + items[-1] if len(items) > 1 else items[0]


def sold(typ, key):
    return key in TYPES[typ]["sizes"].split("|")


def has_seal(key, seal):
    return key not in SEALS[seal]["not_for"].split("|")


def others(typ, key):
    """The types offered at this size: those of the same flange shape, else those of the same housing and finish."""
    kind = TYPES[typ]
    same = [t for t, row in TYPES.items() if row["shape"] == kind["shape"] and sold(t, key)]
    return same or [t for t, row in TYPES.items()
                    if (row["housing_material"], row["surface"]) == (kind["housing_material"], kind["surface"]) and sold(t, key)]


def digits(text):
    return text != "" and all(c in "0123456789" for c in text)


def split_rest(rest):
    """-> (bearing digits, what follows them)."""
    cut = 0
    while cut < len(rest) and digits(rest[cut]):
        cut += 1
    return rest[:cut], rest[cut:]


def allowed(typ, brg):
    """Every code of this type and bearing, one per seal."""
    return words(typ + brg + s for s in SEALS if has_seal(brg, s))


def seal_reason(brg, seal):
    if brg in ("6010", "6210"):
        return (f"the size table prints ZZ only for bearing {brg} (the Available Types table lists ZZ, VV and DD together), "
                f"so {seal} is left out")
    return f"bearing {brg} is not available with the seal {seal}"


def problem(typ, rest):
    """Why <typ><rest> is not a code of the spread; "" when it is one."""
    name = typ + rest
    brg, more = split_rest(rest)
    form = f"{name}: expected a code like {typ}6000ZZ: the type, a bearing number, the seal ZZ, VV or DD, then -NA if wanted" + CITED
    if len(brg) < 3 or len(brg) > 4:
        return form
    if brg not in SIZES:
        return f"{name}: the page has no bearing {brg}; the bearings are {words(SIZES, ' and ')}" + CITED
    if not sold(typ, brg):
        seal = more[:2] if more[:2] in SEALS and has_seal(brg, more[:2]) else "ZZ"
        offer = words(t + brg + seal for t in others(typ, brg))
        return f"{name}: the Available Types table has a dash for {typ} at bearing {brg}; did you mean {offer}?" + CITED
    if more == "":
        return f"{name}: the seal is missing: did you mean {allowed(typ, brg)}?" + CITED
    if more.startswith("-") and more[1:3] in SEALS:
        return f"{name}: did you mean {typ}{brg}{more[1:]}?" if problem(typ, brg + more[1:]) == "" else form
    seal, tail = more[:2], more[2:]
    if seal not in SEALS:
        return form
    if not has_seal(brg, seal):
        return f"{name}: {seal_reason(brg, seal)}; did you mean {allowed(typ, brg)}?" + CITED
    if tail == "NA":
        return f"{name}: did you mean {typ}{brg}{seal}-NA?"
    if tail not in ("", "-NA"):
        return f"{name}: the only alteration the page prints is NA: {typ}{brg}{seal}-NA" + CITED
    return ""


def ring_material(typ, key):
    """The note under the type table: with D 68 to 90 the ring of the marked type is plated spring steel."""
    return TYPES[typ]["ring_material_large" if 68 <= float(SIZES[key]["D"]) <= 90 else "ring_material"]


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
    ring_material: str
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
    why = problem(typ, rest)
    if why:
        raise ValueError(why)
    kind = TYPES[typ]
    key, more = split_rest(rest)
    seal, alteration = more[:2], more[3:]
    row = SIZES[key]
    return Housed(code=typ + rest, part_type=typ, design="retained", shape=kind["shape"], key=key, seal=seal, alteration=alteration,
                  row=row, housing_material=kind["housing_material"], bearing_material=SEALS[seal]["bearing_material"] or kind["bearing_material"],
                  ring_material=ring_material(typ, key), source=row["source"], page=str(row["page"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BGRR6000ZZ", "BGCR6903DD-NA"]:
        print(parse(c))
