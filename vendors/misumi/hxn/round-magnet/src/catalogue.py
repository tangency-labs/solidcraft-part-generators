"""MISUMI round magnets (HXNN, HXN, HXNH, HXMS, HXNJ, RHXN): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2474, "Round Magnets".
Code: <type><D>-<L>, for example HXN6-3; HXNJ has one L for each D and is ordered as HXNJ<D>. A dash in the attraction force table
means the type is not offered in that size. Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the same codes
with the same words.

Posture: the axis is Z, one end face at z = 0 and the other at z = L. The poles are not marked.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as hyphen_parse
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
TABLES = {name: read_csv(DATA / file) for name, file in (("main", "sizes.csv"), ("epoxy", "epoxy.csv"), ("diametral", "diametral.csv"))}
# One row for each D-L that is drawn: several tables print the same size, with the same D and L.
DRAWN = list({r["key"]: {"key": r["key"], "D": r["D"], "L": r["L"]} for rows in TABLES.values() for r in rows}.values())
PAGE = " (2019 US catalog p.2474)"
# The host takes one separator between the type and the size (a space, -, _, / or a point), so the checker takes it too.
CODE = re.compile(r"(HXNN|HXNH|HXNJ|HXMS|RHXN|HXN)(?:[ _/.\-](?![ _/.\-]|$))?([0-9][0-9.\-]{0,19})", re.A)
LOOSE = re.compile(CODE.pattern.split("([0-9")[0] + r"(.*)", re.A | re.S)
NUMBER = re.compile(r"[0-9]{1,4}(?:\.[0-9]{1,4})?", re.A)


def offered(typ):
    """{D: [L, ...]} of one type, in the page's order; a size with a dash in the type's column is left out."""
    kind, out = TYPES[typ], {}
    for row in TABLES[kind["table"]]:
        if row[kind["column"]]:
            out.setdefault(row["D"], []).append(row["L"])
    return out


class Unread(ValueError):
    """The code is not written as the catalog prints it."""


@dataclass
class Magnet:
    code: str
    part_type: str
    key: str                  # the size configuration, D-L
    D: float
    L: float
    d_limits: tuple
    l_limits: tuple
    material: str
    heat_c: int
    surface: str
    magnetized: str           # axial or diametral
    pole_color: str
    page: str
    source: str


def parse(code: str, **opts) -> Magnet:
    if opts:
        raise ValueError("MISUMI round magnets have no order options")
    text = code.strip().upper()
    found = CODE.fullmatch(text)
    if not found:
        loose = LOOSE.fullmatch(text)
        raise ValueError(f"`{''.join(loose.groups()) if loose else text}` is not a MISUMI round magnet ordering code")
    return hyphen_parse("".join(found.groups()), _read, Unread)


def plain(number):
    """'06.50' -> '6.5'."""
    whole, _, part = number.partition(".")
    whole, part = whole.lstrip("0") or "0", part.rstrip("0")
    return whole + ("." + part if part else "")


def _listed(typ, text, D):
    sizes = offered(typ)
    if D not in sizes:
        raise ValueError(f"{text}: {typ} is offered with D {', '.join(sizes)}{PAGE}")
    return sizes[D]


def _read_epoxy(typ, rest):
    text, parts = typ + rest, rest.split("-")
    if len(parts) > 2 or not all(NUMBER.fullmatch(p) for p in parts):
        raise Unread(f"{typ} is ordered as {typ}<D>{PAGE}")
    D = plain(parts[0])
    L = _listed(typ, text, D)[0]
    if len(parts) == 2 and plain(parts[1]) != L:
        raise ValueError(f"{text}: {typ} with D {D} comes only with L {L} and is ordered as {typ}{D}{PAGE}")
    if rest != D:
        raise ValueError(f"{text}: the catalog writes this code without L and leading zeros; did you mean {typ}{D}?")
    return D, L


def _read_pair(typ, rest):
    text, parts = typ + rest, rest.split("-")
    if len(parts) != 2 or not all(NUMBER.fullmatch(p) for p in parts):
        raise Unread(f"{typ} is ordered as {typ}<D>-<L>{PAGE}")
    D, L = map(plain, parts)
    lengths = _listed(typ, text, D)
    if L not in lengths:
        raise ValueError(f"{text}: {typ} with D {D} is offered with L {', '.join(lengths)}{PAGE}")
    if rest != f"{D}-{L}":
        raise ValueError(f"{text}: the catalog writes this size {D}-{L}; did you mean {typ}{D}-{L}?")
    return D, L


def _read(code: str) -> Magnet:
    if not (found := CODE.fullmatch(code)):
        raise ValueError(f"`{code}` is not a MISUMI round magnet ordering code")
    typ, rest = found.groups()
    kind = TYPES[typ]
    D, L = (_read_epoxy if kind["table"] == "epoxy" else _read_pair)(typ, rest)
    row = next(r for r in TABLES[kind["table"]] if (r["D"], r["L"]) == (D, L))
    limits = lambda nominal, axis: (nominal + float(kind[axis + "_lower"]), nominal + float(kind[axis + "_upper"]))
    return Magnet(code=typ + rest, part_type=typ, key=row["key"], D=float(D), L=float(L), d_limits=limits(float(D), "d"),
                  l_limits=limits(float(L), "l"), material=kind["material"], heat_c=int(kind["heat_c"]), surface=kind["surface"],
                  magnetized=kind["magnetized"], pole_color=kind["pole_color"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HXN6-3", "HXNJ3", "RHXN5-10"]:
        print(parse(c))
