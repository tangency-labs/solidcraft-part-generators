"""MISUMI post holders for aluminum extrusions: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, S1 p.2914. Codes: the printed type and number, a hyphen
and the post diameter D. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "these MISUMI post holders"
PAGE = "(2019 US catalog p.2914)"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


HOLDERS = _load("holders.csv")
TYPES = _load("types.csv")
REFUSED = _load("refused.csv")
NUMBER = "|".join(sorted([*TYPES, *REFUSED], key=len, reverse=True))
PRINTED = re.compile(rf"^({NUMBER})(?:-([A-Z0-9][A-Z0-9-]{{0,19}}))?$")
JOINED = re.compile(rf"^({NUMBER})[ \-_/.]?([A-Z0-9][A-Z0-9-]{{0,19}})$")      # SolidCraft takes one separator between the part number and what follows


@dataclass
class Holder:
    code: str
    part_type: str
    design: str                 # "cross": the post lies across the extrusion, "along": along it
    size: dict


def posts(typ):
    return TYPES[typ]["posts"].split("|")


def parse(code: str, **opts) -> Holder:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    printed = PRINTED.match(text)
    if not (m := printed or JOINED.match(text)):
        raise ValueError(f"`{text}` is not an ordering code of {NAME}")
    typ, rest = m[1], m[2] or ""
    if typ in REFUSED:
        raise ValueError(f"{typ}: {REFUSED[typ]['why']}")
    if not printed:
        raise ValueError(f"{typ}{rest}: did you mean {typ}-{rest}?" if rest in posts(typ) else f"`{typ}{rest}` is not an ordering code of {NAME}")
    if not rest:
        raise ValueError(f"{typ}: the post diameter D must follow, printed: {', '.join(posts(typ))} {PAGE}")
    if rest not in posts(typ):
        raise ValueError(f"{text}: D {rest} is not printed for {typ}; printed: {', '.join(posts(typ))} {PAGE}")
    return Holder(code=text, part_type=typ, design=TYPES[typ]["design"], size=HOLDERS[text])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["LCSA6-10", "LCSBN5-8"]:
        print(parse(c))
