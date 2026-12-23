"""MISUMI round wire compression springs, outside diameter selectable, WF, WL, WT and WM: ordering-code reader and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, S1 pp.2530 (WL) and 2531 (WF), S2 pp.2532
(WM) and 2533 (WT). Code: <type><D>-<L>, D the outside diameter and L the free length. Public catalog pages only; no MISUMI CAD.

The pages print no number of turns. The turns drawn are appearance: the printed solid length over the printed wire, less one for a length
with an asterisk.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI WF, WL, WT and WM round wire spring"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
ENDS = _load("ends.csv")
RULES = {k: r["value"] for k, r in _load("drawing.csv").items()}
PAGES = {k: r["size_page"] for k, r in TYPES.items()}         # one size table, on one page, for each type
# One separator may stand between the type and D.
CODE = re.compile(r"^(W[FLTM])(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I | re.A)
REST = re.compile(r"^([1-9][0-9]{0,2})-([1-9][0-9]{0,2})(?:-([A-Z0-9.]{1,6}))?$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Spring:
    code: str
    part_type: str
    outer_d: int           # D, outside of the coil
    length: int            # L, free length
    wire_d: float          # d
    solid: float           # printed solid length, for reference
    deflection: float      # F max, printed for each size
    load: float            # N max
    mark: str              # star (asterisk), paren (L in parentheses) or none
    turns: float           # appearance: solid / d, less 1 for an asterisk
    material: str
    page: str
    source: str


def listed(typ, column, **where):
    out = []
    for r in SIZES.values():
        if r["type"] == typ and all(r[k] == v for k, v in where.items()) and r[column] not in out:
            out.append(r[column])
    return out


def size_problem(typ, name, d, length):
    """Why the catalog does not offer the size, or "". generator.rhai gives the same words."""
    if f"{typ}{d}-{length}" in SIZES:
        return ""
    page = f"(2019 US catalog p.{PAGES[typ]})"
    diameters = listed(typ, "D")
    if int(d) not in diameters:
        text = f"{name}: D {d} mm is not offered as {typ} {page}; offered: {', '.join(map(str, diameters))}"
    else:
        text = f"{name}: L {length} mm is not listed for D {d} mm {page}; listed: {', '.join(map(str, listed(typ, 'L', D=int(d))))}"
    others = [f"{other}{d}-{length}" for other in TYPES if f"{other}{d}-{length}" in SIZES]
    return text + (f"; this size in other types: {', '.join(others)}" if others else "")


def parse(code: str, **opts) -> Spring:
    if opts:
        raise ValueError("MISUMI round wire springs have no order options")
    text = code.strip()
    m = CODE.match(text)
    if not m:
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()

    def read(whole):
        """`whole` is the type and the rest; the type is known."""
        parts = REST.match(whole[len(typ):])
        if not whole.startswith(typ) or not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        d, length, extra = parts.groups("")
        if message := size_problem(typ, whole, d, length):
            raise ValueError(message)
        base = f"{typ}{d}-{length}"
        if extra:
            raise ValueError(f"{whole}: {extra} is not a printed option (2019 US catalog pp.2530 to 2533); without it: {base}")
        return _spring(typ, base)

    return hyphen.parse(typ + rest, read, NotPrinted)


def _spring(typ, key):
    r = SIZES[key]
    return Spring(code=key, part_type=typ, outer_d=r["D"], length=r["L"], wire_d=r["d"], solid=r["solid"], deflection=r["deflection"],
                  load=r["load"], mark=r["mark"], turns=r["solid"] / r["d"] - ENDS[r["mark"]]["solid_wires_over_turns"],
                  material=TYPES[typ]["material"], page=str(r["page"]), source=r["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["WF13-60", "WT13-60"]:
        print(parse(c))
