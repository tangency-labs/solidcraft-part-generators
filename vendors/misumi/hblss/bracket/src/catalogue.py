"""MISUMI thin, block and plate brackets and reinforcement struts for HFS5 extrusions: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2700 "Thin Brackets" and p.2701
"Block Brackets / Brackets for Reinforcement / Plate Brackets". Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI 5 series brackets"
TEXT = ("key", "kind", "stem", "number", "shape", "name", "what", "why", "meant", "material", "surface", "screw", "nut", "alts", "page",
        "source", "status")


def _load(name):
    return {r["key"]: {k: (v if k in TEXT else num(v)) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
ALTERATIONS = _load("alterations.csv")
REFUSED = _load("refused.csv")
NEAR = _load("near.csv")
NOT_MADE = _load("not_made.csv")
ANGLE = _load("angle.csv")
BLOCK = _load("block.csv")
STRUT = _load("strut.csv")
PLATE = _load("plate.csv")
SCALED = {}
for _row in _load("scaled.csv").values():
    SCALED.setdefault(_row["shape"], {})[_row["name"]] = _row["value"]
STEMS = sorted({t["stem"] for t in TYPES.values()} | set(NEAR) | set(NOT_MADE), key=len, reverse=True)
DIGITS = set("0123456789")
# SolidCraft drops one separator other than the printed hyphen after the first field; the refusal then names the code with its hyphen.
SEPARATOR = re.compile(rf"^({'|'.join(STEMS)})[ _/.](?=[A-Z0-9])")


@dataclass
class Bracket:
    code: str
    key: str               # the ordering code without L and alteration
    kind: str              # angle, block, strut or plate
    shape: str             # the row of data/angle.csv, block.csv, strut.csv or plate.csv
    length: int            # L of a strut, else 0
    center_d: int          # DC of a plate, else 0
    alteration: str
    material: str
    surface: str
    page: str
    source: str


def whole(text):
    """A whole number as the catalog prints it: digits only, no leading zero."""
    return text != "" and set(text) <= DIGITS and not text.startswith("0") and len(text) <= 6


def page_of(base):
    return f"(2019 US catalog p.{TYPES[base]['page']})"


def alt_reason(base, alt):
    """Why the alteration is not offered for the bracket, or "" when it is. generator.rhai gives the same words."""
    if TYPES[base]["kind"] == "strut" and f"strut-{alt}" in REFUSED:
        return REFUSED[f"strut-{alt}"]["why"]
    if f"{base}-{alt}" in REFUSED:
        return REFUSED[f"{base}-{alt}"]["why"]
    alts = TYPES[base]["alts"].split("|")
    if alt in alts:
        return ""
    return (f"{alt} is not one printed alteration code of {base} {page_of(base)}; "
            f"printed, one per part number: {', '.join(alts)}")


def strut_reason(base, rest):
    row = STRUT[base]
    span = f"{row['l_min']:g} to {row['l_max']:g} mm in 1 mm steps"
    length, dash, alt = rest.partition("-")
    if not whole(length):
        return f"L {length} is not a whole number of mm; printed: {span} {page_of(base)}"
    if not row["l_min"] <= int(length) <= row["l_max"]:
        return f"L {length} mm is outside the printed range {span} {page_of(base)}"
    return alt_reason(base, alt) if dash else ""


def plate_reason(base, alt):
    row = PLATE[base]
    span = f"DC{row['dc_min']:g} to DC{row['dc_max']:g} in 1 mm steps"
    if alt.startswith("DC") and whole(alt[2:]):
        if row["dc_min"] <= int(alt[2:]) <= row["dc_max"]:
            return ""
        return f"DC {alt[2:]} mm is outside the printed range {span} {page_of(base)}"
    return f"{alt} is not a printed alteration of {base} {page_of(base)}; printed: {span}"


def reason(base, rest):
    """Why `base` followed by -`rest` is not offered, or "" when it is."""
    kind = TYPES[base]["kind"]
    if kind == "strut":
        return strut_reason(base, rest)
    return plate_reason(base, rest) if kind == "plate" else alt_reason(base, rest)


def _joined_to(code):
    """The real code that `code` is with its hyphens moved, or ""."""
    wanted = code.replace("-", "")
    for base, row in TYPES.items():
        head = base.replace("-", "")
        if not wanted.startswith(head):
            continue
        rest = wanted[len(head):]
        if row["kind"] == "strut" and len(rest) > 3:
            rest = rest[:3] + "-" + rest[3:]
        if rest == "" and row["kind"] != "strut":
            return base
        if rest != "" and reason(base, rest) == "":
            return f"{base}-{rest}"
    return ""


def _split(code):
    """(base, rest) of a valid code; raises ValueError with the reader's words otherwise."""
    for base, row in TYPES.items():
        if code == base:
            if row["kind"] == "strut":
                raise ValueError(f"{code}: L is missing; printed: {STRUT[base]['l_min']:g} to {STRUT[base]['l_max']:g} mm in 1 mm steps, "
                                 f"for example {base}-300 {page_of(base)}")
            return base, ""
        if code.startswith(base + "-"):
            rest = code[len(base) + 1:]
            meant = _joined_to(code)
            if wrong := reason(base, rest):
                raise ValueError(f"{code}: did you mean {meant}?" if meant else f"{code}: {wrong}")
            return base, rest
    if meant := _joined_to(code):
        raise ValueError(f"{code}: did you mean {meant}?")
    for key, row in NEAR.items():
        meant = row["meant"]
        if code == key:
            raise ValueError(f"{code}: did you mean {meant}?")
        if code.startswith(key + "-") and reason(meant, code[len(key) + 1:]) == "":
            raise ValueError(f"{code}: did you mean {meant}-{code[len(key) + 1:]}?")
    for key, row in NOT_MADE.items():
        if code == key or code.startswith(key + "-"):
            raise ValueError(f"{code}: {key} is {row['why']}")
    for stem in dict.fromkeys(t["stem"] for t in TYPES.values() if t["number"]):
        if code == stem or code.startswith(stem + "-"):
            bases = [k for k, t in TYPES.items() if t["stem"] == stem]
            raise ValueError(f"{code}: no printed extrusion number follows {stem}; printed: "
                             f"{', '.join(TYPES[k]['number'] for k in bases)} {page_of(bases[0])}")
    raise ValueError(f"`{code}` is not an ordering code of these {NAME}")


def parse(code: str, **opts) -> Bracket:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    if not any(text.startswith(s) for s in STEMS):
        raise ValueError(f"`{text}` is not an ordering code of these {NAME}")
    text = SEPARATOR.sub(r"\1", text)
    base, rest = _split(text)
    row = TYPES[base]
    length, center_d, alt, shape = 0, 0, rest, row["shape"]
    if row["kind"] == "strut":
        first, _, alt = rest.partition("-")
        length = int(first)
    elif row["kind"] == "plate" and rest:
        center_d, alt = int(rest[2:]), "DC"
    elif rest == "P":
        shape = f"{shape}-P"
    return Bracket(code=text, key=base, kind=row["kind"], shape=shape, length=length, center_d=center_d, alteration=alt,
                   material=row["material"], surface=row["surface"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HBLSS5", "HFBL5-2020-300", "HBLPL5-4040-DC12"]:
        print(parse(c))
