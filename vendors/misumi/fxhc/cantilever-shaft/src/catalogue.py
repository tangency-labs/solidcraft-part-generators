"""MISUMI cantilever shafts, bolt mount with threaded end: ordering-code parser and catalog dimensions.

Source (every printed number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.930-931, standard
(FXHC), stepped (FXJC) and hex (LXHC) collars. The collar's outer face has a tapped hole M; the far end has a thread MA.
Code: <type><No.>-<Y>-F<F>-MA<size> (MSC<size> for fine thread) [-YKC][-WSC][-APC], for example FXHC12-5-F15-MA8 or
FXHC15-20-F22-MSC15-APC. Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the same codes with the same words.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as parse_hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = {"fxhc-shaft": "standard", "fxjc-shaft": "stepped", "lxhc-shaft": "hex"}
TEXT = ("key", "MA", "F", "PF", "SF", "source", "status")
SIZES = {shape: {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / (shape + ".csv"))}
         for shape in DESIGNS.values()}
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
RULES = {r["key"]: float(r["value"]) for r in read_csv(DATA / "rules.csv")}
THREADS = {r["key"]: r for r in read_csv(DATA / "thread.csv")}
HOLES = {int(r["key"]): r["yf_min"] for r in read_csv(DATA / "holes.csv")}
# Tap drill of the hole, appearance only: the nominal diameter minus the coarse pitch, as a drill size.
TAP_DRILL = {3: 2.5, 4: 3.3, 6: 5.0, 8: 6.8, 10: 8.5, 12: 10.2, 16: 14.0, 20: 17.5}
OPTIONS = ("YKC", "WSC", "APC")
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
    D: float
    Y: int                     # mount face to the shoulder of the D section
    F: int                     # between the two shoulders
    MA: int                    # stud thread size
    fine: bool                 # MSC
    M: int                     # tapped hole
    H: float | None            # round collar
    W: float | None            # across the flats
    V: float | None            # stepped boss
    B: float | None            # hex across flats
    C: float | None            # hex across corners, reference
    flats: float               # length of the wrench flats from the mount face; 0 for hex
    four: bool                 # WSC
    apc: bool
    ykc: bool
    material: str
    surface: str
    page: str
    source: str
    D_upper: float
    D_lower: float

    @property
    def length(self):          # MA x 1.5, undercut included
        return RULES["thread_factor"] * self.MA

    @property
    def relieved(self):        # there is an undercut; none when D = MA
        return self.MA < self.D

    @property
    def thread(self):
        return THREADS[("MSC" if self.fine else "MA") + str(self.MA)]

    @property
    def g(self):               # undercut width, the middle of the printed range
        return round((float(self.thread["g_min"]) + float(self.thread["g_max"])) / 2, 3) if self.relieved else 0

    @property
    def f(self):               # undercut diameter, the middle of the printed range
        return round((float(self.thread["f_min"]) + float(self.thread["f_max"])) / 2, 3)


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


def _thread_token(token):
    """("MA" or "MSC", size text), or None."""
    for letters in ("MSC", "MA"):
        if token.startswith(letters) and _number(token[len(letters):]):
            return letters, token[len(letters):]
    return None


def _read(code: str) -> Shaft:
    text = code.strip().upper()
    typ, rest = _split(text)
    kind = TYPES.get(typ)
    if kind is None or not rest:
        raise ValueError(f"`{text}` is not a MISUMI bolt mount cantilever shaft ordering code")
    shape = DESIGNS[kind["design"]]
    page = " (2019 US catalog p.931)" if shape == "hex" else " (2019 US catalog p.930)"
    usage = f"{typ} is ordered as {typ}<No.>-<Y>-F<F>-MA<size>, or -MSC<size> for fine thread"
    parts = rest.split("-")
    no = parts[0]
    number = no[:-1] if no.endswith("A") else no
    if not _whole(number) or len(parts) < 4:
        raise Unread(usage + page)
    y, f, token = parts[1:4]
    thread = _thread_token(token)
    if not (_number(y) and f.startswith("F") and _number(f[1:]) and thread):
        raise Unread(usage + page)
    f, options = f[1:], parts[4:]
    letters, size = thread
    rows = SIZES[shape]
    if no not in rows:
        near = number if number != no else number + "A"
        if near in rows:
            raise ValueError(f"{typ}{no}: no No. {no} is listed for {typ}{page}; did you mean {typ}{near}?")
        raise ValueError(f"{typ}{no}: No. {no} is not listed for {typ}{page}")
    row = rows[no]
    if row[kind["column"]] != "yes":
        offered = [t for t, k in TYPES.items() if k["design"] == kind["design"] and row[k["column"]] == "yes"]
        raise ValueError(f"{typ}{no}: the page shows a dash: {typ} is not offered as No. {no}; "
                         f"No. {no} is offered as {' and '.join(offered)}{page}")
    for letter, value in (("Y", y), ("F", f)):
        if not _whole(value):
            why = "takes 1 mm steps" if "." in value else "is written without a leading zero"
            raise ValueError(f"{text}: {letter} {why}{page}")
        low, high = int(row[letter.lower() + "_min"]), int(row[letter.lower() + "_max"])
        if len(value) > 9 or not low <= int(value) <= high:
            raise ValueError(f"{text}: {letter} must be {low} to {high} for {typ}{no}{page}")
    if not _whole(size):
        raise ValueError(f"{text}: {letters} is a whole size written without a leading zero{page}")
    printed = row["MA"].split(" ")
    listed = [p.strip("()") for p in printed]
    if size not in listed:
        raise ValueError(f"{text}: {typ}{no} takes the thread sizes {', '.join(listed)}{page}")
    if letters == "MA" and f"({size})" in printed:
        fixed = text.replace(f"-MA{size}", f"-MSC{size}")
        raise ValueError(f"{text}: M{size} is fine thread only and is ordered as MSC{size}{page}; did you mean {fixed}?")
    if letters == "MSC" and "MSC" + size not in THREADS:
        raise ValueError(f"{text}: the fine thread tables list no M{size}{page}")
    seen = []
    for option in options:
        if option not in OPTIONS:
            raise Unread(f"{text}: {option} is not an alteration of {typ}; the page lists YKC, WSC, APC and MSC{page}")
        if option == "WSC" and shape == "hex":
            raise ValueError(f"{text}: WSC applies to the standard and stepped types only{page}")
        if option in seen:
            raise ValueError(f"{text}: duplicate {option}")
        seen.append(option)
    Y, F, M = int(y), int(f), int(row["M"])
    least = HOLES[M]
    if Y + F < float(least):
        raise ValueError(f"{text}: Y + F must be {least} or more for the M{M} tapped hole, Table 1{page}")
    flats = 0
    if shape != "hex":
        flats = Y if Y < RULES["flats_from"] else RULES["flats_length"]
        if shape == "stepped" and row["W"] >= row["V"]:
            flats = RULES["step_collar"]
    name = f"{typ}{no}-{y}-F{f}-{letters}{size}" + "".join("-" + o for o in OPTIONS if o in seen)
    return Shaft(code=name, part_type=typ, design=kind["design"], shape=shape, no=no, D=row["D"], Y=Y, F=F, MA=int(size),
                 fine=letters == "MSC", M=M, H=row.get("H"), W=row.get("W"), V=row.get("V"), B=row.get("B"), C=row.get("C"),
                 flats=flats, four="WSC" in seen, apc="APC" in seen, ykc="YKC" in seen, material=kind["material"],
                 surface=kind["surface"], page=str(row["page"]), source=row["source"], D_upper=row["D_upper"], D_lower=row["D_lower"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["FXHC12-5-F15-MA8", "FXHC15-20-F22-MSC15-APC"]:
        print(parse(c))
