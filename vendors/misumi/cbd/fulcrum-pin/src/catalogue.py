"""MISUMI fulcrum pins (shoulder screws): ordering-code reading and catalog dimensions.

Source: S1, MISUMI FA catalog 2019 US, pp.954-955. Every number is in data/*.csv, each row citing sources.toml. Public catalog pages only.
Standard code: <type><D>-<L>. Configurable: <type><D>-<L>-A<A>-E<E>-F<F>[-PC]; the hex head types take no A.
The words and the order of every refusal are the ones parametric/*/generator.rhai gives.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as parse_hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
SIZES = {r["key"]: r for r in read_csv(DATA / "sizes.csv")}
STANDARD = {r["key"]: r for r in read_csv(DATA / "standard.csv")}
DIGITS = "0123456789"
DESIGNS = {"slot": "cbd-fulcrum-slot", "socket": "cbd-fulcrum-socket", "flats": "cbd-fulcrum-flats", "hex": "cbd-fulcrum-hex"}


class Unread(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Pin:
    code: str
    part_type: str
    design: str
    style: str                 # slot, socket, flats or hex
    configurable: bool
    D: int
    L: float                   # shoulder length
    E: float                   # head thickness
    F: int                     # thread length from the shoulder end face
    A: int | None              # head diameter; None for hex heads
    relief: bool               # PC
    dia: float                 # M
    thread: int                # M of the thread feature, 0 when there is none (M2.6)
    pitch: float
    run_l: float               # thread run-out from the shoulder end face
    C: float | None
    W: float | None            # slot width
    h: float | None            # slot depth
    B: float | None            # hex socket across flats
    h1: float | None           # hex socket depth
    W1: float | None           # across the wrench flats
    G: float | None            # hex head across flats
    g: float                   # relief width, 0 without PC
    f: float                   # relief diameter, 0 without PC
    D_upper: float
    D_lower: float
    material: str
    surface: str
    hardness: str
    page: str
    source: str


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI fulcrum pins have no order options")
    return parse_hyphen(code, _read, Unread)


def _digits(text):
    return bool(text) and all(c in DIGITS for c in text)


def _whole(text):
    return _digits(text) and len(text) < 6 and not (len(text) > 1 and text[0] == "0")


def _tenths(text):
    """The number in tenths, or None when it is not written with at most one decimal."""
    parts = text.split(".")
    if len(parts) > 2 or not _whole(parts[0]):
        return None
    if len(parts) == 1:
        return int(parts[0]) * 10
    if len(parts[1]) != 1 or not _digits(parts[1]):
        return None
    return int(parts[0]) * 10 + int(parts[1])


def _one(tenths):
    return f"{tenths // 10}.{tenths % 10}"


def _split(text):
    for i, c in enumerate(text):
        if c in DIGITS:
            return text[:i], text[i:]
    return text, ""


def _valid(code):
    try:
        _read(code)
    except ValueError:
        return False
    return True


def _suggest(candidate):
    return f"; did you mean {candidate}?" if _valid(candidate) else ""


def _configured(typ, d, length, option=""):
    """The configurable code with the standard type's own A, E and F, when the catalog makes it."""
    name = "F" + typ
    if name not in TYPES:
        return ""
    style = TYPES[typ]["style"]
    std = STANDARD[("open" if style in ("flats", "hex") else style) + "-" + d]
    e = _tenths(std["E"])
    head = "" if style == "hex" else f"-A{std['A']}"
    return f"{name}{d}-{length}.0{head}-E{_one(e)}-F{std['F']}{option}"


def _read(code: str) -> Pin:
    text = code.strip().upper()
    typ, rest = _split(text)
    if typ == "FCBDG" and rest:
        raise ValueError(f"{text}: the configurable table has no precision slot type; CBDG is the standard one, "
                         "FCBD the configurable one with D -0.01/-0.05 (2019 US catalog p.955)")
    kind = TYPES.get(typ)
    if kind is None or not rest:
        raise ValueError(f"`{text}` is not a MISUMI fulcrum pin ordering code")
    if kind["form"] == "standard":
        return _standard(text, typ, rest, kind)
    return _config(text, typ, rest, kind)


def _size(typ, d, kind, page):
    listed = kind["sizes"].split("|")
    if d not in listed:
        raise ValueError(f"{typ}{d}: the page lists no D{d} for {typ}; it is offered as D {', '.join(listed)}{page}")


