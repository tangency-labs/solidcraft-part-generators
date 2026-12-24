"""MISUMI brackets for 6 series (30 mm) extrusions: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, S1 pp.2742 and 2743 "Tabbed Brackets
(For 1 Slot)", S2 p.2746 "Extruded Brackets (For 3 or More Slots)" and p.2747 "Thin Brackets". Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI 6 series brackets"
CITED = ("key", "source", "page", "status")


def _load(name, text=CITED):
    return {r["key"]: {k: (v if k in text else num(v)) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv", CITED + ("design", "stem", "material", "surface", "screw", "nut", "alts", "shapes"))
THIN = _load("thin.csv")
FLANGE = _load("flange.csv")
TRIANGLE = _load("triangle.csv")
REFUSED = _load("refused.csv", CITED + ("why",))
NOT_OFFERED = _load("not_offered.csv", CITED + ("why",))
ALTERATIONS = _load("alterations.csv", CITED + ("what",))
STEMS = sorted({t["stem"] for t in TYPES.values()} | set(NOT_OFFERED), key=len, reverse=True)
DESIGNS = ("hblss6-thin-bracket", "hblss6-flange-bracket", "hblss6-triangle-bracket")


@dataclass
class Bracket:
    code: str
    key: str            # the type, such as HBLSD6-50
    shape: str          # the row of the shape table: the type, or the type with the alteration that changes the solid
    design: str
    alteration: str
    material: str
    surface: str
    page: str
    source: str
    mass_g: float


def split(text):
    return [item for item in str(text or "").split("|") if item]


def alt_problem(base, alt):
    """Why the alteration is not offered for the bracket, or "" when it is. generator.rhai gives the same words."""
    code = f"{base}-{alt}"
    if code in REFUSED:
        return f"{code}: {REFUSED[code]['why']}"
    alts, page = split(TYPES[base]["alts"]), f"(2019 US catalog p.{TYPES[base]['page']})"
    if not alts:
        return f"{code}: no alteration is printed for {base} {page}"
    if alt in alts:
        return ""
    return f"{code}: {alt} is not one printed alteration code of {base} {page}; printed, one per part number: {', '.join(alts)}"


def joined_to(code):
    """The real code that `code` is with its hyphens moved, or ""."""
    wanted, found = code.replace("-", ""), ""
    for base, row in TYPES.items():
        for full in [base] + [f"{base}-{a}" for a in split(row["alts"])]:
            if full.replace("-", "") == wanted:
                found = full
    return found


def read(code):
    """(type, alteration) of a valid code; raises ValueError with the reader's words otherwise."""
    for base in TYPES:                  # HBLSD6-50 stands before HBLSD6 in the table
        if code == base:
            return base, ""
        if code.startswith(base + "-"):
            alt = code[len(base) + 1:]
            if wrong := alt_problem(base, alt):
                raise ValueError(wrong)
            return base, alt
    if meant := joined_to(code):
        raise ValueError(f"{code}: did you mean {meant}?")
    for key, row in NOT_OFFERED.items():
        if code == key or code.startswith(key + "-"):
            raise ValueError(f"{code}: {row['why']}")
    raise ValueError(f"`{code}` is not an ordering code of these {NAME}")


def parse(code: str, **opts) -> Bracket:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    base, alt = read(text)
    t = TYPES[base]
    shape = f"{base}-{alt}" if alt in split(t["shapes"]) else base
    return Bracket(code=text, key=base, shape=shape, design=t["design"], alteration=alt, material=t["material"], surface=t["surface"],
                   page=t["page"], source=t["source"], mass_g=float(t["mass_g"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HBLSS6", "HBLTT6-C"]:
        print(parse(c))
