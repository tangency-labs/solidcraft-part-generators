"""MISUMI flanged cantilever shafts, with threaded end: ordering-code parser and catalog dimensions.

Source (every printed number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.934-935, "Cantilever Shafts
(Flanged)": round flange FXFC, PFXFC, SFXFC. Code: <type><No.>-<Y>-F<F>-M<size>|-MSC<size>[-YKC][-APC], for example
PFXFC10-20-F40-MSC10-APC or FXFC20-30-F45-M12. Public pages only; no MISUMI CAD. parametric/*/generator.rhai refuses the same codes with the same words.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from runtime.hyphen import parse as parse_hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = {"fxfc-round": "round"}
TEXT = ("key", "source", "status", "M")
SIZES = {form: {r["key"]: {k: v if k in TEXT else num(v) for k, v in r.items()} for r in read_csv(DATA / (form + ".csv"))}
         for form in DESIGNS.values()}
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
RULES = {r["key"]: float(r["value"]) for r in read_csv(DATA / "rules.csv")}
PILOTS = {int(r["key"]): float(r["apc"]) for r in read_csv(DATA / "apc.csv")}
THREADS = {r["key"]: r for r in read_csv(DATA / "thread.csv")}
OPTIONS = ("YKC", "APC")
DASHED = ("35", "40", "50")                    # the page shows a dash for SFXFC
PAGE = " (2019 US catalog p.935)"
DIGITS = "0123456789"


class Unread(ValueError):
    """The code is not written as the catalog prints it."""


@dataclass
class Shaft:
    code: str
    part_type: str
    design: str
    form: str                  # round or compact
    no: str
    D: float                   # shaft
    Y: int                     # mount face to the shoulder: flange and boss
    F: int                     # shoulder to the end thread with its undercut
    M: int                     # end thread
    fine: bool                 # MSC
    V: float                   # boss
    H: float                   # flange
    T: float                   # flange thickness
    m1: int                    # tapped mounting holes
    d1: float                  # their counterbore
    d2: float                  # their bore
    h: float                   # depth of the counterbore
    pitch: float               # circle or distance of the holes: P.C.D., A
    W: float | None            # across the flats of the compact flange
    pilot: float               # diameter of the APC pilot; 0 without APC
    ykc: bool
    material: str
    surface: str
    page: str
    source: str
    D_upper: float
    D_lower: float

    @property
    def end(self):             # x of the far end face; x = 0 is the mount face of the flange
        return self.Y + self.F + RULES["thread_factor"] * self.M

    @property
    def start(self):           # x of the face on the mount side
        return -RULES["apc_length"] if self.pilot else 0

    @property
    def holes(self):           # (y, z) of the mounting holes
        r = self.pitch / 2
        return [(0, r), (0, -r)] + ([(r, 0), (-r, 0)] if self.form == "round" else [])

    @property
    def relieved(self):        # the end thread has an undercut; none when D = M
        return self.M < self.D

    @property
    def thread(self):          # the end thread, with the printed ranges of its undercut
        return THREADS[("MSC" if self.fine else "M") + str(self.M)]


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
    letters = next((k for k in ("MSC", "M") if left and _lettered(left[0], k)), None)
    if letters is None:
        return None
    got["letters"], got["size"], left = letters, left[0][len(letters):], left[1:]
    got["options"] = left
    return got


def _check_row(typ, sizes, got):
    no, number = got["no"], got["number"]
    if no not in sizes:
        near = number if number != no else number + "A"
        if near in sizes:
            raise ValueError(f"{typ}{no}: no No. {no} is listed for {typ}{PAGE}; did you mean {typ}{near}?")
        raise ValueError(f"{typ}{no}: No. {no} is not listed for {typ}{PAGE}")
    if typ == "SFXFC" and no in DASHED:
        raise ValueError(f"{typ}{no}: the page shows a dash: {typ} is not offered as No. {no}; FXFC and PFXFC are{PAGE}")
    return sizes[no]


def _check_lengths(text, typ, row, got):
    for letter in ("Y", "F"):
        value = got[letter]
        if not _whole(value):
            why = "takes 1 mm steps" if "." in value else "is written without a leading zero"
            raise ValueError(f"{text}: {letter} {why}{PAGE}")
        low, high = int(row[letter.lower() + "_min"]), int(row[letter.lower() + "_max"])
        if len(value) > 9 or not low <= int(value) <= high:
            raise ValueError(f"{text}: {letter} must be {low} to {high} for {typ}{got['no']}{PAGE}")


def _check_end(text, typ, row, got):
    letters, size = got["letters"], got["size"]
    if not _whole(size):
        raise ValueError(f"{text}: {letters} is a whole size written without a leading zero{PAGE}")
    printed = row["M"].split(" ")
    listed = [p.strip("()") for p in printed]
    if size not in listed:
        raise ValueError(f"{text}: {typ}{got['no']} takes the end thread sizes {_joined(listed, ' and ')}{PAGE}")
    if letters == "M" and f"({size})" in printed:
        near = "-".join(f"MSC{size}" if part == f"M{size}" else part for part in text.split("-"))
        raise ValueError(f"{text}: M{size} is fine thread only and is ordered as MSC{size}{PAGE}; did you mean {near}?")
    if letters == "MSC" and "MSC" + size not in THREADS:
        raise ValueError(f"{text}: the fine thread tables do not print both a pitch and an undercut for M{size}{PAGE}")


def _check_options(text, typ, got):
    seen = []
    for option in got["options"]:
        if option not in OPTIONS:
            raise Unread(f"{text}: {option} is not an alteration of {typ}; the page lists YKC, APC and MSC{PAGE}")
        if option in seen:
            raise ValueError(f"{text}: duplicate {option}{PAGE}")
        seen.append(option)


def _read(code: str) -> Shaft:
    text = code.strip().upper()
    typ, rest = _split(text)
    kind = TYPES.get(typ)
    if kind is None or not rest:
        raise ValueError(f"`{text}` is not a MISUMI flanged cantilever shaft (with threaded end) ordering code")
    got = _taken(rest)
    if got is None:
        raise Unread(f"{typ} is ordered as {typ}<No.>-<Y>-F<F>-M<size>, or -MSC<size> for fine thread{PAGE}")
    row = _check_row(typ, SIZES[DESIGNS[kind["design"]]], got)
    _check_lengths(text, typ, row, got)
    _check_end(text, typ, row, got)
    _check_options(text, typ, got)
    return _shaft(typ, kind, row, got)


def _shaft(typ, kind, row, got):
    name = f"{typ}{got['no']}-{got['Y']}-F{got['F']}"
    name += f"-{got['letters']}{got['size']}"
    name += "".join("-" + o for o in OPTIONS if o in got["options"])
    return Shaft(code=name, part_type=typ, design=kind["design"], form=DESIGNS[kind["design"]], no=got["no"], D=row["D"], Y=int(got["Y"]),
                 F=int(got["F"]),
                 M=int(got["size"]), fine=got["letters"] == "MSC",
                 V=row["V"], H=row["H"], T=row["T"], m1=int(row["m1"]), d1=row["d1"], d2=row["d2"], h=row["h"], pitch=row["pitch"],
                 W=row.get("W"), pilot=PILOTS[int(row["D"])] if "APC" in got["options"] else 0, ykc="YKC" in got["options"],
                 material=kind["material"], surface=kind["surface"], page="935", source=row["source"], D_upper=row["D_upper"],
                 D_lower=row["D_lower"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["PFXFC10-20-F40-MSC10-APC", "FXFC20-30-F45-M12"]:
        print(parse(c))
