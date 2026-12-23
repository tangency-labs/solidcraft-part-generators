"""MISUMI extruded brackets for HFS8-45 extrusions: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2820 and p.2821 "Extruded
Brackets". Made: HBLTSW8, HBLDSWT8-45, HBLTS845-6L, HBLTS845-6R, NBLTD8-45, HBLTD8-45 and HBLUD8-45. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI 8-45 extruded brackets"


def _load(name, text=()):
    return {r["key"]: {k: (v if k in text else num(v)) for k, v in r.items()} for r in read_csv(DATA / name)}


TEXT = ("key", "design", "stem", "material", "surface", "screw", "nut", "alts", "page", "source", "status")
TYPES = _load("types.csv", TEXT)
FLANGE = _load("flange.csv", ("key", "source", "page", "status"))
TRIANGLE = _load("triangle.csv", ("key", "source", "page", "status"))
NEAR = _load("near.csv", ("key", "meant", "page"))
NOT_MADE = _load("not_made.csv", ("key", "stem", "page"))
REFUSED = _load("refused.csv", ("key", "why", "page"))
ALTERATIONS = _load("alterations.csv", ("key", "what", "page"))
STEMS = sorted({t["stem"] for t in TYPES.values()} | {t["stem"] for t in NOT_MADE.values()}, key=len, reverse=True)


@dataclass
class Bracket:
    code: str
    key: str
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
    if code in REFUSED:
        return f"{code}: {REFUSED[code]['why']}"
    page = f"(2019 US catalog p.{TYPES[base]['page']})"
    if not _alts(base):
        return f"{code}: no alteration is printed for {base} {page}"
    if alt in _alts(base):
        return ""
    return f"{code}: {alt} is not one printed alteration code of {base} {page}; printed, one per part number: {', '.join(_alts(base))}"


def _joined_to(code):
    wanted, found = code.replace("-", ""), ""
    for base in TYPES:
        for full in [base] + [f"{base}-{a}" for a in _alts(base)]:
            if full.replace("-", "") == wanted:
                found = full
    return found


def problem(code):
    """[(base, alteration)] of a valid code; raises ValueError with the reader's words otherwise."""
    for base in TYPES:
        if code == base:
            return base, ""
        if code.startswith(base + "-"):
            alt = code[len(base) + 1:]
            if wrong := alt_problem(base, alt):
                raise ValueError(wrong)
            return base, alt
    if meant := _joined_to(code):
        raise ValueError(f"{code}: did you mean {meant}?")
    for key, row in NEAR.items():
        meant = row["meant"]
        if code == key:
            raise ValueError(f"{code}: did you mean {meant.replace('|', ' or ')}?")
        if code.startswith(key + "-") and meant in TYPES and _alts(meant):
            alt = code[len(key) + 1:]
            if not alt_problem(meant, alt):
                raise ValueError(f"{code}: did you mean {meant}-{alt}?")
    for key, row in NOT_MADE.items():
        if code == key or code.startswith(key + "-"):
            raise ValueError(f"{code}: {key} is printed (2019 US catalog p.{row['page']}) but this generator does not make it")
    raise ValueError(f"`{code}` is not an ordering code of these {NAME}")


def parse(code: str, **opts) -> Bracket:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    if not any(text.startswith(s) for s in STEMS):
        raise ValueError(f"`{text}` is not an ordering code of these {NAME}")
    base, alt = problem(text)
    t = TYPES[base]
    return Bracket(code=text, key=base, design=t["design"], alteration=alt, material=t["material"], surface=t["surface"],
                   page=t["page"], source=t["source"], mass_g=float(t["mass_g"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HBLTSW8", "HBLDSWT8-45-SET"]:
        print(parse(c))
