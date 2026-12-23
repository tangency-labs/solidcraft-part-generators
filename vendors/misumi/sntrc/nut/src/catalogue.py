"""MISUMI nuts of 2019 US catalog p.2430 and p.2431: ordering-code parser and catalog dimensions.

Every number is in data/*.csv, each row citing sources.toml. Codes: <type><M>, NTFL and NTFLS <type><M>-<L>, FRNT and FRNTS
<type><M>-<D>-<T>. parametric/*/generator.rhai refuses the same codes with the same words. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.hyphen import parse as hyphen_parse
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI nuts (2019 US catalog p.2430 and p.2431)"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / (name + ".csv"))}


TYPES = _load("types")
THREADS = _load("threads")
TABLES = {name: _load(name) for name in ("compact", "acorn", "tall", "long", "knurled", "flanged", "cylindrical", "socket", "sidehole")}
FORMS = {"long": "<M>-<L>", "knurled": "<M>-<D>-<T>"}

# The host takes one separator between the type and the size (a space, -, _, / or a point), so the checker takes it too.
_TYPE = "|".join(sorted(TYPES, key=len, reverse=True))
CODE = re.compile(rf"({_TYPE})(?:[ _/.\-](?![ _/.\-]|$))?([0-9.\-]{{0,20}})", re.A)
NUMBER = re.compile(r"[0-9]{1,4}(?:\.[0-9]{1,4})?", re.A)


class Unread(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Nut:
    code: str
    part_type: str
    design: str
    size: str                  # the part of the code after the type
    row: str                   # the design's configuration row
    M: int
    thread: str                # designation, M6 or M10x1
    pitch: float
    tap: float                 # bore under the thread: major diameter less pitch, not printed
    material: str
    surface: str
    hardness: str
    page: str
    source: str
    dims: dict = field(default_factory=dict)


def plain(number):
    """'08.50' -> '8.5'."""
    whole, _, part = number.partition(".")
    whole, part = whole.lstrip("0") or "0", part.rstrip("0")
    return whole + ("." + part if part else "")


def sizes_of(typ):
    """The M values the page offers for a type."""
    table = TABLES[TYPES[typ]["table"]]
    return [m for m, r in table.items() if "types" not in r or typ in r["types"].split("|")]


def parse(code: str, **opts) -> Nut:
    if opts:
        raise ValueError("MISUMI nuts have no order options")
    return hyphen_parse(code, _read, Unread)


def _read(code: str) -> Nut:
    text = code.strip().upper()
    found = CODE.fullmatch(text)
    if not found:
        raise ValueError(f"`{text}` is not an ordering code of {NAME}")
    typ, rest = found.groups()
    kind = TYPES[typ]
    page = f" (2019 US catalog p.{kind['page']})"
    form = FORMS.get(kind["table"], "<M>")
    parts = rest.split("-")
    if len(parts) != form.count("<") or not all(NUMBER.fullmatch(p) for p in parts):
        raise Unread(f"{typ} is ordered as {typ}{form}{page}")
    numbers = [plain(p) for p in parts]
    M = numbers[0]
    if M not in sizes_of(typ):
        raise ValueError(f"{text}: {typ} is offered with M {', '.join(sizes_of(typ))}{page}")
    row = TABLES[kind["table"]][M]
    dims = {}
    if kind["table"] == "long":
        L = numbers[1]
        if "." in L or not int(row["L_min"]) <= int(L) <= int(row["L_max"]):
            raise ValueError(f"{text}: M {M} is offered with L {row['L_min']} to {row['L_max']} mm in 1 mm steps{page}")
    if kind["table"] == "knurled":
        D, T = numbers[1], numbers[2]
        if D != row["D"]:
            raise ValueError(f"{text}: M {M} is offered with D {row['D']}{page}")
        if T not in row["T_list"].split("|"):
            raise ValueError(f"{text}: M {M} is offered with T {', '.join(row['T_list'].split('|'))}{page}")
    size = "-".join(numbers)
    if rest != size:
        raise ValueError(f"{text}: the catalog writes this size {size}; did you mean {typ}{size}?")

    designation, pitch = "M" + M, None
    if kind["variant"] == "fine":
        pitch = row["fine_pitch"]
        designation = f"M{M}x{plain(pitch)}"
    value = lambda name: float(row[name])
    table = kind["table"]
    if table == "compact":
        dims = {"B": value("B"), "e": value("e"), "T": value(kind["variant"])}
    elif table == "acorn":
        dims = {k: value(k) for k in ("H", "h", "B", "A", "wall", "e")}
    elif table in ("tall", "long"):
        dims = {k: value(k) for k in ("B", "C", "D1")}
        dims["H"] = float(numbers[1]) if table == "long" else value("H")
    elif table == "knurled":
        dims = {"D": value("D"), "T": float(numbers[2]), "E": value("E"), "B": value("B")}
    elif table == "flanged":
        thin = kind["variant"] == "T_s"
        dims = {"D": value("D"), "B": value("B"), "e": value("e"),
                "T": value("T_s" if thin else "T"), "T1": value("T1_s" if thin else "T1")}
    elif table == "cylindrical":
        dims = {k: value(k) for k in ("D", "L", "W", "C")}
    elif table == "socket":
        long = kind["variant"] == "L1"
        dims = {"D": value("D"), "B": value("B"), "C": value("C"),
                "L": value("L1" if long else "L"), "b": value("b1" if long else "b")}
    else:
        dims = {k: value(k) for k in ("D", "T", "d", "b", "M1", "C")}
    thread = THREADS[designation]
    return Nut(code=typ + size, part_type=typ, design=kind["design"], size=size, row=M + kind["row_suffix"], M=int(M),
               thread=designation, pitch=float(thread["pitch"]), tap=float(thread["tap"]), material=kind["material"],
               surface=kind["surface"], hardness=kind["hardness"], page=str(kind["page"]), source=kind["source"], dims=dims)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SNTRC5", "FRNT8-30-10"]:
        print(parse(c))
