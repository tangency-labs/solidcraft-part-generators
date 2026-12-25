"""MISUMI anchor stands for aluminum extrusions: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, S1 p.2934. Codes: the printed part number,
with -SET when the set screws are ordered with it. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "these MISUMI anchor stands"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


STANDS = _load("stands.csv")
TYPES = _load("types.csv")
REFUSED = _load("refused.csv")
NUMBER = "|".join(sorted([*STANDS, *REFUSED], key=len, reverse=True))
PRINTED = re.compile(rf"^({NUMBER})(?:-([A-Z0-9][A-Z0-9-]{{0,19}}))?$")
JOINED = re.compile(rf"^({NUMBER})[ \-_/.]?([A-Z0-9][A-Z0-9-]{{0,19}})$")      # SolidCraft takes one separator between the part number and what follows


@dataclass
class Stand:
    code: str
    part_type: str
    set_code: str               # "SET" or ""
    size: dict
    mass_g: int

    @property
    def tube_v(self):           # the square tubes have W on both sides
        return self.size["tube_v"] or self.size["tube_w"]


def refuse_joined(typ, rest):
    """A part number with something behind it but no hyphen between them."""
    raise ValueError(f"{typ}{rest}: did you mean {typ}-SET?" if rest == "SET" else f"`{typ}{rest}` is not an ordering code of {NAME}")


def parse(code: str, **opts) -> Stand:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    printed = PRINTED.match(text)
    if not (m := printed or JOINED.match(text)):
        raise ValueError(f"`{text}` is not an ordering code of {NAME}")
    typ, rest = m[1], m[2] or ""
    if printed and len(rest) > 4 and (stand := f"{typ}-{rest[:4]}") in STANDS:      # HFTANK6-3030SET is read as HFTANK6 and 3030SET
        refuse_joined(stand, rest[4:])
    if typ in REFUSED:
        raise ValueError(f"{typ}: {REFUSED[typ]['why']}")
    if not printed:
        refuse_joined(typ, rest)
    if rest not in ("", "SET"):
        raise ValueError(f"{text}: {rest} is not a printed alteration; printed: SET, the set screws (2019 US catalog p.2934)")
    return Stand(code=text, part_type=typ, set_code=rest, size=STANDS[typ], mass_g=TYPES[typ]["mass_g"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HFTANK6-3030", "HFTANM8-4080-SET"]:
        print(parse(c))
