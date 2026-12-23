"""MISUMI sleeved set screw couplings CPF: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1120 (p.1121, the right page of the
same PDF, is the CPJLW jaw and spider coupling, which is refused). Public catalog pages only; no MISUMI CAD.
Code: CPF<D>-<d1>-<d2>, for example CPF20-10-10. LDC and RDC replace a listed bore by one in 0.1 mm steps: CPF25-LDC7.6-RDC9.1.

Letters, as the drawing shows them. L is the whole coupling along the shaft; B is the length of one casing and t the gap between the two;
l is the length of a shaft bore from the outer end face, where the sleeve pocket begins; F runs from the outer end face to the set screw
axis. The casing with the bore d1 is the left one of the side view. C is the length of the sleeve, K its diameter over the teeth and H its
bore, printed as two numbers.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI sleeved set screw coupling"
PAGE = "(2019 US catalog p.1120)"
BORES = ("b3", "b4", "b5", "b6", "b6_35", "b8", "b10", "b12", "b14")


def _load(name, key="D"):
    return {r[key]: r for r in read_csv(DATA / name)}


SIZES = _load("sizes.csv")
LDC = _load("ldc.csv")
SCALED = _load("scaled.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv", "key").items()}
NOT_MODELED = _load("not_modeled.csv", "key")


def bores(size):
    """The listed bores of a size, as printed."""
    return [SIZES[size][k] for k in BORES if SIZES[size][k]]


@dataclass
class Coupling:
    code: str
    size: str
    d1: float
    d2: float
    D: float
    L: float
    B: float
    l: float
    t: float
    F: float
    C: float
    K: float
    Hs: float            # the smaller printed sleeve bore
    Hl: float            # the larger one; equal to Hs for D 16, 20 and 25
    M: str
    root: float          # sleeve diameter between the teeth, scaled from the drawing
    hs: float            # length of the Hl bore from the d1 end, scaled from the drawing
    source: str = "S1"
    page: str = "1120"

    @property
    def thread(self):
        return float(self.M[1:])

    @property
    def screws(self):
        """Set screws of the d1 casing and of the d2 casing."""
        return tuple(1 if d <= DRAWING["one_screw_max"] else 2 for d in (self.d1, self.d2))


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


def tenths(text):
    """A bore written with at most one decimal, in tenths of a millimeter; None otherwise."""
    m = re.fullmatch(r"([1-9][0-9]?)(?:\.([0-9]))?", text)
    return None if not m else 10 * int(m[1]) + int(m[2] or 0)


def written(value):
    return f"{value // 10}" + (f".{value % 10}" if value % 10 else "")


def _bore(size, side, field, number):
    """(canonical text, value) of one bore field: a listed size, or LDC/RDC followed by a size of the printed range."""
    tag, letter = ("LDC", "d1") if side == 0 else ("RDC", "d2")
    listed = bores(size)
    low, high = int(LDC[size]["min"]), int(LDC[size]["max"])
    if field.startswith(("LDC", "RDC")):
        if not field.startswith(tag):
            raise ValueError(f"{number}: LDC belongs to the first bore and RDC to the second {PAGE}")
        value = tenths(field[3:])
        if value is None or not 10 * low <= value <= 10 * high:
            raise ValueError(f"{number}: {field} is not in the printed range {low} to {high} mm for D {size}, in 0.1 mm steps {PAGE}")
        return tag + written(value), value / 10
    if field in listed:
        return field, float(field)
    text = f"{number}: bore {letter} {field} mm is not listed for CPF{size}; listed: {', '.join(listed)} {PAGE}"
    value = tenths(field)
    if value is not None and written(value) in listed:
        text = f"{number}: write {letter} as {written(value)}, as printed {PAGE}"
    elif value is not None and 10 * low <= value <= 10 * high:
        text += f"; another size in 0.1 mm steps is ordered as {tag}{written(value)}"
    raise ValueError(text)


CODE = re.compile(r"(CPF|CPJLW)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,39})", re.I | re.A)
FIELD = re.compile(r"(?:LDC|RDC)?[0-9]{1,2}(?:\.[0-9]{1,2})?")


def parse(code: str, **opts) -> Coupling:
    if opts:
        raise ValueError("MISUMI sleeved set screw couplings have no order options")
    text = code.strip().upper()
    if not CODE.fullmatch(text):
        raise NotPrinted(f"`{text}` is not a {NAME} ordering code")
    return hyphen.parse(text, _read, NotPrinted)


def _read(text):
    m = CODE.fullmatch(text)
    if not m:
        raise NotPrinted(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    number = typ + rest
    if typ in NOT_MODELED:
        row = NOT_MODELED[typ]
        raise ValueError(f"{number}: the {row['name']} {typ} is not modeled: {row['reason']}")
    parts = rest.split("-")
    if len(parts) != 3 or not re.fullmatch(r"[0-9]{2}", parts[0]) or not all(FIELD.fullmatch(p) for p in parts[1:]):
        raise NotPrinted(f"`{number}` is not a {NAME} ordering code; write CPF<D>-<d1>-<d2>, such as CPF20-10-10")
    size = parts[0]
    if size not in SIZES:
        raise ValueError(f"{number}: D {size} is not listed for CPF; listed: {', '.join(SIZES)} {PAGE}")
    first, d1 = _bore(size, 0, parts[1], number)
    second, d2 = _bore(size, 1, parts[2], number)
    if d1 > d2:
        swapped = (second.replace("RDC", "LDC"), first.replace("LDC", "RDC"))
        raise ValueError(f"{number}: the smaller bore comes first (d1 ≤ d2): did you mean CPF{size}-{swapped[0]}-{swapped[1]}?")
    row, scaled = SIZES[size], SCALED[size]
    n = lambda k: float(row[k])
    return Coupling(code=f"CPF{size}-{first}-{second}", size=size, d1=d1, d2=d2, D=float(size), L=n("L"), B=n("B"), l=n("l"), t=n("t"),
                    F=n("F"), C=n("C"), K=n("K"), Hs=n("Hs"), Hl=n("Hl"), M=row["M"], root=float(scaled["root"]),
                    hs=float(scaled["hs"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["CPF20-10-10", "CPF25-LDC7.6-RDC9.1"]:
        print(parse(c))
