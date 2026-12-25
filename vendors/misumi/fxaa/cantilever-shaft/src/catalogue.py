"""MISUMI cantilever shafts, threaded, with retaining ring groove: ordering-code parser and catalog dimensions.

Source (every printed number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.914-915, "Cantilever
Shafts (Threaded with Retaining Ring Groove)": standard (FXAA), stepped (FXBA) and hex (LXAA) collars.
Code: <type><No.>-<Y>-F<F>[-N<N>][-YKC][-WSC], for example FXAA10-25-F18 or
PLXNAA12-15-F25-N12. Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the same codes with the same words.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as parse_hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = {"fxaa-standard": "standard", "fxaa-stepped": "stepped", "fxaa-hex": "hex"}
TEXT = ("key", "source", "status")
SIZES = {shape: {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / (shape + ".csv"))}
         for shape in DESIGNS.values()}
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
RULES = {r["key"]: float(r["value"]) for r in read_csv(DATA / "rules.csv")}
UNDERCUTS = {int(r["key"]): r for r in read_csv(DATA / "undercut.csv")}
OPTIONS = ("YKC", "WSC")
PAGES = {"standard": " (2019 US catalog pp.914-915)", "stepped": " (2019 US catalog pp.914-915)", "hex": " (2019 US catalog p.915)"}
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
    M: int                     # mount thread
    L: float                   # mount thread: end face to the collar, undercut included
    Y: int                     # collar; stepped: collar and boss
    F: int                     # shoulder to the near wall of the groove
    d: float                   # groove root
    m: float                   # groove width
    n: float                   # near wall of the groove to the end face
    H: float | None            # round collar
    W: float | None            # across the flats
    V: float | None            # stepped boss
    B: float | None            # hex across flats
    C: float | None            # hex across corners, reference
    flats: float               # length of the wrench flats from the mount-side collar face; 0 for hex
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

    @property
    def end(self):             # x of the far end face; x = 0 is the mount-side collar face
        return self.Y + self.F + self.n

    @property
    def undercut(self):        # printed ranges of the mount thread's undercut
        return UNDERCUTS[self.M]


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
    if kind["thread"] == "configurable":
        text += "-N<N>"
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
    if left and _lettered(left[0], "N"):
        got["N"], left = left[0][1:], left[1:]
    got["options"] = left
    return got


def _check_row(typ, kind, got, page):
    no, number, rows = got["no"], got["number"], SIZES[DESIGNS[kind["design"]]]
    if no not in rows:
        near = number if number != no else number + "A"
        if near in rows:
            raise ValueError(f"{typ}{no}: no No. {no} is listed for {typ}{page}; did you mean {typ}{near}?")
        raise ValueError(f"{typ}{no}: No. {no} is not listed for {typ}{page}")
    least = int(kind["d_least"])
    if rows[no]["D"] < least:
        raise ValueError(f"{typ}{no}: {typ} is offered for D {least} and larger{page}")
    return rows[no]


def _check_thread_length(text, typ, rest, kind, got, page):
    if kind["thread"] == "configurable" and "N" not in got:
        raise Unread(f"{text}: {typ} needs the thread length, -N<N> after -F<F>{page}")
    if kind["thread"] == "fixed" and "N" in got:
        other = typ.replace("X", "XN")
        also = ""
        if other in TYPES:
            try:
                _read(other + rest)
                also = f"; did you mean {other}{rest}?"
            except ValueError:
                pass
        raise ValueError(f"{text}: {typ} has the fixed thread length M x 1.5 and takes no N{page}{also}")


def _check_lengths(text, typ, row, got, page):
    for letter in ("Y", "F", "N"):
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
        if option not in OPTIONS:
            raise Unread(f"{text}: {option} is not an alteration of {typ}; the page lists YKC, WSC and SET{page}")
        if option == "WSC" and shape == "hex":
            raise ValueError(f"{text}: WSC applies to the standard and stepped types only{page}")
        if option in seen:
            raise ValueError(f"{text}: duplicate {option}{page}")
        seen.append(option)


def _read(code: str) -> Shaft:
    text = code.strip().upper()
    typ, rest = _split(text)
    kind = TYPES.get(typ)
    if kind is None or not rest:
        raise ValueError(f"`{text}` is not a MISUMI cantilever shaft (threaded, with retaining ring groove) ordering code")
    shape = DESIGNS[kind["design"]]
    page = PAGES[shape]
    got = _taken(rest)
    if got is None:
        raise Unread(_usage(typ, kind, page))
    row = _check_row(typ, kind, got, page)
    _check_thread_length(text, typ, rest, kind, got, page)
    _check_lengths(text, typ, row, got, page)
    _check_options(text, typ, shape, got, page)
    return _shaft(typ, kind, shape, row, got)


def _shaft(typ, kind, shape, row, got):
    no, Y, seen = got["no"], int(got["Y"]), got["options"]
    flats = 0
    if shape != "hex":
        flats = Y if Y < RULES["flats_from"] else RULES["flats_length"]
        if shape == "stepped" and row["W"] >= row["V"]:
            flats = RULES["step_collar"]
    name = f"{typ}{no}-{Y}-F{got['F']}"
    if "N" in got:
        name += f"-N{got['N']}"
    name += "".join("-" + o for o in OPTIONS if o in seen)
    M = int(row["M"])
    return Shaft(code=name, part_type=typ, design=kind["design"], shape=shape, no=no, D=row["D"], M=M, Y=Y, F=int(got["F"]),
                 L=int(got["N"]) if "N" in got else RULES["thread_factor"] * M,
                 d=row["d"], m=row["m"], n=row["n"], d_upper=row["d_upper"], d_lower=row["d_lower"],
                 H=row.get("H"), W=row.get("W"), V=row.get("V"), B=row.get("B"), C=row.get("C"), flats=flats, four="WSC" in seen,
                 ykc="YKC" in seen, material=kind["material"], surface=kind["surface"], page=str(row["page"]), source=row["source"],
                 D_upper=row["D_upper"], D_lower=row["D_lower"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["FXAA10-25-F18", "PLXNAA12-15-F25-N12"]:
        print(parse(c))