def _standard(text, typ, rest, kind):
    page = " (2019 US catalog p.954)"
    usage = f"{typ} is ordered as {typ}<D>-<L>"
    parts = rest.split("-")
    if len(parts) == 3 and parts[2] == "PC" and _whole(parts[0]) and _whole(parts[1]):
        hint = _suggest(_configured(typ, parts[0], parts[1], "-PC")) if parts[0] in kind["sizes"].split("|") else ""
        raise ValueError(f"{text}: PC is an alteration of the configurable types only (p.955){hint}")
    if len(parts) != 2 or not _whole(parts[0]) or _tenths(parts[1]) is None:
        raise Unread(usage + page)
    d, length = parts
    _size(typ, d, kind, page)
    style = kind["style"]
    row = STANDARD[("open" if style in ("flats", "hex") else style) + "-" + d]
    listed = row["lengths"].split("|")
    if length not in listed:
        if not _whole(length):
            raise ValueError(f"{text}: L is a listed whole number{page}; listed: {', '.join(listed)}")
        hint = _suggest(_configured(typ, d, length))
        raise ValueError(f"{text}: {length} mm is not a listed L of {typ}{d}{page}; listed: {', '.join(listed)}{hint}")
    head = None if style == "hex" else int(row["A"])
    return _pin(typ, kind, d, int(length) * 10, _tenths(row["E"]), int(row["F"]), head, False, "954")


def _config(text, typ, rest, kind):
    page = " (2019 US catalog p.955)"
    style = kind["style"]
    letters = "EF" if style == "hex" else "AEF"
    usage = f"{typ} is ordered as {typ}<D>-<L>" + "".join(f"-{c}<{c}>" for c in letters) + ", then -PC when wanted"
    parts = rest.split("-")
    relief = parts[-1] == "PC"
    if relief:
        parts = parts[:-1]
    if style == "hex" and len(parts) == 5 and parts[2].startswith("A"):
        fixed = "-".join([typ + parts[0], parts[1], parts[3], parts[4]]) + ("-PC" if relief else "")
        raise ValueError(f"{text}: {typ} takes no A, the hex head is G across flats{page}{_suggest(fixed)}")
    if len(parts) != len(letters) + 2 or not all(p.startswith(c) for p, c in zip(parts[2:], letters)):
        raise Unread(usage + page)
    d, length = parts[0], parts[1]
    values = {c: p[1:] for p, c in zip(parts[2:], letters)}
    l10, e10 = _tenths(length), _tenths(values["E"])
    if not _whole(d) or l10 is None or e10 is None or not _whole(values["F"]) or ("A" in values and not _whole(values["A"])):
        raise Unread(usage + "; L and E take 0.1 steps, A and F are whole" + page)
    _size(typ, d, kind, page)
    size = SIZES[d]
    low = 50 if style == "socket" else 10
    if not low <= l10 <= 200:
        raise ValueError(f"{text}: L must be {_one(low)} to 20.0 for {typ}{page}")
    head = None
    if "A" in values:
        listed = size["a_list"].split("|")
        if values["A"] not in listed:
            raise ValueError(f"{text}: A must be {' or '.join(listed)} for D{d}{page}")
        head = int(values["A"])
    e_low, e_high = _tenths(size["e_min"]), _tenths(size["e_max"])
    if not e_low <= e10 <= e_high:
        raise ValueError(f"{text}: E must be {_one(e_low)} to {_one(e_high)} for D{d}{page}")
    f = int(values["F"])
    if not int(size["f_min"]) <= f <= int(size["f_max"]):
        raise ValueError(f"{text}: F must be {size['f_min']} to {size['f_max']} for D{d}{page}")
    # p.955 names FCBDBR, FCBDBRH and FCBDR, the standard grade socket types; the precision ones have no such condition
    named = style == "socket" and kind["grade"] == "standard"
    if named and e10 + l10 < float(size["sock_h1"]) * 20 + 20:
        raise ValueError(f"{text}: E + L must be 2 x h1 + 2 or more, h1 is {size['sock_h1']} for D{d}{page}")
    return _pin(typ, kind, d, l10, e10, f, head, relief, "955")


def _pin(typ, kind, d, l10, e10, f, head, relief, page):
    size, style = SIZES[d], kind["style"]
    name = f"{typ}{d}-{l10 // 10}"
    if kind["form"] == "config":
        name = f"{typ}{d}-{_one(l10)}" + ("" if head is None else f"-A{head}") + f"-E{_one(e10)}-F{f}" + ("-PC" if relief else "")
    precise = kind["grade"] == "precision"

    def of(column, styles):
        return float(size[column]) if style in styles else None

    return Pin(code=name, part_type=typ, design=DESIGNS[style], style=style, configurable=kind["form"] == "config", D=int(d),
               L=l10 / 10, E=e10 / 10, F=f, A=head, relief=relief, dia=float(size["dia"]), thread=int(size["thread"]),
               pitch=float(size["pitch"]), run_l=float(size["run_l"]), C=of("C", ("slot", "socket", "flats")),
               W=of("slot_w", ("slot",)), h=of("slot_h", ("slot",)), B=of("sock_b", ("socket",)), h1=of("sock_h1", ("socket",)),
               W1=of("flat_w", ("flats",)), G=of("hex_af", ("hex",)), g=float(size["relief_g"]) if relief else 0,
               f=float(size["relief_d"]) if relief else 0, D_upper=float(size["g6_upper"]) if precise else -0.01,
               D_lower=float(size["g6_lower"]) if precise else -0.05, material=kind["material"], surface=kind["surface"],
               hardness=kind["hardness"], page=page, source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["CBD6-10", "FCBDBR6-10.0-A10-E2.5-F6-PC"]:
        print(parse(c))
