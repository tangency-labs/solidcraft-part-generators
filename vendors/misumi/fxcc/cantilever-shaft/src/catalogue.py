"""MISUMI cantilever shafts, threaded pilot, with threaded end: ordering-code parser and catalog dimensions.

Source (every printed number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.924-925, "Cantilever
Shafts (Pilot - Both Ends Threaded)": standard (FXCC), stepped (FXDC) and hex (LXCC) collars.
Code: <type><No.>-<Y>-F<F>-G<G>[-N<N>]-MA<size>[-YKC][-WSC], for example FXCC8-15-F25-G5-MA5 or
PFXNCC10-27-F10-G5-N10-MA6. Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the same codes with the same words.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as parse_hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = {"fxcc-standard": "standard", "fxcc-stepped": "stepped", "fxcc-hex": "hex"}
TEXT = ("key", "source", "status", "MA", "dash")
SIZES = {shape: {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / (shape + ".csv"))}
         for shape in DESIGNS.values()}
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
RULES = {r["key"]: float(r["value"]) for r in read_csv(DATA / "rules.csv")}
THREADS = {r["key"]: r for r in read_csv(DATA / "thread.csv")}
OPTIONS = ("YKC", "WSC")
PAGES = {"standard": " (2019 US catalog pp.924-925)", "stepped": " (2019 US catalog pp.924-925)", "hex": " (2019 US catalog p.925)"}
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
    F: int                     # between the two shoulders
    MA: int                    # end thread
    fine: bool                 # MSC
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
        return self.Y + self.F + RULES["thread_factor"] * self.MA

    @property
    def relieved(self):        # the end thread has an undercut; none when D = MA
        return self.MA < self.D

    @property
    def thread(self):          # the end thread, with the printed ranges of its undercut
        return THREADS[("MSC" if self.fine else "MA") + str(self.MA)]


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
    text += "-MA<size>, or -MSC<size> for fine thread"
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
    letters = next((k for k in ("MSC", "MA") if left and _lettered(left[0], k)), None)
    if letters is None:
        return None
    got["letters"], got["size"], left = letters, left[0][len(letters):], left[1:]
    got["options"] = left
    return got


def _check_row(typ, kind, got, page):
    no, number, rows = got["no"], got["number"], SIZES[DESIGNS[kind["design"]]]
    if no == "5A" and kind["design"] == "fxcc-standard":
        raise ValueError(f"{typ}5A: the page prints W 17 with H 13 for No. 5A, flats wider than the collar, so it is not made{page}")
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
    letters, size = got["letters"], got["size"]
    if not _whole(size):
        raise ValueError(f"{text}: {letters} is a whole size written without a leading zero{page}")
    printed = row["MA"].split(" ")
    listed = [p.strip("()") for p in printed]
    if size not in listed:
        raise ValueError(f"{text}: {typ}{got['no']} takes the end thread sizes {_joined(listed, ' and ')}{page}")
    if letters == "MA" and f"({size})" in printed:
        fixed = text.replace(f"-MA{size}", f"-MSC{size}")
        raise ValueError(f"{text}: M{size} is fine thread only and is ordered as MSC{size}{page}; did you mean {fixed}?")
    if letters == "MSC" and "MSC" + size not in THREADS:
        raise ValueError(f"{text}: the fine thread tables list no M{size}{page}")


def _check_options(text, typ, shape, got, page):
    seen = []
    for option in got["options"]:
        if option not in OPTIONS:
            raise Unread(f"{text}: {option} is not an alteration of {typ}; the page lists YKC, WSC and MSC{page}")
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
        raise ValueError(f"`{text}` is not a MISUMI cantilever shaft (threaded pilot, with threaded end) ordering code")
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
    name += f"-{got['letters']}{got['size']}"
    name += "".join("-" + o for o in OPTIONS if o in seen)
    M = int(row["M"])
    return Shaft(code=name, part_type=typ, design=kind["design"], shape=shape, no=no, D=row["D"], M=M, Y=Y, F=int(got["F"]),
                 P=row["P"], G=int(got["G"]), L=int(got["N"]) if "N" in got else RULES["thread_factor"] * M,
                 MA=int(got["size"]), fine=got["letters"] == "MSC",
                 H=row.get("H"), W=row.get("W"), V=row.get("V"), B=row.get("B"), C=row.get("C"), flats=flats, four="WSC" in seen,
                 ykc="YKC" in seen, material=kind["material"], surface=kind["surface"], page=str(row["page"]), source=row["source"],
                 D_upper=row["D_upper"], D_lower=row["D_lower"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["FXCC8-15-F25-G5-MA5", "PFXNCC10-27-F10-G5-N10-MA6"]:
        print(parse(c))
