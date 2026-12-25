"""MISUMI ACH6 slotted shims: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US p.1899, construction shims, 2-slot ACH6 series.
Code: ACH<specification>, for example ACH610. The packs ACH6 and ACH6-KIT are seven pieces, no single part. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ACH6 slotted shim"
TEXT = ("key", "spec", "page")                      # columns that stay text


def _load(name):
    return {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


SPECS = _load("specs.csv")
REFUSED = _load("refused.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}
MATERIAL = "SAE 1010 cold rolled steel"

CODE = re.compile(r"(ACH)[ \-_/.]?([A-Z0-9]{1,8}(?:-[A-Z0-9]{1,3})?)", re.I | re.A)      # SolidCraft takes one separator after the type and ignores case


@dataclass(frozen=True)
class Shim:
    code: str
    part_type: str
    spec: str
    thickness: float
    material: str
    finish: str
    page: str
    source: str


def problem(typ, spec):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    number = typ + spec
    if not re.fullmatch("[0-9]+(-KIT)?", spec):
        return f"`{number}` is not a {NAME} ordering code"
    if number in SPECS:
        return ""
    if number in REFUSED:
        return f"{number}: {REFUSED[number]['reason']} (2019 US catalog p.{REFUSED[number]['page']})"
    return f"{number}: specification {spec} is not printed; the page has 602, 605, 610 and 620 (2019 US catalog p.1899)"


def parse(code: str, **opts) -> Shim:
    if opts:
        raise ValueError("MISUMI slotted shims have no order options")
    text = code.strip()
    found = CODE.fullmatch(text)
    if not found:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, spec = found[1].upper(), found[2].upper()
    if message := problem(typ, spec):
        raise ValueError(message)
    row = SPECS[typ + spec]
    return Shim(code=row["key"], part_type=typ, spec=spec, thickness=row["A"], material=MATERIAL, finish=row["finish"], page=row["page"], source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["ACH602", "ACH620"]:
        print(parse(c))
