"""MISUMI bottom mount shaft supports, machined (SHSC, SHBM, SHSB, SHSA set screw; SHSB* slit): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.318-319; S2, p.2409, the coarse pitch of the
threads. Codes: <type><D>-<H> with a listed H, or <type><D>-HC<height> (standard types). Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI bottom mount shaft supports"


def _load(name, key="key"):
    return {str(r[key]): {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
NOT_PRINTED = _load("not-printed-types.csv")
THREADS = _load("threads.csv")
TABLES = {("set-screw", "standard"): _load("set-screw-sizes.csv", "D"), ("set-screw", "wide"): _load("set-screw-wide-sizes.csv", "D"),
          ("slit", "standard"): _load("slit-sizes.csv", "D"), ("slit", "wide"): _load("slit-wide-sizes.csv", "D")}
PAGES = {"set-screw": "(2019 US catalog p.318)", "slit": "(2019 US catalog p.319)"}
PAGE_NUMBER = {"set-screw": 318, "slit": 319}

# SolidCraft takes one separator between the type and D, and ignores case; the other hyphens are part of the code.
TYPE = re.compile(rf"^({'|'.join(sorted([*TYPES, *NOT_PRINTED], key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
NUMBER = r"[0-9][0-9.]*"
REST = re.compile(rf"^([0-9]+)-((?:HC)?{NUMBER}|{NUMBER}-HC{NUMBER})$")
WHOLE_OR_DECIMAL = re.compile(r"^([0-9]+)(?:\.([0-9]+))?$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass(frozen=True)
class Support:
    code: str
    part_type: str
    shape: str              # set-screw or slit
    series: str             # standard or wide
    size: str
    height: float           # the listed H, or HC
    thickness: float        # printed T; in parentheses for aluminum
    spec: dict              # the printed row of this D
    kind: dict              # the printed row of this type

    @property
    def row(self):
        """The recipe's configuration row."""
        if self.series == "wide":
            return "W" + self.size
        return ("A" if self.thickness != self.spec["T"] else "") + self.size

    @property
    def two(self):
        """The wide D 30-40: two screws and four mounting taps."""
        return self.series == "wide" and int(self.size) >= 30


def accessories(part):
    """The accessories of the type table; the note beside each wide table gives D 30 to 40 two screws (set screws on the set screw type)."""
    text = part.kind["accessories"]
    if not part.two:
        return text
    if part.shape == "set-screw":
        text = text.replace("head cap screw", "set screw")
    return "2" + text.removeprefix("1") + "s"


def printed(text):
    return [] if text in ("", None) else str(text).split("|")


def table(typ):
    return TABLES[TYPES[typ]["shape"], TYPES[typ]["series"]]


def sizes(typ):
    return list(table(typ))


def heights(typ, size):
    return printed(table(typ)[size]["heights"])


def page_of(typ):
    return PAGES[TYPES[typ]["shape"]]


def canonical(text):
    """035.50 as 35.5, 25.0 as 25; "" when the text is not a number."""
    m = WHOLE_OR_DECIMAL.match(text)
    if not m:
        return ""
    fraction = (m[2] or "").rstrip("0")
    return str(int(m[1])) + ("." + fraction if fraction else "")


def inside(typ, size, value):
    """H min < HC < H max of the listed H."""
    listed = heights(typ, size)
    return float(listed[0]) < float(value) < float(listed[-1])


def one_step(value):
    return "." not in value or len(value.split(".")[1]) == 1


def size_problem(typ, size, name):
    return f"{name}: D {size} mm is not listed for {typ} {page_of(typ)}; listed: {', '.join(sizes(typ))}"


def listed_problem(typ, size, height, name):
    listed = heights(typ, size)
    if height in listed:
        return ""
    text = f"{name}: H {height} mm is not listed for {typ}{size} {page_of(typ)}; listed: {', '.join(listed)}"
    value = canonical(height)
    if value in listed:
        return f"{text}; order {typ}{size}-{value}"
    if TYPES[typ]["series"] == "standard" and value and one_step(value) and inside(typ, size, value):
        return f"{text}; another height is ordered as HC: {typ}{size}-HC{value}"
    return text


def hc_problem(typ, size, given, name):
    value, listed = canonical(given), heights(typ, size)
    if TYPES[typ]["series"] == "wide":
        text = f"{name}: HC, the mounting height alteration, is not available for the wide types {page_of(typ)}"
        return text + (f"; order {typ}{size}-{value}" if value in listed else "")
    if not value or not one_step(value):
        return f"{name}: HC is written as HC and the height in 0.1 mm steps, as in HC35.6 {page_of(typ)}"
    if not inside(typ, size, value):
        text = f"{name}: HC {given} mm is not inside the range of {typ}{size} {page_of(typ)}: {listed[0]} < HC < {listed[-1]}"
        return text + (f"; order {typ}{size}-{value}" if value in listed else "")
    if value != given:
        return f"{name}: HC {given} mm is written {value}; order {typ}{size}-HC{value}"
    return ""


def both_problem(typ, size, height, name):
    """H and HC together: HC replaces H."""
    value = canonical(height.split("-HC")[1])
    text = f"{name}: HC replaces H, the code takes one of them {page_of(typ)}"
    if value and not hc_problem(typ, size, value, name):
        text += f"; order {typ}{size}-HC{value}"
    return text


def problem(typ, size, height):
    """Why the catalog does not offer the code, or "" when it does. The design's generator.rhai gives the same words."""
    name = f"{typ}{size}-{height}"
    if size not in sizes(typ):
        return size_problem(typ, size, name)
    if "-HC" in height:
        return both_problem(typ, size, height, name)
    if height.startswith("HC"):
        return hc_problem(typ, size, height[2:], name)
    return listed_problem(typ, size, height, name)


def known_type(typ, rest):
    """SHSBA with N10-20 is SHSBAN, which the page does not print."""
    more = re.match(r"[A-Z]*", rest)[0]
    longer = typ if typ in NOT_PRINTED else typ + more
    if longer in NOT_PRINTED:
        row = NOT_PRINTED[longer]
        raise ValueError(f"{longer} is not a printed type: {row['reason']}; nearest: {row['nearest']} (2019 US catalog p.{PAGE_NUMBER[row['shape']]})")
    if more:
        raise NotPrinted(f"`{typ}{rest}` is not a {NAME} ordering code")


def parse(code: str, **opts) -> Support:
    if opts:
        raise ValueError("MISUMI bottom mount shaft supports take no order options outside the code")
    text = code.strip().upper()
    m = TYPE.match(text) if text.isascii() else None
    if not m:
        raise NotPrinted(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m.groups()
    known_type(typ, rest)

    def read_code(whole):
        parts = REST.match(whole[len(typ):])
        if not parts:
            size = sizes(typ)[0]
            raise NotPrinted(f"{whole}: expected a code like {typ}{size}-{heights(typ, size)[0]}: type, D, then - and H as printed {page_of(typ)}")
        return _support(typ, parts[1], parts[2])

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _support(typ, size, height):
    if message := problem(typ, size, height):
        raise ValueError(message)
    kind, spec = TYPES[typ], table(typ)[size]
    thickness = spec["T_al"] if kind["aluminum"] == "yes" and "T_al" in spec else spec["T"]
    return Support(code=f"{typ}{size}-{height}", part_type=typ, shape=kind["shape"], series=kind["series"], size=size,
                   height=float(height.removeprefix("HC")), thickness=thickness, spec=spec, kind=kind)
