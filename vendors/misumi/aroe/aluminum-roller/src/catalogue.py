"""MISUMI aluminum rollers AROE: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, printed page 1156.
Code: AROE<D>-<L>-<d>-B<B>-P<P>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI AROE aluminum rollers"


def _load(name):
    return {str(r["key"]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
RANGES = _load("ranges.csv")

# The same shapes of code as the templates of the design: numbers without leading zeros, required hyphens, one separator after a letter.
N, S = r"([1-9][0-9]{0,3})", r"[ \-_/.]?"
TYPE = re.compile(r"^(AROE)(?:[ \-_/.](?=[0-9]))?([0-9].*)$", re.I)
WHOLE = re.compile(rf"^{N}-{N}-{N}-B{S}{N}-P{S}{N}$")
PLAIN = re.compile(rf"^{N}-{N}-{N}-{N}-{N}$")
LOOSE = re.compile(rf"^{N}-{N}-{N}{S}B{S}{N}{S}P{S}{N}$")


@dataclass
class Roller:
    code: str
    part_type: str
    row: str               # the configuration row of the design: D
    outer: int             # D
    length: int            # L
    seat: int              # d, the seat at both ends
    depth: int             # B, the depth of the seats
    through: int           # P, the bore between the seats
    material: str
    surface: str
    page: str
    source: str


def spell(typ, size, length, bore, seat, through):
    return f"{typ}{size}-{length}-{bore}-B{seat}-P{through}"


def range_fault(letter, value):
    row = RANGES[letter]
    if row["low"] <= int(value) <= row["high"]:
        return ""
    return f"{letter} {value} mm is outside the printed range {row['low']} to {row['high']} mm (2019 US catalog p.{row['page']})"


def limit_fault(letter, value, whole):
    """d is at most D - 5, P at most d - 2."""
    row = RANGES[letter]
    most = int(whole) - row["less"]
    if int(value) <= most:
        return ""
    return (f"{letter} {value} mm is too large for {row['of']} {whole} mm: {letter} is at most {row['of']} - {row['less']}, {most} mm "
            f"(2019 US catalog p.{row['page']})")


def problem(typ, size, length, bore, seat, through):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    if size not in SIZES:
        fault = f"D {size} mm is not listed (2019 US catalog p.{TYPES[typ]['page']}); listed: {', '.join(SIZES)}"
    else:
        fault = (range_fault("L", length) or range_fault("d", bore) or limit_fault("d", bore, size) or range_fault("B", seat)
                 or range_fault("P", through) or limit_fault("P", through, bore))
    return f"{spell(typ, size, length, bore, seat, through)}: {fault}" if fault else ""


def _unknown(text):
    return f"`{text}` is not a {NAME} ordering code"


def parse(code: str, **opts) -> Roller:
    if opts:
        raise ValueError("MISUMI rollers have no order options")
    text = code.strip()
    m = TYPE.match(text)
    if not m:
        raise ValueError(_unknown(text.upper()))
    typ, rest = m[1].upper(), m[2].upper()
    if whole := WHOLE.match(rest):
        if message := problem(typ, *whole.groups()):
            raise ValueError(message)
        size, length, bore, seat, through = map(int, whole.groups())
        kind = TYPES[typ]
        return Roller(code=spell(typ, *whole.groups()), part_type=typ, row=str(size), outer=size, length=length, seat=bore, depth=seat,
                      through=through, material=kind["material"], surface=kind["surface"], page=str(kind["page"]), source=kind["source"])
    for shape, b, p in ((PLAIN, "-", "-"), (LOOSE, "B", "P")):          # a letter or a hyphen is missing
        if found := shape.match(rest):
            size, length, bore, seat, through = found.groups()
            run = f"{typ}{size}-{length}-{bore}{b}{seat}{p}{through}"
            if problem(typ, *found.groups()):
                raise ValueError(_unknown(run))
            raise ValueError(f"{run}: did you mean {spell(typ, *found.groups())}?")
    raise ValueError(_unknown(typ + rest))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["AROE30-100-24-B6-P22"]:
        print(parse(c))
