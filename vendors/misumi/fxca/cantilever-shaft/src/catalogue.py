"""MISUMI cantilever shafts with a threaded pilot and a retaining ring groove: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.920-921, "Cantilever Shafts
(Pilot - Threaded with Retaining Ring Groove)": standard (FXCA), stepped (FXDA) and hex (LXCA) collars.
Code: <type><No.>-<Y>-F<F>-G<G>[-N<N>][-YKC][-WSC], for example FXCA12-12-F15-G6 or LXNCA20-25-F30-G10-N40. Public pages only; no
MISUMI CAD. parametric/*/generator.rhai refuses the same codes with the same words.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as parse_hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = {"fxca-shaft": "standard", "fxda-shaft": "stepped", "lxca-shaft": "hex"}
TEXT = ("key", "source", "status")
SIZES = {shape: {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / (shape + ".csv"))}
         for shape in DESIGNS.values()}
TYPES = {r["key"]: {k: v if k in ("d_least", "no_most") else num(v) for k, v in r.items()} for r in read_csv(DATA / "types.csv")}
RULES = {r["key"]: float(r["value"]) for r in read_csv(DATA / "rules.csv")}
PAGE = " (2019 US catalog p.920)"
HEX_PAGE = " (2019 US catalog p.921)"
# Codes that are printed wrong or look printed: the code, and why.
NOT_TYPES = {"SLXNC": ("SLXNCA", "p.921 prints SLXNC once; the type table prints SLXNCA"),
             "HFXNCA": ("HFXCA", "no HFXNCA is offered: HFXCA has the fixed thread length only")}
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
    D: float                   # journal
    P: float                   # pilot and thread size
    M: int
    d: float                   # groove root
    m: float                   # groove width
    n: float                   # groove near wall to the end face
    Y: int                     # collar, stepped: collar and boss
    F: int                     # collar face to groove near wall
    G: int                     # plain pilot
    N: float                   # thread length
    H: float | None            # round collar
    W: float | None            # across the flats
    V: float | None            # stepped boss
    B: float | None            # hex across flats
    C: float | None            # hex across corners, reference
    flats: float               # length of the wrench flats from the thread-side collar face; 0 for hex
    four: bool                 # WSC
    ykc: bool
    material: str
    surface: str
    page: str
    source: str
    D_upper: float
    D_lower: float
    d_upper: float
    d_lower: float


def parse(code: str, **opts) -> Shaft:
    if opts:
        raise ValueError("MISUMI cantilever shafts have no order options")
    return parse_hyphen(code, _read, Unread)


def _whole(text):
    return bool(text) and all(c in DIGITS for c in text) and not (len(text) > 1 and text[0] == "0")


def _number(text):
    parts = text.split(".")
    return len(parts) < 3 and all(p and all(c in DIGITS for c in p) for p in parts)


def _split(text):
    """(type, rest): the letters, then everything from the first digit."""
    for i, c in enumerate(text):
        if c in DIGITS:
            return text[:i], text[i:]
    return text, ""


def _usage(typ, thread):
    n = "-N<N>" if thread == "configurable" else ""
    return f"{typ} is ordered as {typ}<No.>-<Y>-F<F>-G<G>{n}"


def _read(code: str) -> Shaft:
    text = code.strip().upper()
    typ, rest = _split(text)
    wrong = f"`{text}` is not a MISUMI cantilever shaft ordering code"
    if typ in NOT_TYPES:
        other, why = NOT_TYPES[typ]
        also = f"; did you mean {other}{rest}?" if typ == "SLXNC" else ""
        raise ValueError(f"{text}: {why}{also}")
    kind = TYPES.get(typ)
    if kind is None or not rest:
        raise ValueError(wrong)
    shape = DESIGNS[kind["design"]]
    page = HEX_PAGE if shape == "hex" else PAGE
    thread = kind["thread"]
    usage = _usage(typ, thread)
    parts = rest.split("-")
    no = parts[0]
    number = no[:-1] if no.endswith("A") else no
    if not _whole(number) or len(parts) < 4:
        raise Unread(usage + page)
    y, f, g = parts[1:4]
    if not (_number(y) and f.startswith("F") and _number(f[1:]) and g.startswith("G") and _number(g[1:])):
        raise Unread(usage + page)
    f, g, options = f[1:], g[1:], parts[4:]
    n = None
    if options and options[0].startswith("N") and _number(options[0][1:]):
        n, options = options[0][1:], options[1:]
    rows = SIZES[shape]
    if no not in rows:
        if number + "A" == no and number in rows:
            raise ValueError(f"{typ}{no}: no No. {no} is listed for {typ}{page}; did you mean {typ}{number}?")
        raise ValueError(f"{typ}{no}: No. {no} is not listed for {typ}{page}")
    row = rows[no]
    least, most = int(kind["d_least"]), int(kind["no_most"])
    if row["D"] < least:
        raise ValueError(f"{typ}{no}: {typ} is offered for D {least} and larger{page}")
    if int(number) > most:
        raise ValueError(f"{typ}{no}: {typ} is offered for No. 3 to {most} only{page}")
    if thread == "configurable" and n is None:
        raise Unread(f"{text}: {typ} needs the thread length, -N<N> after -G<G>{page}")
    if thread == "fixed" and n is not None:
        other = typ.replace("XCA", "XNCA")
        also = f"; did you mean {other}{rest}?" if other != typ and other in TYPES else ""
        raise ValueError(f"{text}: {typ} has the fixed thread length M x 1.5 and takes no N{page}{also}")
    for letter, value in (("Y", y), ("F", f), ("G", g), ("N", n)):
        if value is None:
            continue
        if not _whole(value):
            why = "takes 1 mm steps" if "." in value else "is written without a leading zero"
            raise ValueError(f"{text}: {letter} {why}{page}")
        low, high = int(row[letter.lower() + "_min"]), int(row[letter.lower() + "_max"])
        if not low <= int(value) <= high:
            raise ValueError(f"{text}: {letter} must be {low} to {high} for {typ}{no}{page}")
    seen = []
    for option in options:
        if option == "SET":
            raise ValueError(f"{text}: SET adds a retaining ring, whose dimensions are not printed, so it is not modeled; "
                             f"order the shaft without -SET{page}")
        if option not in ("YKC", "WSC"):
            raise Unread(f"{text}: {option} is not an alteration of {typ}; the page lists YKC, WSC and SET{page}")
        if option == "WSC" and shape == "hex":
            raise ValueError(f"{text}: WSC applies to the standard and stepped types only{page}")
        if option in seen:
            raise ValueError(f"{text}: duplicate {option}")
        seen.append(option)
    Y = int(y)
    four = "WSC" in seen
    flats = 0
    if shape != "hex":
        flats = Y if Y < RULES["flats_from"] else RULES["flats_length"]
        if shape == "stepped" and row["W"] >= row["V"]:
            flats = RULES["step_collar"]
    M = int(row["M"])
    N = int(n) if n is not None else RULES["thread_factor"] * M
    name = f"{typ}{no}-{y}-F{f}-G{g}" + (f"-N{n}" if n is not None else "")
    name += "".join("-" + o for o in ("YKC", "WSC") if o in seen)
    return Shaft(code=name, part_type=typ, design=kind["design"], shape=shape, no=no, D=row["D"], P=row["P"], M=M, d=row["d"], m=row["m"],
                 n=row["n"], Y=Y, F=int(f), G=int(g), N=N, H=row.get("H"), W=row.get("W"), V=row.get("V"), B=row.get("B"), C=row.get("C"),
                 flats=flats, four=four, ykc="YKC" in seen, material=kind["material"], surface=kind["surface"], page=str(row["page"]),
                 source=row["source"], D_upper=row["D_upper"], D_lower=row["D_lower"], d_upper=row["d_upper"], d_lower=row["d_lower"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["FXCA12-12-F15-G6", "LXNCA20-25-F30-G10-N40"]:
        print(parse(c))
