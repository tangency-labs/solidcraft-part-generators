"""MISUMI cantilever shafts, threaded pilot, with tapped end: ordering-code parser and catalog dimensions.

Source (every printed number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.922-923, "Cantilever
Shafts (Pilot - Threaded with Tapped End)": standard (FXCB), stepped (FXDB) and hex (LXCB) collars.
Code: <type><No.>-<Y>-F<F>-G<G>[-N<N>]-MA<size>[-YKC][-WSC], for example FXCB8-15-F25-G5-MA4 or
PFXNCB10-27-F10-G5-N10-MA5. Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the same codes with the same words.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as parse_hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = {"fxcb-standard": "standard", "fxcb-stepped": "stepped", "fxcb-hex": "hex"}
TEXT = ("key", "source", "status", "MA", "dash")
SIZES = {shape: {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / (shape + ".csv"))}
         for shape in DESIGNS.values()}
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
RULES = {r["key"]: float(r["value"]) for r in read_csv(DATA / "rules.csv")}
TABLE1 = {int(r["key"]): r["yf_min"] for r in read_csv(DATA / "table1.csv")}
# Tap drills, appearance only: the nominal diameter minus the coarse pitch, as a drill size.
TAP_DRILL = {3: 2.5, 4: 3.3, 5: 4.2, 6: 5.0, 8: 6.8, 10: 8.5, 12: 10.2, 16: 14.0, 20: 17.5}
OPTIONS = ("YKC", "WSC")
PAGES = {"standard": " (2019 US catalog pp.922-923)", "stepped": " (2019 US catalog pp.922-923)", "hex": " (2019 US catalog p.923)"}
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
    P: float                   # pilot
    M: int                     # mount thread
    G: int                     # plain pilot between the thread and the collar
    L: float                   # length of the mount thread
    Y: int                     # collar; stepped: collar and boss
    F: int                     # shoulder to the end face
    MA: int                    # tapped hole in the end face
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

    @property
    def end(self):             # x of the far end face; x = 0 is the mount-side collar face
        return self.Y + self.F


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
    text += "-G<G>"
    if kind["thread"] == "configurable":
        text += "-N<N>"
    text += "-MA<size>"
    return text + page


def _taken(rest):
    """The fields of a code behind its type; None when it is not written as the page prints it."""
    parts = rest.split("-")
    no = parts[0]
    number = no[:-1] if no.endswith("A") else no
    if not _whole(number) or len(parts) < 4:
        return None
    if not (_number(parts[1]) and _lettered(parts[2], "F")):
        return None
    got = {"no": no, "number": number, "Y": parts[1], "F": parts[2][1:]}
    left = parts[3:]
    if not _lettered(left[0], "G"):
        return None
    got["G"], left = left[0][1:], left[1:]
    if left and _lettered(left[0], "N"):
        got["N"], left = left[0][1:], left[1:]
    if not left or not _lettered(left[0], "MA"):
        return None
    got["size"], left = left[0][2:], left[1:]
    got["options"] = left
    return got


def _check_row(typ, kind, got, page):
    no, number, rows = got["no"], got["number"], SIZES[DESIGNS[kind["design"]]]
    if no not in rows:
        near = number if number != no else number + "A"
        if near in rows:
            raise ValueError(f"{typ}{no}: no No. {no} is listed for {typ}{page}; did you mean {typ}{near}?")
        raise ValueError(f"{typ}{no}: No. {no} is not listed for {typ}{page}")
    dashes = rows[no]["dash"].split(" ")
    if typ in dashes:
        offered = [t for t, k in TYPES.items() if k["design"] == kind["design"] and t not in dashes]
        raise ValueError(f"{typ}{no}: the page shows a dash: {typ} is not offered as No. {no}; "
                         f"No. {no} is offered as {_joined(offered, ' and ')}{page}")
    return rows[no]


def _check_thread_length(text, typ, rest, kind, got, page):
    if kind["thread"] == "configurable" and "N" not in got:
        raise Unread(f"{text}: {typ} needs the thread length, -N<N> after -G<G>{page}")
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
    for letter in ("Y", "F", "G", "N"):
        value = got.get(letter)
        if value is None:
            continue
        if not _whole(value):
            why = "takes 1 mm steps" if "." in value else "is written without a leading zero"
            raise ValueError(f"{text}: {letter} {why}{page}")
        low, high = int(row[letter.lower() + "_min"]), int(row[letter.lower() + "_max"])
        if len(value) > 9 or not low <= int(value) <= high:
            raise ValueError(f"{text}: {letter} must be {low} to {high} for {typ}{got['no']}{page}")


def _check_end(text, typ, row, got, page):
    size = got["size"]
    if not _whole(size):
        raise ValueError(f"{text}: MA is a whole size written without a leading zero{page}")
    listed = row["MA"].split(" ")
    if size not in listed:
        raise ValueError(f"{text}: {typ}{got['no']} takes the end hole MA {_joined(listed, ' or ')}{page}")
    long = int(got["Y"]) + int(got["F"])
    least = TABLE1[int(size)]
    if long < float(least):
        raise ValueError(f"{text}: Y + F must be {least} or more for MA{size}, Table 1{page}")


def _check_options(text, typ, shape, got, page):
    seen = []
    for option in got["options"]:
        if option not in OPTIONS:
            raise Unread(f"{text}: {option} is not an alteration of {typ}; the page lists YKC and WSC{page}")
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
        raise ValueError(f"`{text}` is not a MISUMI cantilever shaft (threaded pilot, with tapped end) ordering code")
    shape = DESIGNS[kind["design"]]
    page = PAGES[shape]
    got = _taken(rest)
    if got is None:
        raise Unread(_usage(typ, kind, page))
    row = _check_row(typ, kind, got, page)
    _check_thread_length(text, typ, rest, kind, got, page)
    _check_lengths(text, typ, row, got, page)
    _check_end(text, typ, row, got, page)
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
    name += f"-G{got['G']}"
    if "N" in got:
        name += f"-N{got['N']}"
    name += f"-MA{got['size']}"
    name += "".join("-" + o for o in OPTIONS if o in seen)
    M = int(row["M"])
    return Shaft(code=name, part_type=typ, design=kind["design"], shape=shape, no=no, D=row["D"], M=M, Y=Y, F=int(got["F"]),
                 P=row["P"], G=int(got["G"]), L=int(got["N"]) if "N" in got else RULES["thread_factor"] * M,
                 MA=int(got["size"]),
                 H=row.get("H"), W=row.get("W"), V=row.get("V"), B=row.get("B"), C=row.get("C"), flats=flats, four="WSC" in seen,
                 ykc="YKC" in seen, material=kind["material"], surface=kind["surface"], page=str(row["page"]), source=row["source"],
                 D_upper=row["D_upper"], D_lower=row["D_lower"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["FXCB8-15-F25-G5-MA4", "PFXNCB10-27-F10-G5-N10-MA5"]:
        print(parse(c))
