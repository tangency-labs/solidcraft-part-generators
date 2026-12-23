"""MISUMI one-slot extruded brackets for HFS5 extrusions: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2696 and p.2697 "Extruded
Brackets for 1 Slot". Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI 5 series extruded brackets"


def _load(name, text=()):
    return {r["key"]: {k: (v if k in text else num(v)) for k, v in r.items()} for r in read_csv(DATA / name)}


TEXT = ("key", "design", "stem", "material", "surface", "screw", "nut", "alts", "page", "source", "status")
TYPES = _load("types.csv", TEXT)
THICK = _load("thick.csv", ("key", "source", "page", "status"))
ULTRA = _load("ultra.csv", ("key", "source", "page", "status"))
NEAR = _load("near.csv", ("key", "meant", "page", "source", "status"))
REFUSED = _load("refused.csv", ("key", "why", "page", "source", "status"))
ALTERATIONS = _load("alterations.csv", ("key", "what", "page", "source", "status"))
BASES = sorted(TYPES, key=len, reverse=True)
STEMS = sorted({t["stem"] for t in TYPES.values()} | set(NEAR), key=len, reverse=True)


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
    for base in BASES:
        for full in [base] + [f"{base}-{a}" for a in _alts(base)]:
            if full.replace("-", "") == wanted:
                found = full
    return found


def problem(code):
    """(base, alteration) of a valid code; raises ValueError with the reader's words otherwise."""
    if code in TYPES:
        return code, ""
    for base in BASES:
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
            raise ValueError(f"{code}: did you mean {meant}?")
        if code.startswith(key + "-"):
            alt = code[len(key) + 1:]
            full = f"{meant}-{alt}"
            if full in TYPES or (_alts(meant) and not alt_problem(meant, alt)):
                raise ValueError(f"{code}: did you mean {full}?")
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
                   page=str(int(float(t["page"]))), source=t["source"], mass_g=float(t["mass_g"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HBLTS5", "HBKUS5-C"]:
        print(parse(c))
