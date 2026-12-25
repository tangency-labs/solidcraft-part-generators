"""MISUMI cantilever shafts, bolt mount, with retaining ring groove: ordering-code parser and catalog dimensions.

Source (every printed number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.926-927, "Cantilever
Shafts (Bolt Mount with Retaining Ring Groove)": standard (FXHA), stepped (FXJA) and hex (LXHA) collars.
Code: <type><No.>-<Y>-F<F>[-YKC][-WSC][-APC], for example FXHA12-5-F15 or
PLXHA10-20-F35. Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the same codes with the same words.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as parse_hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = {"fxha-standard": "standard", "fxha-stepped": "stepped", "fxha-hex": "hex"}
TEXT = ("key", "source", "status")
SIZES = {shape: {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / (shape + ".csv"))}
         for shape in DESIGNS.values()}
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
RULES = {r["key"]: float(r["value"]) for r in read_csv(DATA / "rules.csv")}
APC_ROWS = {r["key"]: int(r["M"]) for r in read_csv(DATA / "apc.csv")}
# Tap drills, appearance only: the nominal diameter minus the coarse pitch, as a drill size.
TAP_DRILL = {3: 2.5, 4: 3.3, 6: 5.0, 8: 6.8, 10: 8.5, 12: 10.2, 16: 14.0, 20: 17.5}
OPTIONS = ("YKC", "WSC", "APC")
NOT_MODELED = ("FW", "MM", "YC")               # printed alterations that change the shape and are not drawn
PAGES = {"standard": " (2019 US catalog pp.926-927)", "stepped": " (2019 US catalog pp.926-927)", "hex": " (2019 US catalog p.927)"}
DIGITS = "0123456789"


class Unread(ValueError):
    """The code is not written as the catalog prints it."""


@dataclass
class Shaft:
    code: str
    part_type: str
    design: str
    shape: str
    no: str
    D: float                   # shaft
    M: int                     # tapped hole in the mount face
    Y: int                     # collar; stepped: collar and boss
    F: int                     # shoulder to the near wall of the groove
    d: float                   # groove root
    m: float                   # groove width
    n: float                   # near wall of the groove to the end face
    a: float                   # drilled further than the thread
    H: float | None            # round collar
    W: float | None            # across the flats
    V: float | None            # stepped boss
    B: float | None            # hex across flats
    C: float | None            # hex across corners, reference
    flats: float               # length of the wrench flats from the mount-side collar face; 0 for hex
    four: bool                 # WSC
    apc: bool
    ykc: bool
    material: str
    surface: str
    page: str
    source: str
    D_upper: float
    D_lower: float
    d_upper: float
    d_lower: float

    @property
    def end(self):             # x of the far end face; x = 0 is the mount-side collar face
        return self.Y + self.F + self.n

    @property
    def start(self):           # x of the face the tapped hole opens in
        return -RULES["apc_length"] if self.apc else 0

    @property
    def tap_len(self):         # M x 1.5, or through the whole part when that reaches Y + F
        depth = RULES["thread_factor"] * self.M
        return self.end if depth >= self.Y + self.F else depth

    @property
    def through(self):         # the drilled hole goes through when M x 1.5 + a reaches Y + F
        return RULES["thread_factor"] * self.M + self.a >= self.Y + self.F


def parse(code: str, **opts) -> Shaft:
    if opts:
        raise ValueError("MISUMI cantilever shafts have no order options")
    return parse_hyphen(code, _read, Unread)


def _whole(text):
    return bool(text) and all(c in DIGITS for c in text) and not (len(text) > 1 and text[0] == "0")


def _number(text):
    parts = text.split(".")
    return len(parts) < 3 and all(p and all(c in DIGITS for c in p) for p in parts)


def _lettered(text, letter):
    return text.startswith(letter) and _number(text[len(letter):])


def _split(text):
    """(type, rest): the letters, then everything from the first digit."""
    for i, c in enumerate(text):
        if c in DIGITS:
            return text[:i], text[i:]
    return text, ""


def _joined(names, last):
    return last.join(filter(None, [", ".join(names[:-1]), names[-1]]))


def _usage(typ, kind, page):
    text = f"{typ} is ordered as {typ}<No.>-<Y>-F<F>"
    return text + page


def _taken(rest):
    """The fields of a code behind its type; None when it is not written as the page prints it."""
    parts = rest.split("-")
    no = parts[0]
    number = no[:-1] if no.endswith("A") else no
    if not _whole(number) or len(parts) < 3:
        return None
    if not (_number(parts[1]) and _lettered(parts[2], "F")):
        return None
    got = {"no": no, "number": number, "Y": parts[1], "F": parts[2][1:]}
    left = parts[3:]
    got["options"] = left
    return got


def _check_row(typ, kind, got, page):
    no, number, rows = got["no"], got["number"], SIZES[DESIGNS[kind["design"]]]
    if no not in rows:
        near = number if number != no else number + "A"
        if near in rows:
            raise ValueError(f"{typ}{no}: no No. {no} is listed for {typ}{page}; did you mean {typ}{near}?")
        raise ValueError(f"{typ}{no}: No. {no} is not listed for {typ}{page}")
    return rows[no]


def _check_lengths(text, typ, row, got, page):
    for letter in ("Y", "F"):
        value = got.get(letter)
        if value is None:
            continue
        if not _whole(value):
            why = "takes 1 mm steps" if "." in value else "is written without a leading zero"
            raise ValueError(f"{text}: {letter} {why}{page}")
        low, high = int(row[letter.lower() + "_min"]), int(row[letter.lower() + "_max"])
        if len(value) > 9 or not low <= int(value) <= high:
            raise ValueError(f"{text}: {letter} must be {low} to {high} for {typ}{got['no']}{page}")


def _check_options(text, typ, shape, got, page):
    seen = []
    for option in got["options"]:
        if option == "SET":
            raise ValueError(f"{text}: SET adds a retaining ring, whose dimensions are not printed, so it is not modeled; "
                             f"order the shaft without -SET{page}")
        if option[:2] in NOT_MODELED:
            raise ValueError(f"{text}: the alteration {option[:2]} is printed but not modeled{page}")
        if option not in OPTIONS:
            raise Unread(f"{text}: {option} is not an alteration of {typ}; the page lists YKC, WSC, APC, FW, MM, YC and SET{page}")
        if option == "WSC" and shape == "hex":
            raise ValueError(f"{text}: WSC applies to the standard and stepped types only{page}")
        if option in seen:
            raise ValueError(f"{text}: duplicate {option}{page}")
        seen.append(option)


def _check_pilot(text, row, got, page):
    """APC: the alteration table names the tapped hole of each D; where it is another one than the size table's, the pilot is not made."""
    no, M = got["no"], int(row["M"])
    if no == "8A":
        raise ValueError(f"{text}: for 8A the page prints a pilot depth of 2 mm beside a pilot drawn 5 long, so APC is not made for it{page}")
    printed = APC_ROWS.get(no) or APC_ROWS[got["number"]]
    if printed != M:
        raise ValueError(f"{text}: the APC table prints M{printed} where the size table prints M{M} for No. {no}, so APC is not made for it{page}")
    if RULES["thread_factor"] * M + row["a"] >= int(got["Y"]) + int(got["F"]):
        raise ValueError(f"{text}: the tapped hole goes through at this length, and the page does not say how deep it is with APC{page}")


