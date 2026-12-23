"""MISUMI ball plungers: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1748 (stainless, roller, load
adjustable) and p.1749 (plastic resin, fine thread, short). Code: <type><M>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ball plungers"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
TABLES = {name: _load(name) for name in ("stainless.csv", "roller.csv", "adjustable.csv", "resin.csv", "fine.csv", "short.csv")}
REFUSED = _load("refused.csv")
SCALED = {k: float(r["value"]) for k, r in _load("scaled.csv").items()}
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}

# SolidCraft takes one separator between the type and M, and ignores case.
CODE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})[ \-_/.]?([0-9]{{1,4}})$", re.I)


@dataclass
class Plunger:
    code: str
    part_type: str
    size: str
    design: str
    row: str                    # row of the design: M8 and P8 (stainless, metal and plastic ball), R, F, K, N, A
    thread: str                 # designation of the outside thread
    letters: dict = field(default_factory=dict)     # the printed letters of this size, in mm
    scaled: float = 0.0         # slot depth or length of the h hole; not printed
    load: str = ""
    page: str = ""
    source: str = "S1"
    material: str = ""
    ball: str = ""


def sizes(typ):
    return TYPES[typ]["sizes"].split("|")


def printed(typ, size):
    """The row of the printed table; its key is the table's own letter and M."""
    table = TYPES[typ]["table"]
    letter = {"stainless.csv": "M"}.get(table, TYPES[typ]["row"])
    return TABLES[table][letter + size]


def load(typ, size):
    """The printed load range, as text."""
    row, column = printed(typ, size), TYPES[typ]["load"]
    text = f"{row[column + '_min']} to {row[column + '_max']} N"
    if typ == "BPK":
        return f"({row['load_min']}) to ({row['load_max']}) N, printed in parentheses"
    if column == "loose":
        return f"{text} at X = 0, {row['tight_min']} to {row['tight_max']} N at X = {row['x_max']} mm; reference values"
    return text


def refusal(typ, size):
    """Why the page does not offer the size. generator.rhai gives the same words."""
    number = typ + size
    text = f"{number}: M{size} is not offered for {typ} (2019 US catalog p.{TYPES[typ]['page']})"
    listed = f"; offered: {', '.join('M' + s for s in sizes(typ))}"
    if number in REFUSED:
        return f"{text}: {REFUSED[number]['reason']}{listed}; did you mean {REFUSED[number]['instead']}?"
    away, near = min((abs(int(s) - int(size)), int(s)) for s in sizes(typ))
    return text + listed + (f"; did you mean {typ}{near}?" if away <= 2 else "")


def parse(code: str, **opts) -> Plunger:
    if opts:
        raise ValueError("MISUMI ball plungers have no order options")
    m = CODE.match(code.strip())
    if not m:
        raise ValueError(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, written = m[1].upper(), m[2]
    size = str(int(written))
    if size not in sizes(typ):
        raise ValueError(refusal(typ, size))
    if size != written:
        raise ValueError(f"{typ}{written}: did you mean {typ}{size}?")
    kind, row = TYPES[typ], printed(typ, size)
    plastic = "plastic_" if kind["row"] == "P" else ""
    letters = {"M": float(size), "d": float(row[plastic + "d"]), "S": float(row[plastic + "S"])}
    letters.update({k: float(row[k]) for k in ("L", "l", "B", "h", "a", "M2", "C") if row.get(k)})
    key = kind["row"] + size
    return Plunger(code=typ + size, part_type=typ, size=size, design=kind["design"], row=key,
                   thread=f"M{size}" + (f"x{row['pitch']}" if row.get("pitch") else ""), letters=letters,
                   scaled=SCALED.get(key, 0.0), load=load(typ, size), page=kind["page"], source=kind["source"],
                   material=kind["material"], ball=kind["ball"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BSX8", "BPRM10", "BPCF8", "BSZN6", "BMPJ5", "BPK4"]:
        print(parse(c))
