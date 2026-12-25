"""MISUMI sheet metal plates and brackets for the HFS6 series: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, "Sheet Metal Plates, HFS6 Series",
S1 pp.2754 and 2755. Code: the printed part number, with -SET when the screws and nuts are ordered with it.
Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI HFS6 sheet metal plates and brackets"
DESIGNS = ("strip", "corner", "gusset", "tee", "cross", "angle", "brace")


def _load(name, key="key"):
    return {r[key]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
REFUSED = _load("refused.csv")
SIZES = {key: row for design in DESIGNS for key, row in _load(design + ".csv").items()}
NUMBER = "|".join(sorted([*TYPES, *REFUSED], key=len, reverse=True))
PRINTED = re.compile(rf"^({NUMBER})(?:-([A-Z0-9][A-Z0-9-]{{0,19}}))?$")
# SolidCraft takes one separator between the part number and what follows; the hyphens before 50 and SET are part of the code.
JOINED = re.compile(rf"^({NUMBER})[ \-_/.]?([A-Z0-9][A-Z0-9-]{{0,19}})$")


@dataclass
class Bracket:
    code: str
    part_type: str
    design: str
    with_set: bool
    size: dict
    material: str
    surface: str
    page: str
    source: str
    mass_g: float


def unknown(code):
    return ValueError(f"`{code}` is not an ordering code of the {NAME}")


def page_of(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def near(typ, rest):
    """The listed code that differs from this one in its hyphens only, or ""."""
    squash = lambda code: code.replace("-", "")
    for base in (typ, typ + "-50"):
        if base not in TYPES:
            continue
        if base != typ and squash(base) == squash(typ + rest):
            return base
        if TYPES[base]["set"] == "yes" and squash(base + "-SET") == squash(typ + rest):
            return base + "-SET"
    return ""


def suggest(code, typ, rest):
    if other := near(typ, rest):
        raise ValueError(f"{code}: did you mean {other}?")


def check_tail(typ, tail):
    """Refuses everything after the part number but the set of a part the set is listed for."""
    code, offered = f"{typ}-{tail}", TYPES[typ]["set"] == "yes"
    if tail == "SET" and offered:
        return
    if tail == "SET":
        raise ValueError(f"{code}: the screw and nut set is not listed for {typ} {page_of(typ)}; order {typ} and the screws and nuts on their own")
    suggest(code, typ, tail)
    printed = "printed: SET" if offered else f"no alteration is printed for {typ}"
    raise ValueError(f"{code}: {tail} is not a printed alteration; {printed} {page_of(typ)}")


def parse(code: str, **opts) -> Bracket:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    printed = PRINTED.match(text)
    if not (m := printed or JOINED.match(text)):
        raise unknown(text)
    typ, rest = m[1], m[2] or ""
    if typ in REFUSED:
        raise ValueError(f"{typ}: {REFUSED[typ]['why']}")
    if not printed:
        suggest(typ + rest, typ, rest)
        raise unknown(typ + rest)
    if rest:
        check_tail(typ, rest)
    kind = TYPES[typ]
    return Bracket(code=text, part_type=typ, design=kind["design"], with_set=rest == "SET", size=SIZES[typ], material=kind["material"],
                   surface=kind["surface"], page=str(kind["page"]), source=kind["source"], mass_g=kind["mass_g"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HPTSS6", "HPTLD6-50-SET"]:
        print(parse(c))
