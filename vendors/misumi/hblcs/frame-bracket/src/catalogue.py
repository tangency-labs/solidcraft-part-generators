"""MISUMI corner blind brackets and 45 / 135 degree angled brackets: ordering-code parser and catalog dimensions.

Every number is in data/*.csv, each row citing sources.toml: S1, MISUMI FA catalog 2019 US, p.2702 "Angled Brackets" and p.2703
"Corner Blind Brackets" (5 series); S2, p.2750 (6 series). Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import re

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI corner blind and angled brackets"
CITED = ("key", "source", "page", "status")


def _load(name, *text):
    return {r["key"]: {k: (v if k in CITED + text else num(v)) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv", "design", "config", "stem", "material", "surface", "screw", "nut", "alts")
BLIND = _load("blind.csv", "thread")
ANGLE = _load("angle.csv")
SCALED = {k: r["value"] for k, r in _load("scaled.csv", "what").items()}
TAP = _load("tap.csv")
NEAR = _load("near.csv", "meant")
NOT_MADE = _load("not_made.csv", "full", "why")
REFUSED = _load("refused.csv", "why")
ALTERATIONS = _load("alterations.csv", "what")
STEMS = ("SHBLBC", "HBLBC", "HBLCS", "HBLCD", "HBL45T", "HBL135T")
SHAPES = {"hblcs-blind-corner": "blind", "hblcs-angle-45": "45", "hblcs-angle-135": "135"}


@dataclass
class Bracket:
    code: str
    key: str
    design: str
    shape: str          # blind, 45 or 135
    size: str           # the row of BLIND (5, 6) or ANGLE (45S ...)
    legs: int           # 2 or 3 on a corner blind bracket, 0 on an angled one
    alteration: str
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
    return f"{code}: {alt} is not one printed alteration code of {base} {page}; the page writes one alteration after the part number, from: {', '.join(_alts(base))}"


def _joined_to(code):
    wanted, found = code.replace("-", ""), ""
    for base in TYPES:
        for full in [base] + [f"{base}-{a}" for a in _alts(base)]:
            if full.replace("-", "") == wanted:
                found = full
    return found


def _near(code):
    """The refusal for a code that begins like a printed one, or ""."""
    for key, row in NEAR.items():
        meant = row["meant"]
        if code == key:
            return f"{code}: did you mean {meant.replace('|', ' or ')}?"
        if code.startswith(key + "-") and meant in TYPES and _alts(meant):
            alt = code[len(key) + 1:]
            if not alt_problem(meant, alt):
                return f"{code}: did you mean {meant}-{alt}?"
    for key, row in NEAR.items():
        if code.startswith(key):
            return f"{code} is not in the tables of these catalog pages; {key} is printed as {row['meant'].replace('|', ' and ')}"
    return ""


def problem(code):
    """(base, alteration) of a valid code; raises ValueError with the reader's words otherwise."""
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
    if wrong := _near(code):
        raise ValueError(wrong)
    for key, row in NOT_MADE.items():
        if code == key or code.startswith(key + "-"):
            raise ValueError(f"{code}: the corner bracket set {row['full']} (2019 US catalog p.{row['page']}) is not made: {row['why']}")
    raise ValueError(f"`{code}` is not an ordering code of these {NAME}")


def parse(code: str, **opts) -> Bracket:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    stem = next((s for s in STEMS if text.startswith(s)), None)
    if stem is None:
        raise ValueError(f"`{text}` is not an ordering code of these {NAME}")
    # SolidCraft drops one separator other than the hyphen between the two fields of the code template
    text = re.sub(f"^{stem}[ _./](?=[A-Z0-9])", stem, text)
    base, alt = problem(text)
    t = TYPES[base]
    shape = SHAPES[t["design"]]
    return Bracket(code=text, key=base, design=t["design"], shape=shape,
                   size=base[-1] if shape == "blind" else shape + t["config"],
                   legs={"A": 2, "B": 3}[t["config"][0]] if shape == "blind" else 0,
                   alteration=alt, page=t["page"], source=t["source"], mass_g=float(t["mass_g"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HBLBCA5", "HBL45TS5-SET"]:
        print(parse(c))
