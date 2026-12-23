"""MISUMI disc couplings, clamping (CPDW, CPDT, CPDD, CPDS): parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1096. Public catalog pages only;
no MISUMI CAD.
Code: <type><D>-<d1>-<d2>, for example CPDW40-12-14. LDC and RDC replace a listed bore by one in 0.1 mm steps: CPDD40-LDC8.5-14.

Letters, as the drawings show them. L is the whole coupling along the shaft; d1 is the bore of the left hub and d2 of the right one, seen
in the side view. CPDW and CPDT: each hub has the outer diameter D and the length l, two clamp screws M at G on both sides of the bore, F
from the outer end face, and CPDW has a spacer with the bore d3. CPDD and CPDS: each hub is a neck of diameter D1 and length l with a
flange of diameter D that ends l1 from the outer end face; one clamp screw M at A from the axis, F from the end face. Single disc types
(CPDT, CPDS) have the right hub turned 90 degrees to the left one.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI disc coupling"
PAGE = "(2019 US catalog p.1096)"
PITCH = {"M2": 0.4, "M2.5": 0.45, "M3": 0.5, "M4": 0.7, "M5": 0.8, "M6": 1.0}     # ISO coarse; the page prints no pitch


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
TABLES = {"wt": _load("wt.csv"), "ds": _load("ds.csv")}
LDC = _load("ldc.csv")


def tap(thread):
    """Tap drill: nominal less the coarse pitch."""
    return round(float(thread[1:]) - PITCH[thread], 3)


def designation(thread):
    """How SolidCraft names the thread it reports: the size alone for the coarse pitch, a pitch only for a finer one."""
    return thread


def sizes(typ):
    return list(TABLES[TYPES[typ]["table"]])


def bores(typ, size):
    """The listed bores of a size, as printed."""
    row = TABLES[TYPES[typ]["table"]][size]
    return [v for k, v in row.items() if re.fullmatch(r"b[0-9_]+", k) and v]


@dataclass
class Coupling:
    code: str
    part_type: str
    size: str
    key: str             # the configuration: type and D
    family: str          # "W": CPDW, CPDT; "S": CPDD, CPDS
    discs: int
    D: float
    d1: float
    d2: float
    L: float
    l: float             # hub length (CPDW, CPDT); neck length (CPDD, CPDS)
    l1: float            # hub length with its flange; l for CPDW and CPDT
    D1: float            # neck diameter; D for CPDW and CPDT
    d3: float            # spacer bore of the CPDW table; 0 for CPDD and CPDS
    F: float
    off: float           # clamp screw axis from the shaft axis: G, or A
    M: str
    screws: int          # per hub
    source: str = "S1"
    page: str = "1096"

    @property
    def bodies(self):
        return ["Hub1", "Hub2"] + (["Disc1", "Disc2", "Spacer"] if self.discs == 2 else ["Disc"])


def tenths(text):
    """A bore written with at most one decimal, in tenths of a millimeter; None otherwise."""
    m = re.fullmatch(r"([1-9][0-9]?)(?:\.([0-9]))?", text)
    return None if not m else 10 * int(m[1]) + int(m[2] or 0)


def written(value):
    return f"{value // 10}" + (f".{value % 10}" if value % 10 else "")


def _bore(typ, size, side, field, number):
    """(canonical text, value) of one bore field: a listed size, or LDC/RDC followed by a size of the printed range."""
    tag, letter = ("LDC", "d1") if side == 0 else ("RDC", "d2")
    listed = bores(typ, size)
    row = LDC[TYPES[typ]["family"] + size]
    low, high = int(row["min"]), int(row["max"])
    if field.startswith(("LDC", "RDC")):
        if not field.startswith(tag):
            raise ValueError(f"{number}: LDC belongs to the first bore and RDC to the second {PAGE}")
        value = tenths(field[3:])
        if value is None or not 10 * low <= value <= 10 * high:
            raise ValueError(f"{number}: {field} is not in the printed range {low} to {high} mm for D {size}, in 0.1 mm steps {PAGE}")
        return tag + written(value), value / 10
    if field in listed:
        return field, float(field)
    text = f"{number}: bore {letter} {field} mm is not listed for {typ}{size}; listed: {', '.join(listed)} {PAGE}"
    value = tenths(field)
    if value is not None and written(value) in listed:
        text = f"{number}: write {letter} as {written(value)}, as printed {PAGE}"
    elif value is not None and 10 * low <= value <= 10 * high:
        text += f"; another size in 0.1 mm steps is ordered as {tag}{written(value)}"
    raise ValueError(text)


CODE = re.compile(r"(CPDW|CPDT|CPDD|CPDS)(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{0,39})", re.I | re.A)


def parse(code: str, **opts) -> Coupling:
    if opts:
        raise ValueError("MISUMI disc couplings have no order options")
    text = code.strip()
    m = CODE.fullmatch(text)
    if not m:
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    number = typ + rest
    parts = rest.split("-")
    tags = [p[:2] for p in parts[3:]]
    if tags in (["LK"], ["RK"], ["LK", "RK"]):
        raise ValueError(f"{number}: keyways (LK, RK) are not modeled; codes with plain, LDC and RDC bores are {PAGE}")
    shape = all(re.fullmatch(r"(?:LDC|RDC)?[0-9]{1,2}(?:\.[0-9]{1,2})?", p) for p in parts[1:])
    if len(parts) != 3 or not re.fullmatch(r"[0-9]{2}", parts[0]) or not shape:
        raise ValueError(f"`{number}` is not a {NAME} ordering code; write <type><D>-<d1>-<d2>, such as CPDW40-12-14")
    size = parts[0]
    if size not in sizes(typ):
        raise ValueError(f"{number}: D {size} is not listed for {typ}; listed: {', '.join(sizes(typ))} {PAGE}")
    first, d1 = _bore(typ, size, 0, parts[1], number)
    second, d2 = _bore(typ, size, 1, parts[2], number)
    if d1 > d2:
        swapped = (second.replace("RDC", "LDC"), first.replace("LDC", "RDC"))
        raise ValueError(f"{number}: the smaller bore comes first (d1 ≤ d2): did you mean {typ}{size}-{swapped[0]}-{swapped[1]}?")
    kind = TYPES[typ]
    row = TABLES[kind["table"]][size]
    w = kind["family"] == "W"
    return Coupling(
        code=f"{typ}{size}-{first}-{second}", part_type=typ, size=size, key=typ + size, family=kind["family"], discs=int(kind["discs"]),
        D=float(size), d1=d1, d2=d2, L=float(row[kind["length"]]), l=float(row["l"]), l1=float(row["l" if w else "l1"]),
        D1=float(size) if w else float(row["D1"]), d3=float(row["d3"]) if w else 0.0, F=float(row["F"]),
        off=float(row["G" if w else "A"]), M=row["M"], screws=2 if w else 1)


def screws(part):
    """The clamp screws as (hub, x, axis, offset, head): the screw axis runs along `axis` ("Y" or "Z"), lies at `offset` on the other of
    the two, and its head is on the `head` side (+1 or -1) of the slit."""
    found = [("Hub1", part.F, "Z", part.off, 1)]
    if part.screws == 2:
        found.append(("Hub1", part.F, "Z", -part.off, -1))
    for _, _, _, offset, head in list(found):
        # the right hub is the left one turned half a turn about Z; with a single disc it is then turned a quarter turn about X, so that
        # the screw of CPDS stays on the +Z side, where the p.1096 side view shows its head (top) and thread end (bottom)
        if part.discs == 2:
            found.append(("Hub2", part.L - part.F, "Z", -offset, head))
        else:
            found.append(("Hub2", part.L - part.F, "Y", offset, head))
    return found


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["CPDW40-12-14", "CPDS32-LDC7.5-10"]:
        print(parse(c))