def _read(code: str) -> Shaft:
    text = code.strip().upper()
    typ, rest = _split(text)
    kind = TYPES.get(typ)
    if kind is None or not rest:
        raise ValueError(f"`{text}` is not a MISUMI cantilever shaft (bolt mount, with retaining ring groove) ordering code")
    shape = DESIGNS[kind["design"]]
    page = PAGES[shape]
    got = _taken(rest)
    if got is None:
        raise Unread(_usage(typ, kind, page))
    row = _check_row(typ, kind, got, page)
    _check_lengths(text, typ, row, got, page)
    _check_options(text, typ, shape, got, page)
    if "APC" in got["options"]:
        _check_pilot(text, row, got, page)
    return _shaft(typ, kind, shape, row, got)


def _shaft(typ, kind, shape, row, got):
    no, Y, seen = got["no"], int(got["Y"]), got["options"]
    flats = 0
    if shape != "hex":
        flats = Y if Y < RULES["flats_from"] else RULES["flats_length"]
        if shape == "stepped" and row["W"] >= row["V"]:
            flats = RULES["step_collar"]
    name = f"{typ}{no}-{Y}-F{got['F']}"
    name += "".join("-" + o for o in OPTIONS if o in seen)
    M = int(row["M"])
    return Shaft(code=name, part_type=typ, design=kind["design"], shape=shape, no=no, D=row["D"], M=M, Y=Y, F=int(got["F"]),
                 d=row["d"], m=row["m"], n=row["n"], d_upper=row["d_upper"], d_lower=row["d_lower"],
                 a=row["a"],
                 apc="APC" in seen,
                 H=row.get("H"), W=row.get("W"), V=row.get("V"), B=row.get("B"), C=row.get("C"), flats=flats, four="WSC" in seen,
                 ykc="YKC" in seen, material=kind["material"], surface=kind["surface"], page=str(row["page"]), source=row["source"],
                 D_upper=row["D_upper"], D_lower=row["D_lower"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["FXHA12-5-F15", "PLXHA10-20-F35"]:
        print(parse(c))
