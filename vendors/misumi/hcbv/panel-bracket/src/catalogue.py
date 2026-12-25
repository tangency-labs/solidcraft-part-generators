"""MISUMI panel brackets: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, "Panel Brackets", S1 p.2899 (steel and stainless
steel) and S2 p.2900 (aluminum). Codes: the printed part number, with -SET when the screws and nuts are ordered with it; HCBAL6-{L}, with -CTW45
or -MH after the length. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI panel brackets"
DESIGNS = ("bent", "angle", "long")


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
REFUSED = _load("refused.csv")
BENDS = _load("bends.csv")
SIZES = {key: row for design in DESIGNS for key, row in _load(design + ".csv").items()}
NUMBER = "|".join(sorted([*TYPES, *REFUSED], key=len, reverse=True))
PRINTED = re.compile(rf"^({NUMBER})(?:-([A-Z0-9][A-Z0-9-]{{0,19}}))?$")
# SolidCraft takes one separator between the part number and what follows; the hyphens before 45, SET and the length are part of the code.
JOINED = re.compile(rf"^({NUMBER})[ \-_/.]?([A-Z0-9][A-Z0-9-]{{0,19}})$")


@dataclass
class Bracket:
    code: str
    part_type: str
    design: str
    with_set: bool
    length: int                 # L, 0 for the brackets with fixed sizes
    cut45: bool
    middle: bool
    size: dict
    material: str
    surface: str
    page: str
    source: str
    mass_g: float


def page_of(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def near(typ, rest):
    """The listed code that differs from this one in its hyphens only, or ""."""
    squash = lambda code: code.replace("-", "")
    wanted = squash(typ + rest)
    for base in [typ, typ + "-45"] + ([typ[:-1]] if typ.endswith("S") else []):       # HCBA6SET reads as HCBA6S and ET
        if base not in TYPES:
            continue
        if base != typ and squash(base) == wanted:
            return base
        if squash(base + "-SET") == wanted:
            return base + "-SET"
    return ""


def suggest(code, typ, rest):
    if other := near(typ, rest):
        raise ValueError(f"{code}: did you mean {other}?")


def form_of(typ):
    return f"the code is {typ}-<L>, with -CTW45 or -MH after it, for example {typ}-500-CTW45 {page_of(typ)}"


def check_extra(typ, first, extra):
    """Refuses everything after the length but one printed alteration."""
    if extra in ("CTW45", "MH"):
        return
    base, page = f"{typ}-{first}", page_of(typ)
    if extra == "MW":
        why = f"did you mean {base}-MH?"
    elif extra in ("CTW45-MH", "MH-CTW45"):
        why = f"the page prints CTW45 or MH, not both {page}"
    elif extra == "SET":
        why = f"the screw and nut set is not listed for {typ} {page}; order {base} and the screws and nuts on their own"
    else:
        why = f"{extra} is not a printed alteration; printed: CTW45, MH {page}"
    raise ValueError(f"{base}-{extra}: {why}")


def read_long(typ, tail):
    """(length, alteration) of a bracket cut to length."""
    first, _, extra = tail.partition("-")
    if not re.fullmatch(r"[1-9][0-9]{0,3}", first) or tail.endswith("-"):
        raise ValueError(f"{typ}-{tail}: {form_of(typ)}")
    length, size = int(first), SIZES[typ]
    if not size["l_min"] <= length <= size["l_max"]:
        raise ValueError(f"{typ}-{tail}: L {length} is outside {size['l_min']} to {size['l_max']} mm {page_of(typ)}")
    if extra:
        check_extra(typ, first, extra)
    return length, extra


def check_tail(typ, tail):
    """Refuses everything after a part number with fixed sizes but the set."""
    if tail == "SET":
        return
    suggest(f"{typ}-{tail}", typ, tail)
    raise ValueError(f"{typ}-{tail}: {tail} is not a printed alteration; printed: SET {page_of(typ)}")


def parse(code: str, **opts) -> Bracket:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    printed = PRINTED.match(text)
    if not (m := printed or JOINED.match(text)):
        raise ValueError(f"`{text}` is not an ordering code of the {NAME}")
    typ, rest = m[1], m[2] or ""
    if typ in REFUSED:
        raise ValueError(f"{typ}: {REFUSED[typ]['why']}")
    kind = TYPES[typ]
    length, extra = 0, ""
    if kind["design"] == "long":
        if not printed or not rest:
            raise ValueError(f"{typ}{rest}: {form_of(typ)}")
        length, extra = read_long(typ, rest)
    elif not printed:
        suggest(typ + rest, typ, rest)
        raise ValueError(f"`{typ}{rest}` is not an ordering code of the {NAME}")
    elif rest:
        check_tail(typ, rest)
    return Bracket(code=text, part_type=typ, design=kind["design"], with_set=rest == "SET", length=length, cut45=extra == "CTW45", middle=extra == "MH",
                   size=SIZES[typ], material=kind["material"], surface=kind["surface"], page=str(kind["page"]), source=kind["source"], mass_g=kind["mass_g"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HCBV6-SET", "HCBAL6-500-CTW45"]:
        print(parse(c))
