"""MISUMI cantilever shafts for tension, with tapped end: ordering-code parser and catalog dimensions.

Source (every printed number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.936-937, "Cantilever Shafts
(For Tension)": standard (FXKB) and stepped (FXLB) types. Code: <type><No.>-<Y>-F<F>-G<G>[-N<N>]-MA<size>[-YKC], for example
FXKB20A-20-F12-G8-MA10 or FXNKB12-15-F21-G5-N14-MA6. Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the same codes with the same
words.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as parse_hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = {"fxkb-standard": False, "fxkb-stepped": True}          # stepped: the boss V beside the hexagon
TEXT = ("key", "source", "status", "MA")
SIZES = {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / "sizes.csv")}
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
RULES = {r["key"]: float(r["value"]) for r in read_csv(DATA / "rules.csv")}
TABLE1 = {int(r["key"]): r["yf_min"] for r in read_csv(DATA / "table1.csv")}
# Tap drills, appearance only: the nominal diameter minus the coarse pitch, as a drill size.
TAP_DRILL = {3: 2.5, 4: 3.3, 5: 4.2, 6: 5.0, 8: 6.8, 10: 8.5, 12: 10.2, 16: 14.0, 20: 17.5}
NOT_MODELED = ("SC", "MTC")                    # printed alterations that change the shape and are not drawn
PAGE = " (2019 US catalog pp.936-937)"
DIGITS = "0123456789"


class Unread(ValueError):
    """The code is not written as the catalog prints it."""


@dataclass
class Shaft:
    code: str
    part_type: str
    design: str
    stepped: bool
    no: str
    D: float                   # shaft
    P: float                   # pilot
    M: int                     # mount thread
    G: int                     # plain pilot between the thread and the hexagon
    N: int                     # length of the mount thread
    Y: int                     # hexagon; stepped: hexagon and boss
    F: int                     # shoulder to the end face
    MA: int                    # tapped hole in the end face
    B: float                   # hexagon across flats
    C: float                   # hexagon across corners, reference
    V: float | None            # boss, stepped only
    ykc: bool
    material: str
    surface: str
    page: str
    source: str
    D_upper: float
    D_lower: float

    @property
    def end(self):             # x of the far end face; x = 0 is the hexagon's face on the mount side
        return self.Y + self.F

    @property
    def start(self):           # x of the thread's end face
        return -self.G - self.N

    @property
    def hexagon(self):         # length of the hexagon
        return self.Y - RULES["boss_length"] if self.stepped else self.Y


def parse(code: str, **opts) -> Shaft:
    if opts:
        raise ValueError("MISUMI cantilever shafts have no order options")
    return parse_hyphen(code, _read, Unread)


def _digits(text):
    return bool(text) and all(c in DIGITS for c in text)


def _whole(text):
    return _digits(text) and not (len(text) > 1 and text[0] == "0")


def _number(text):
    parts = text.split(".")
    return len(parts) < 3 and all(_digits(p) for p in parts)


def _lettered(text, letters):
    return text.startswith(letters) and _number(text[len(letters):])


def _split(text):
    """(type, rest): the letters, then everything from the first digit."""
    for i, c in enumerate(text):
        if c in DIGITS:
            return text[:i], text[i:]
    return text, ""


def _joined(names, last):
    return last.join(filter(None, [", ".join(names[:-1]), names[-1]]))


def _usage(typ, kind):
    text = f"{typ} is ordered as {typ}<No.>-<Y>-F<F>-G<G>"
    if kind["thread"] == "configurable":
        text += "-N<N>"
    text += "-MA<size>"
    return text + PAGE


def _taken(rest):
    """The fields of a code behind its type; None when it is not written as the page prints it."""
    parts = rest.split("-")
    no = parts[0]
    number = no[:-1] if no.endswith("A") else no
    if not _whole(number) or len(parts) < 4:
        return None
    if not (_number(parts[1]) and _lettered(parts[2], "F") and _lettered(parts[3], "G")):
        return None
    got = {"no": no, "number": number, "Y": parts[1], "F": parts[2][1:], "G": parts[3][1:]}
    left = parts[4:]
    if left and _lettered(left[0], "N"):
        got["N"], left = left[0][1:], left[1:]
    if not left or not _lettered(left[0], "MA"):
        return None
    got["size"], left = left[0][2:], left[1:]
    got["options"] = left
    return got


def _check_row(typ, got):
    no, number = got["no"], got["number"]
    if no == "17":
        raise ValueError(f"{typ}17: the page prints B 22 with (C) 27.5 for No. 17, which no regular hexagon has, so it is not made{PAGE}")
    if no not in SIZES:
        near = number if number != no else number + "A"
        if near in SIZES:
            raise ValueError(f"{typ}{no}: no No. {no} is listed for {typ}{PAGE}; did you mean {typ}{near}?")
        raise ValueError(f"{typ}{no}: No. {no} is not listed for {typ}{PAGE}")
    return SIZES[no]


def _check_thread_length(text, typ, rest, kind, row, got):
    if kind["thread"] == "configurable" and "N" not in got:
        raise Unread(f"{text}: {typ} needs the thread length, -N<N> after -G<G>{PAGE}")
    if kind["thread"] == "fixed" and "N" in got:
        other = typ.replace("X", "XN") + rest
        try:
            _read(other)
            also = f"; did you mean {other}?"
        except ValueError:
            also = ""
        raise ValueError(f"{text}: {typ} has the fixed thread length N {row['N']:g} and takes no N{PAGE}{also}")


def _check_lengths(text, typ, row, got):
    for letter in ("Y", "F", "G", "N"):
        value = got.get(letter)
        if value is None:
            continue
        if not _whole(value):
            why = "takes 1 mm steps" if "." in value else "is written without a leading zero"
            raise ValueError(f"{text}: {letter} {why}{PAGE}")
        low, high = int(row[letter.lower() + "_min"]), int(row[letter.lower() + "_max"])
        if len(value) > 9 or not low <= int(value) <= high:
            raise ValueError(f"{text}: {letter} must be {low} to {high} for {typ}{got['no']}{PAGE}")


def _check_end(text, typ, row, got):
    size = got["size"]
    if not _whole(size):
        raise ValueError(f"{text}: MA is a whole size written without a leading zero{PAGE}")
    listed = row["MA"].split(" ")
    if size not in listed:
        raise ValueError(f"{text}: {typ}{got['no']} takes the end hole MA {_joined(listed, ' or ')}{PAGE}")
    least = TABLE1[int(size)]
    if int(got["Y"]) + int(got["F"]) < float(least):
        raise ValueError(f"{text}: Y + F must be {least} or more for MA{size}, Table 1{PAGE}")


def _check_options(text, typ, got):
    seen = []
    for option in got["options"]:
        if option in NOT_MODELED:
            raise ValueError(f"{text}: the alteration {option} is printed but not modeled{PAGE}")
        if option != "YKC":
            raise Unread(f"{text}: {option} is not an alteration of {typ}; the page lists YKC, SC and MTC{PAGE}")
        if option in seen:
            raise ValueError(f"{text}: duplicate {option}{PAGE}")
        seen.append(option)


def _read(code: str) -> Shaft:
    text = code.strip().upper()
    typ, rest = _split(text)
    kind = TYPES.get(typ)
    if kind is None or not rest:
        raise ValueError(f"`{text}` is not a MISUMI cantilever shaft (for tension, with tapped end) ordering code")
    got = _taken(rest)
    if got is None:
        raise Unread(_usage(typ, kind))
    row = _check_row(typ, got)
    _check_thread_length(text, typ, rest, kind, row, got)
    _check_lengths(text, typ, row, got)
    _check_end(text, typ, row, got)
    _check_options(text, typ, got)
    return _shaft(typ, kind, row, got)


def _shaft(typ, kind, row, got):
    stepped, ykc = DESIGNS[kind["design"]], "YKC" in got["options"]
    name = f"{typ}{got['no']}-{got['Y']}-F{got['F']}-G{got['G']}"
    if "N" in got:
        name += f"-N{got['N']}"
    name += f"-MA{got['size']}"
    if ykc:
        name += "-YKC"
    return Shaft(code=name, part_type=typ, design=kind["design"], stepped=stepped, no=got["no"], D=row["D"], P=row["P"], M=int(row["M"]),
                 G=int(got["G"]), N=int(got["N"]) if "N" in got else int(row["N"]), Y=int(got["Y"]), F=int(got["F"]),
                 MA=int(got["size"]),
                 B=row["B"], C=row["C"], V=row["V"] if stepped else None, ykc=ykc, material=kind["material"], surface=kind["surface"],
                 page="936", source=row["source"], D_upper=row["D_upper"], D_lower=row["D_lower"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["FXKB20A-20-F12-G8-MA10", "FXNKB12-15-F21-G5-N14-MA6"]:
        print(parse(c))
