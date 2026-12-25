"""MISUMI thin, block and plate brackets for HFS8, HFS8-45 and HFS6 extrusions: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, S1 pp.2748 and 2749, S2 pp.2786 and 2787, S3 p.2788,
S4 pp.2824 and 2825. Codes: the printed part number, with one set code (-SET ...) on thin and block brackets or -DC{diameter} on plate brackets.
Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "these MISUMI thin, block and plate brackets"
DESIGNS = ("thin", "block", "plate")
SPAN = "DC10 to DC20 in 1 mm steps"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
REFUSED = _load("refused.csv")
SIZES = {key: row for design in DESIGNS for key, row in _load(design + ".csv").items()}
SCALED = {}
for _row in _load("scaled.csv").values():
    SCALED.setdefault(_row["shape"], {})[_row["name"]] = _row["value"]
NUMBER = "|".join(sorted([*TYPES, *REFUSED], key=len, reverse=True))
PRINTED = re.compile(rf"^({NUMBER})(?:-([A-Z0-9][A-Z0-9-]{{0,19}}))?$")
# SolidCraft takes one separator between the part number and what follows; the hyphens before 45, 5050, SET and DC are part of the code.
JOINED = re.compile(rf"^({NUMBER})[ \-_/.]?([A-Z0-9][A-Z0-9-]{{0,19}})$")


@dataclass
class Bracket:
    code: str
    part_type: str
    design: str
    set_code: str               # SET, SST ... of a thin or block bracket, "" without
    center_d: int               # DC of a plate bracket, 0 without
    size: dict
    scaled: dict
    material: str
    surface: str
    page: str
    source: str
    mass_g: int


def page_of(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def alterations(typ):
    return TYPES[typ]["alts"].split("|")


def near(typ, rest):
    """The listed code that differs from this one in its hyphens only, or ""."""
    wanted = (typ + rest).replace("-", "")
    for base in (typ, typ + "-45"):
        if base not in TYPES or not wanted.startswith(head := base.replace("-", "")):
            continue
        tail = wanted[len(head):]
        if tail == "":
            return base
        if tail in alterations(base):
            return f"{base}-{tail}"
    return ""


def center_of(tail):
    """12 of DC12, None when it is written in another way."""
    found = re.fullmatch(r"DC([1-9][0-9]{0,3})", tail)
    return int(found[1]) if found else None


def in_range(size):
    return size is not None and 10 <= size <= 20


def check_set(typ, tail):
    """Refuses everything after a thin or block bracket but one printed set."""
    if tail in alterations(typ):
        return
    code = f"{typ}-{tail}"
    if other := near(typ, tail):
        raise ValueError(f"{code}: did you mean {other}?")
    raise ValueError(f"{code}: {tail} is not a printed alteration; printed, one per part number: {', '.join(alterations(typ))} {page_of(typ)}")


def check_center(typ, tail):
    """Refuses everything after a plate bracket but DC10 to DC20."""
    size = center_of(tail)
    if in_range(size):
        return
    if size is not None:
        raise ValueError(f"{typ}-{tail}: DC {size} mm is outside {SPAN} {page_of(typ)}")
    raise ValueError(f"{typ}-{tail}: {tail} is not a printed alteration; printed: {SPAN} {page_of(typ)}")


def refuse_joined(typ, rest):
    """A part number with something behind it but no hyphen between them."""
    plate = TYPES[typ]["design"] == "plate"
    other = (f"{typ}-{rest}" if in_range(center_of(rest)) else "") if plate else near(typ, rest)
    raise ValueError(f"{typ}{rest}: did you mean {other}?" if other else f"`{typ}{rest}` is not an ordering code of {NAME}")


def parse(code: str, **opts) -> Bracket:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    printed = PRINTED.match(text)
    if not (m := printed or JOINED.match(text)):
        raise ValueError(f"`{text}` is not an ordering code of {NAME}")
    typ, rest = m[1], m[2] or ""
    if printed and len(rest) > 4 and (plate := f"{typ}-{rest[:4]}") in TYPES:       # HBLPL6-5050DC12 is read as HBLPL6 and 5050DC12
        refuse_joined(plate, rest[4:])
    if typ in REFUSED:
        raise ValueError(f"{typ}: {REFUSED[typ]['why']}")
    if not printed:
        refuse_joined(typ, rest)
    kind = TYPES[typ]
    plate = kind["design"] == "plate"
    if rest:
        (check_center if plate else check_set)(typ, rest)
    return Bracket(code=text, part_type=typ, design=kind["design"], set_code="" if plate else rest, center_d=center_of(rest) or 0, size=SIZES[typ],
                   scaled=SCALED.get(typ, {}), material=kind["material"], surface=kind["surface"], page=str(kind["page"]), source=kind["source"],
                   mass_g=kind["mass_g"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HBLSS8-45-SET", "HBLBL8", "HBLPL6-5050-DC12"]:
        print(parse(c))
