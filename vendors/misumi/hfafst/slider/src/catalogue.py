"""MISUMI sliders for aluminum extrusions: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, S1 p.2909. Codes: the printed part number, type and
number in one word. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "these MISUMI sliders"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


SLIDERS = _load("sliders.csv")
TYPES = _load("types.csv")
REFUSED = _load("refused.csv")
SCALED = {r["shape"]: r["value"] for r in _load("scaled.csv").values()}       # key_c, the web corners of HFAFSTB
NUMBER = "|".join(sorted([*SLIDERS, *REFUSED], key=len, reverse=True))
CODE = re.compile(rf"^({NUMBER})(?:[ \-_/.]?([A-Z0-9][A-Z0-9-]{{0,19}}))?$")   # SolidCraft takes one separator behind the part number


@dataclass
class Slider:
    code: str
    design: str                 # "key" or "tee"
    size: dict
    web_c: float                # scaled chamfer of the web corners, 0 where it is printed


def parse(code: str, **opts) -> Slider:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    m = CODE.match(text)
    if not m:
        raise ValueError(f"`{text}` is not an ordering code of {NAME}")
    typ, rest = m[1], m[2]
    if typ in REFUSED:
        raise ValueError(f"{typ}: {REFUSED[typ]['why']}")
    if rest:
        raise ValueError(f"{typ}{rest} is written in one word, without a hyphen or a space" if typ + rest in SLIDERS else f"`{typ}{rest}` is not an ordering code of {NAME}")
    return Slider(code=typ, design=SLIDERS[typ]["design"], size=SLIDERS[typ], web_c=SCALED.get(typ, 0))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HFAFSTA6", "HFAFSTB8L"]:
        print(parse(c))
