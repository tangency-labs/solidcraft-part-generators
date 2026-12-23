"""MISUMI universal joints (UNKA single, UNKW double): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1130. Public catalog page only;
no MISUMI CAD. The joint is drawn straight. Its axis is X, x = 0 is the left end face of the drawing, +Z is up on the page and -Y
faces the reader of the front view.
"""
from __future__ import annotations
import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI universal joints"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


SIZES = _load("sizes.csv")
COVER = _load("cover.csv")
TYPES = _load("types.csv")
TAP = _load("tap.csv")
SHAPE = re.compile(r"[0-9]{1,3}")


@dataclass
class Joint:
    code: str
    part_type: str
    joints: int
    d: float
    D: float
    length: float         # L of a single joint, LD of a double joint
    A: float              # between the two joint centers; 0 for a single joint
    ell: float            # end face to the nearest joint center
    C: float              # bore depth at each end
    E: float              # end face to the set screws
    b: float
    t: float              # from the corner of keyway wall and bore to the keyway floor
    M: str
    drill: float
    material: str
    source: str = "S1"
    page: str = "1130"

    @property
    def floor(self):
        """Distance of the keyway floor from the axis."""
        return math.sqrt(self.d ** 2 / 4 - self.b ** 2 / 4) + self.t


def parse(code: str, **opts) -> Joint:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    typ = next((t for t in ("UNKA", "UNKW", "CSC") if text.startswith(t)), None)
    if typ is None:
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    rest = text[len(typ):]
    if rest[:1] in (" ", "-", "_", "/", "."):       # SolidCraft takes one separator after the type
        rest = rest[1:]
        text = typ + rest
    if not SHAPE.fullmatch(rest):
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    if rest not in SIZES:
        bare = rest.lstrip("0")
        if bare in SIZES:
            raise ValueError(f"{text}: did you mean {typ}{bare}?")
        raise ValueError(f"{text}: d {rest} is not listed for {typ}; listed: {', '.join(SIZES)} (2019 US catalog p.1130)")
    if typ == "CSC":
        raise ValueError(f"{text}: the rubber cover is not made here: 2019 US p.1130 prints only its outside diameter KC "
                         f"({COVER[rest]['KC']} for d {rest}), not its length or its openings")
    row, kind = SIZES[rest], TYPES[typ]
    double = kind["joints"] == "2"
    n = {k: float(row[k]) for k in ("d", "D", "ell", "C", "E", "b", "t")}
    return Joint(code=typ + rest, part_type=typ, joints=int(kind["joints"]), length=float(row["LD" if double else "L"]),
                 A=float(row["A"]) if double else 0.0, M=row["M"], drill=float(TAP[row["M"]]["drill"]),
                 material=kind["material"], **n)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["UNKA16", "UNKW20"]:
        print(parse(c))
