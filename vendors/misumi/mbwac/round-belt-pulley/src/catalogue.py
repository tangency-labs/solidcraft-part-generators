"""MISUMI round belt pulleys (MBWAC, MBWS) and idlers (MBXAC, MBXS), double groove: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1330 (pulleys) and p.1331 (idlers),
one PDF spread. Public catalog pages only; no MISUMI CAD.
Codes: <type><P.D.>-<R>-P<bore>[-DC] for a pulley, <type><P.D.>-<R>[-DC] for an idler.

Letters. P.D. is the pitch circle, not a surface. The two tables use D differently: on the pulley D is the hub, D1 the outside and D2 the
groove bottom; on the idler D is the outside and D1 the groove bottom, and the bearing bore d stands under a second heading D. In both
classes below the outside is `rim_d` (D1 or D, or the DC diameter) and the groove bottom `root_d`.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
WHAT = {"pulley": "pulley", "idler": "idler"}
PAGES = {"pulley": "1330", "idler": "1331"}


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = {"pulley": _load("pulleys.csv"), "idler": _load("idlers.csv")}
NOT_OFFERED = _load("not_offered.csv")
DC = _load("dc.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
PILOTS = {k: float(r["pilot"]) for k, r in _load("tap.csv").items()}


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Grooved:
    code: str
    type: str
    design: str
    PD: float
    R: float
    S: float
    rim_d: float               # outside: D1 of the pulley, D of the idler, or the DC diameter
    root_d: float              # groove bottom: D2 of the pulley, D1 of the idler
    dc: bool
    material: str
    source: str
    page: str


@dataclass
class Pulley(Grooved):
    P: int                     # shaft bore
    D: float                   # hub
    L: float
    l: float                   # hub end to the set screw axis
    B: float                   # hub length
    M: str


@dataclass
class Idler(Grooved):
    T: float
    P: float                   # bearing seat
    dh: float                  # opening right of the bearing
    d: float                   # bearing bore
    B: float                   # bearing width
    C: float                   # end face to the bearing, both sides
    bearing: str


def radii(design):
    return list(dict.fromkeys(r["R"] for r in SIZES[design].values()))


def pitches(design, radius):
    return [r["PD"] for r in SIZES[design].values() if r["R"] == radius]


def radii_of(design, pitch):
    return [r["R"] for r in SIZES[design].values() if r["PD"] == pitch]


def dc_radii(design):
    return [r["R"] for r in DC.values() if r["design"] == design]


def cut_diameter(design, row):
    """The outside after the DC alteration, or None when it is not offered for this groove radius."""
    entry = DC.get(f"{design}-{row['R']}")
    return round(float(row["PD"]) + float(entry["above_pd"]), 6) if entry else None


NAMES = "|".join(sorted([*TYPES, *NOT_OFFERED], key=len, reverse=True))
CODE = re.compile(rf"({NAMES})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9 ._/\-]{{0,39}})", re.I | re.A)
NUMBER = re.compile(r"[0-9]{1,3}(?:\.[0-9]{1,2})?")
BORE = re.compile(r"P([0-9]{1,3}(?:\.[0-9]{1,2})?)")
SUFFIX = re.compile(r"[A-Z0-9]{1,8}")


def _page(design):
    return f"(2019 US catalog p.{PAGES[design]})"


def _short(field):
    """ "08" and "8.0" written as printed: "8"."""
    text = field.rstrip("0").rstrip(".") if "." in field else field
    return text.lstrip("0")


def _form(typ, design):
    if design == "pulley":
        return f"write {typ}<P.D.>-<R>-P<bore>, such as {typ}30-1.6-P5"
    return f"write {typ}<P.D.>-<R>, such as {typ}30-1.6"


def _unread(typ, design, number):
    return NotPrinted(f"`{number}` is not a MISUMI round belt {WHAT[design]} ordering code; {_form(typ, design)}")


def _size(typ, design, pitch, radius, number):
    """The table row of a P.D. and R written as printed."""
    listed = radii(design)
    if radius not in listed:
        if _short(radius) in listed:
            raise ValueError(f"{number}: write R as {_short(radius)}, as printed {_page(design)}")
        raise ValueError(f"{number}: R {radius} is not listed; listed: {', '.join(listed)} {_page(design)}")
    of_radius = pitches(design, radius)
    if pitch not in of_radius:
        if _short(pitch) in of_radius:
            raise ValueError(f"{number}: write P.D. as {_short(pitch)}, as printed {_page(design)}")
        text = f"{number}: P.D. {pitch} is not listed for R {radius}; listed: {', '.join(of_radius)} {_page(design)}"
        others = radii_of(design, pitch)
        raise ValueError(text + (f"; P.D. {pitch} is listed for R {', '.join(others)}" if others else ""))
    return SIZES[design][f"{pitch}-{radius}"]


def _bore(row, field, number):
    low, high = int(row["bore_min"]), int(row["bore_max"])
    short = _short(field)
    if short.isdigit() and low <= int(short) <= high:
        if short != field:
            raise ValueError(f"{number}: write the bore as P{short}, as printed {_page('pulley')}")
        return int(short)
    raise ValueError(f"{number}: bore P{field} is not offered for P.D. {row['PD']} with R {row['R']}; offered: P{low} to P{high} in 1 mm steps "
                     f"{_page('pulley')}")


def _tail(design, row, tail, number, plain):
    """True for the DC alteration, False without one."""
    if tail is None:
        return False
    if tail != "DC":
        raise ValueError(f"{number}: alteration {tail} is not printed; printed: DC {_page(design)}")
    if cut_diameter(design, row) is None:
        raise ValueError(f"{number}: DC is offered for R {', '.join(dc_radii(design))} only {_page(design)}; without it the code is {plain}")
    return True


def parse(code: str, **opts) -> Grooved:
    if opts:
        raise ValueError("MISUMI round belt pulleys and idlers have no order options")
    text = code.strip().upper()
    if not (m := CODE.fullmatch(text)):
        raise NotPrinted(f"`{text}` is not a MISUMI round belt pulley or idler ordering code")
    typ, rest = m[1], m[2]
    if typ in NOT_OFFERED:
        raise ValueError(_other_type(typ, rest))
    return hyphen.parse(typ + rest, _read, NotPrinted)


def _other_type(typ, rest):
    row = NOT_OFFERED[typ]
    text = f"{typ}{rest}: no table lists the type {typ}, only an alteration example prints it (2019 US catalog p.{row['page']})"
    try:
        return f"{text}; did you mean {_read(row['type'] + rest).code}?"
    except ValueError:
        return text


def _read(number):
    m = CODE.fullmatch(number)
    if not m or m[1] not in TYPES:
        raise NotPrinted(f"`{number}` is not a MISUMI round belt pulley or idler ordering code")
    typ, parts = m[1], m[2].split("-")
    design = TYPES[typ]["design"]
    if len(parts) < 2 or not NUMBER.fullmatch(parts[0]) or not NUMBER.fullmatch(parts[1]):
        raise _unread(typ, design, number)
    tail = parts[2:]
    bore = None
    if design == "pulley" and tail:
        first = tail.pop(0)
        if not (written := BORE.fullmatch(first)):
            if NUMBER.fullmatch(first):
                _size(typ, design, parts[0], parts[1], number)
                raise ValueError(f"{number}: write the bore with a P, P{first} {_page(design)}")
            raise _unread(typ, design, number)
        bore = written[1]
    if len(tail) > 1 or (tail and not SUFFIX.fullmatch(tail[0])):
        raise _unread(typ, design, number)
    row = _size(typ, design, parts[0], parts[1], number)
    plain = f"{typ}{parts[0]}-{parts[1]}"
    if design == "pulley":
        return _pulley(typ, row, bore, tail[0] if tail else None, number, plain)
    if tail and BORE.fullmatch(tail[0]):
        raise ValueError(f"{number}: an idler has no bore code, its bearing sets the bore {_page(design)}; did you mean {plain}?")
    cut = _tail(design, row, tail[0] if tail else None, number, plain)
    return Idler(**_shared(typ, row, plain, cut), T=float(row["T"]), P=float(row["P"]), dh=float(row["dh"]), d=float(row["d"]),
                 B=float(row["B"]), C=float(row["C"]), bearing=row["bearing"])


def _pulley(typ, row, bore, tail, number, plain):
    if bore is None:
        raise ValueError(f"{number}: the bore is missing, P{row['bore_min']} to P{row['bore_max']} in 1 mm steps {_page('pulley')}")
    bore = _bore(row, bore, number)
    plain += f"-P{bore}"
    cut = _tail("pulley", row, tail, number, plain)
    return Pulley(**_shared(typ, row, plain, cut), P=bore, D=float(row["D"]), L=float(row["L"]), l=float(row["l"]), B=float(row["B"]),
                  M=row["M"])


def _shared(typ, row, plain, cut):
    design = TYPES[typ]["design"]
    outside, root = ("D1", "D2") if design == "pulley" else ("D", "D1")
    return dict(code=plain + ("-DC" if cut else ""), type=typ, design=design, PD=float(row["PD"]), R=float(row["R"]), S=float(row["S"]),
                rim_d=cut_diameter(design, row) if cut else float(row[outside]), root_d=float(row[root]), dc=cut,
                material=TYPES[typ]["material"], source=row["source"], page=str(row["page"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["MBWAC30-1.6-P5", "MBXS30-1.6", "MBXAC40-2.6-DC"]:
        print(parse(c))
