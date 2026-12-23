"""MISUMI stainless round wire compression springs UL and UTT: ordering-code reader and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2540 (drawings, UL table) and
p.2541 (UTT table). Code: <type><D>-<L>, D the outside diameter and L the free length. Public catalog pages only; no MISUMI CAD.

The page prints no number of turns. It is derived from two printed values of the same row and the printed kind of end (closed; both ends
ground, or not ground): a closed and ground spring of n turns is n x d long when solid, one that is not ground (n + 1) x d.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI UL and UTT round wire spring"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
ENDS = _load("ends.csv")
RULES = {k: r["value"] for k, r in _load("drawing.csv").items()}
# One separator may stand between the type and D.
CODE = re.compile(r"^(UTT|UL)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I | re.A)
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
    deflection: int        # F max
    load: float            # N max
    ground: bool           # both ends ground on the real part (not drawn)
    turns: float           # derived: solid / d, less 1 when the ends are not ground
    pitch: float           # (L - d) / turns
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
    page = f"(2019 US catalog p.{'2540' if typ == 'UL' else '2541'})"
    diameters = listed(typ, "D")
    if int(d) not in diameters:
        text = f"{name}: D {d} mm is not offered as {typ} {page}; offered: {', '.join(map(str, diameters))}"
        other = "UTT" if typ == "UL" else "UL"
        if f"{other}{d}-{length}" in SIZES:
            text += f"; {other}{d}-{length} is offered"
        return text
    if f"{typ}{d}-{length}" not in SIZES:
        return (f"{name}: L {length} mm is not listed for D {d} mm {page}; listed: "
                f"{', '.join(map(str, listed(typ, 'L', D=int(d))))}")
    return ""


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
        base = f"{typ}{d}-{length}"
        if message := size_problem(typ, whole, d, length):
            raise ValueError(message)
        if extra == "LKC":
            raise ValueError(f"{whole}: the alteration LKC, a tighter length and spring constant tolerance, is printed "
                             f"(2019 US catalog p.{'2540' if typ == 'UL' else '2541'}) but not modeled; without it: {base}")
        if extra:
            raise ValueError(f"{whole}: {extra} is not a printed option (2019 US catalog p.2540); without it: {base}")
        return _spring(typ, base)

    return hyphen.parse(typ + rest, read, NotPrinted)


def _spring(typ, key):
    r = SIZES[key]
    turns = r["solid"] / r["d"] - ENDS[r["ground"]]["solid_wires_over_turns"]
    return Spring(code=key, part_type=typ, outer_d=r["D"], length=r["L"], wire_d=r["d"], solid=r["solid"], deflection=r["deflection"],
                  load=r["load"], ground=r["ground"] == "yes", turns=turns, pitch=(r["L"] - r["d"]) / turns,
                  material=TYPES[typ]["material"], page=str(r["page"]), source=r["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["UL16-80", "UTT16-80"]:
        print(parse(c))
