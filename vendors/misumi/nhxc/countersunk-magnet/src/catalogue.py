"""MISUMI countersunk neodymium magnets: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2477, "Magnets, Countersunk".
Code: <type><A>-<T>, for example NHXCC8-3. NHXCC and NHXCCH are round, NHXCS and NHXCSH square; the H types are the heat-resistant
grade. Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the same codes with the same words.

Posture: the axis is Z, the S face at z = 0 and the countersunk N face at z = T.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as hyphen_parse
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
SIZES = {r["key"]: r for r in read_csv(DATA / "sizes.csv")}
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
PAGE = " (2019 US catalog p.2477)"
# The host takes one separator between the type and the size (a space, -, _, / or a point), so the checker takes it too.
CODE = re.compile(r"(NHXCCH|NHXCSH|NHXCC|NHXCS)(?:[ _/.\-](?![ _/.\-]|$))?([0-9.\-]{0,20})", re.A)
REST = re.compile(r"([0-9]{1,4}(?:\.[0-9]{1,4})?)-([0-9]{1,4}(?:\.[0-9]{1,4})?)", re.A)


class Unread(ValueError):
    """The code is not written as the catalog prints it."""


@dataclass
class Magnet:
    code: str
    part_type: str
    design: str
    key: str                  # the size configuration, A-T
    A: float
    T: float
    d1: float                 # countersink mouth on the N face
    d2: float                 # through hole
    screw: str
    material: str
    heat_c: int
    surface: str
    page: str
    source: str

    @property
    def depth(self):
        return (self.d1 - self.d2) / 2


def parse(code: str, **opts) -> Magnet:
    if opts:
        raise ValueError("MISUMI countersunk magnets have no order options")
    return hyphen_parse(code, _read, Unread)


def plain(number):
    """'08.50' -> '8.5'."""
    whole, _, part = number.partition(".")
    whole, part = whole.lstrip("0") or "0", part.rstrip("0")
    return whole + ("." + part if part else "")


def offered(values):
    return ", ".join(dict.fromkeys(values))


def _read(code: str) -> Magnet:
    text = code.strip().upper()
    found = CODE.fullmatch(text)
    if not found:
        raise ValueError(f"`{text}` is not a MISUMI countersunk magnet ordering code")
    typ, rest = found.groups()
    size = REST.fullmatch(rest)
    if not size:
        raise Unread(f"{typ} is ordered as {typ}<A>-<T>" + PAGE)
    A, T = map(plain, size.groups())
    key = f"{A}-{T}"
    if A not in {r["A"] for r in SIZES.values()}:
        raise ValueError(f"{text}: {typ} is offered with A {offered(r['A'] for r in SIZES.values())}{PAGE}")
    if key not in SIZES:
        raise ValueError(f"{text}: A {A} is offered with T {offered(r['T'] for r in SIZES.values() if r['A'] == A)}{PAGE}")
    if rest != key:
        raise ValueError(f"{text}: the catalog writes this size {key}; did you mean {typ}{key}?")
    row, kind = SIZES[key], TYPES[typ]
    return Magnet(code=typ + key, part_type=typ, design=kind["design"], key=key, A=float(row["A"]), T=float(row["T"]),
                  d1=float(row["d1"]), d2=float(row["d2"]), screw=row["screw"], material=kind["material"], heat_c=int(kind["heat_c"]),
                  surface=kind["surface"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["NHXCC8-3", "NHXCSH25-6"]:
        print(parse(c))
