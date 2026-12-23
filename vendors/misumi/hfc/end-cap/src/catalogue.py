"""MISUMI press-in extrusion end caps of the 5 series (HFC5, HFC30A5, HFC45A5, HFC60A5, HFCR5): ordering-code parser and catalog values.

Source (every number is in data/*.csv): S1, MISUMI FA catalog 2019 US, p.2721 "Extrusion End Caps" (the drawings of the twelve caps,
the part number table with the colors and the applicable extrusions, and the part number example HFC30A5-B).
Code: HFC5-<size>-<color>, HFC<angle>A5-<color>, HFCR5-2020-<color>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI extrusion end cap"
PAGE = "(2019 US catalog p.2721)"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv")
COLORS = _load("colors.csv")
ANGLED = [k for k, r in SIZES.items() if r["shape"] == "angle"]
NUMBERS = [k.split("-")[1] for k in SIZES if k.startswith("HFC5-")]
TEXT = re.compile(r"^(?:(HFC5|HFCR5)-([A-Z0-9]{1,12})(?:-([A-Z0-9]{1,8}))?|(HFC(?:30|45|60)A5)(?:-([A-Z0-9]{1,8}))?"
                  r"|(HFC(?:30|45|60)A5|HFC5|HFCR5)([A-Z0-9]{1,12})(?:-([A-Z0-9]{1,8}))?)$", re.I)


@dataclass
class Cap:
    code: str
    key: str
    color: str
    color_name: str
    extrusion: str
    size: dict
    material: str = "Polyamide"
    page: str = "2721"
    source: str = "S1"


def _unknown(text):
    return f"`{text}` is not a {NAME} ordering code"


def problem(key, color):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = key + (f"-{color}" if color else "")
    family, _, number = key.partition("-")
    if key not in SIZES:
        if family == "HFCR5":
            return f"{name}: the only R cap listed is HFCR5-2020 {PAGE}"
        if number == "2080":
            return f"{name}: no 2080 cap is listed; the page says to use two HFC5-2040 on HFS5-2080 {PAGE}"
        return f"{name}: size {number} is not listed {PAGE}; listed: {', '.join(NUMBERS)}"
    if not color:
        return f"{name}: the color is part of the code: {key}-B (black) or {key}-S (light gray) {PAGE}"
    if color not in COLORS:
        return f"{name}: color {color} is not listed {PAGE}; listed: B (black), S (light gray)"
    return ""


def parse(code: str, **opts) -> Cap:
    if opts:
        raise ValueError("MISUMI extrusion end caps have no order options")
    text = code.strip().upper()
    if not (m := TEXT.match(text)):
        raise ValueError(_unknown(text))
    family, number, color, angled, angled_color, stem, joined, joined_color = m.groups()
    if stem:                                               # a hyphen is missing
        for letter in COLORS:
            rest = joined[:-1]
            key = stem if stem in ANGLED else f"{stem}-{rest}"
            whole = joined == letter if stem in ANGLED else joined == rest + letter
            if not joined_color and whole and key in SIZES:
                raise ValueError(f"{text}: did you mean {key}-{letter}?")
        key = f"{stem}-{joined}"
        if stem not in ANGLED and key in SIZES:
            raise ValueError(f"{text}: did you mean {key}-{joined_color or 'B'}?")
        raise ValueError(_unknown(text))
    if angled:
        key, color = angled, angled_color
    else:
        key = f"{family}-{number}"
        if number[-1] in COLORS and f"{family}-{number[:-1]}" in SIZES and not color:
            raise ValueError(f"{text}: did you mean {family}-{number[:-1]}-{number[-1]}?")
    color = color or ""
    if message := problem(key, color):
        raise ValueError(message)
    size = SIZES[key]
    return Cap(code=f"{key}-{color}", key=key, color=color, color_name=COLORS[color]["color"], extrusion=size["extrusion"], size=size)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HFC30A5-B", "HFC5-2020-S"]:
        print(parse(c))
