"""MISUMI L-shaped cast shaft supports (SHKL standard, SHKS with slit, SHKW side slit, SHKP split): ordering-code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.314 (standard, with slit) and p.315
(side slit, split); S2, p.2409, the coarse pitch of the threads.
Code: <type><D>, the type written with its T: SHKLBT8. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI L-shaped cast shaft supports"
DESIGNS = {"shklb-standard": "standard", "shklb-slit": "slit", "shklb-side-slit": "side-slit", "shklb-split": "split"}


def _load(name, key="key"):
    return {str(r[key]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {kind: _load(f"{kind}-sizes.csv", "D") for kind in DESIGNS.values()}
THREADS = _load("threads.csv")
# Not printed: the type without its T, and materials the page has no type for.
NOT_PRINTED = [t[:4] + end for t in TYPES if t[4] == "B" for end in ("B", "M", "S", "AT", "KT")]

# SolidCraft takes one separator between the type and D, and ignores case.
CODE = re.compile(rf"^({'|'.join(sorted([*TYPES, *NOT_PRINTED], key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9.\-]+)$")
PADDED = re.compile(r"^0*([1-9][0-9]*)(?:\.0+)?$")


@dataclass(frozen=True)
class Support:
    code: str
    part_type: str
    design: str             # standard, slit, side-slit or split
    size: str
    spec: dict              # the printed row of this D
    kind: dict              # the printed row of this type

    @property
    def page(self): return self.kind["page"]


def no_type(typ, rest):
    """Why a type the page does not print is refused."""
    sizes = SIZES["standard"]
    if len(typ) == 5 and typ[4] in "BMS":
        tail = rest.removeprefix("T")
        order = f"; order {typ}T{tail}" if tail in SIZES[TYPES[typ + "T"]["design"]] else ""
        return f"{typ}{tail}: the type is printed with a T, {typ}T{order} (2019 US catalog p.{TYPES[typ + 'T']['page']})"
    letters = typ[:4]
    return (f"{typ} is not a printed type; printed: {letters}BT, {letters}MT, {letters}ST "
            f"(2019 US catalog p.{TYPES[letters + 'BT']['page']})")


def bad_size(typ, size):
    sizes = SIZES[TYPES[typ]["design"]]
    text = f"{typ}{size}: D {size} is not listed for {typ} (2019 US catalog p.{TYPES[typ]['page']}); listed: {', '.join(sizes)}"
    padded = PADDED.match(size)
    if padded and padded[1] in sizes:
        text += f"; order {typ}{padded[1]}"
    return text


def parse(code: str, **opts) -> Support:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    m = CODE.match(text) if text.isascii() else None
    if not m:
        raise ValueError(f"`{text}` is not an ordering code of {NAME}")
    typ, size = m.groups()
    if typ in NOT_PRINTED:
        raise ValueError(no_type(typ, size))
    kind = TYPES[typ]
    if size not in SIZES[kind["design"]]:
        raise ValueError(bad_size(typ, size))
    return Support(code=typ + size, part_type=typ, design=kind["design"], size=size, spec=SIZES[kind["design"]][size], kind=kind)
