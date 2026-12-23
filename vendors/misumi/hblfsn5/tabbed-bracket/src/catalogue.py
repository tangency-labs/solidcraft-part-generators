"""MISUMI tabbed brackets for 5 series extrusions: ordering-code parser and catalog values.

Every number is in data/*.csv, each row citing sources.toml: MISUMI FA catalog 2019 US, pp.2692 to 2695, and for the leg of HBLFSDK5 that
has the tabs the 2014 catalog, p.2-541. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI 5 series tabbed brackets"


def _load(name, text=()):
    return {r["key"]: {k: (v if k in text else num(v)) for k, v in r.items()} for r in read_csv(DATA / name)}


CITED = ("key", "source", "page", "status")
TYPES = _load("types.csv", CITED + ("size_row", "design", "stem", "material", "surface", "screw", "nut", "alts", "taps"))
CAST = _load("cast.csv", CITED)
CAST_SCALED = _load("cast_scaled.csv", CITED)
TABS = _load("tabs.csv", CITED + ("foot_tabs", "up_tabs"))
NUT_FIXING = _load("nut_fixing.csv", CITED)
NUT_FIXING_SCALED = _load("nut_fixing_scaled.csv", CITED)
THICK = _load("thick.csv", CITED)
THICK_SCALED = _load("thick_scaled.csv", CITED)
NEAR = _load("near.csv", CITED + ("meant",))
NOT_MADE = _load("not_made.csv", CITED + ("why",))
ALTERATIONS = _load("alterations.csv", CITED + ("what",))
BASES = sorted(TYPES, key=len, reverse=True)         # HBLFSN5-4 is read before HBLFSN5
STEMS = sorted({t["stem"] for t in TYPES.values()} | set(NOT_MADE), key=len, reverse=True)


@dataclass
class Bracket:
    code: str
    key: str
    row: str
    design: str
    alteration: str
    material: str
    surface: str
    page: str
    source: str
    mass_g: float


def _alts(base):
    return [a for a in str(TYPES[base]["alts"] or "").split("|") if a]


def alt_problem(base, alt):
    """Why the alteration is not offered for the bracket, or "" when it is. generator.rhai gives the same words."""
    code = f"{base}-{alt}"
    page = f"(2019 US catalog p.{TYPES[base]['page']})"
    if not _alts(base):
        return f"{code}: no alteration is printed for {base} {page}"
    if alt in _alts(base):
        return ""
    return f"{code}: {alt} is not one printed alteration code of {base} {page}; printed, one per part number: {', '.join(_alts(base))}"


def _joined_to(code):
    wanted, found = code.replace("-", ""), ""
    for base in BASES:
        for full in [base] + [f"{base}-{a}" for a in _alts(base)]:
            if full.replace("-", "") == wanted:
                found = full
    return found


def problem(code):
    """(base, alteration) of a valid code; raises ValueError with the reader's words otherwise."""
    if code in NEAR:
        raise ValueError(f"{code}: did you mean {NEAR[code]['meant']}?")
    meant = _joined_to(code)
    if meant and meant != code:
        raise ValueError(f"{code}: did you mean {meant}?")
    for base in BASES:
        if code == base:
            return base, ""
        if code.startswith(base + "-"):
            alt = code[len(base) + 1:]
            if wrong := alt_problem(base, alt):
                raise ValueError(wrong)
            return base, alt
    for key, row in NOT_MADE.items():
        if code == key or code.startswith(key + "-"):
            raise ValueError(f"{code}: {key} is printed (2019 US catalog p.{row['page']}) but not made: {row['why']}")
    raise ValueError(f"`{code}` is not an ordering code of these {NAME}")


def parse(code: str, **opts) -> Bracket:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    if not any(text.startswith(s) for s in STEMS):
        raise ValueError(f"`{text}` is not an ordering code of these {NAME}")
    base, alt = problem(text)
    t = TYPES[base]
    return Bracket(code=text, key=base, row=t["size_row"], design=t["design"], alteration=alt, material=t["material"], surface=t["surface"],
                   page=t["page"], source=t["source"], mass_g=float(t["mass_g"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HBLFSN5", "HBLFSNK5-C"]:
        print(parse(c))
