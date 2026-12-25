"""MISUMI tapped metal washers (WTAB, TWTAB, FWTAB types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2318 "Metal Washers, Tapped".
Codes: <type><D>-<M>-<T> and <type>-D<D>-M<M>-T<T>, the last with -WSC<width>. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI tapped washer"
PAGE = "(2019 US catalog p.2318)"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
FORMS = _load("forms.csv")
FIELDS = {k: r["items"] for k, r in _load("fields.csv").items()}
SIZES = _load("sizes.csv")
THREADS = _load("threads.csv")
LIMITS = {k: float(r["value"]) for k, r in _load("limits.csv").items()}

TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})[ \-_/.]?(.*)$", re.I)
NUMBER = re.compile(r"^(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?$")
WORD = re.compile(r"^[A-Z][A-Z0-9.]*$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Washer:
    code: str
    part_type: str
    d: float                # outside diameter
    m: str                  # thread size, coarse pitch
    pitch: float
    t: float                # thickness
    wsc: float              # width across the two flats, 0 without WSC
    material: str
    surface: str
    page: str = "2318"
    source: str = "S1"


def shown(value):
    return f"{float(value):g}"


def on_step(value, step):
    q = value / step
    return abs(q - round(q)) < 1e-6


def words(spec):
    """`10:20:0.5|21:100:1` as a reader sees it: 10 to 20 in 0.5 mm steps, 21 to 100 in 1 mm steps."""
    out = []
    for item in spec.split("|"):
        ends = item.split(":")
        out.append(item if len(ends) == 1 else f"{ends[0]} to {ends[1]} in {ends[2]} mm steps")
    return ", ".join(out)


def in_spec(spec, value):
    for item in spec.split("|"):
        ends = [float(e) for e in item.split(":")]
        if len(ends) == 1 and value == ends[0]:
            return True
        if len(ends) == 3 and ends[0] <= value <= ends[1] and on_step(value, ends[2]):
            return True
    return False


def spec_problem(name, what, text, spec, place=""):
    if in_spec(spec, float(text)):
        return ""
    return f"{name}: {what} {text} is not listed{place} {PAGE}; listed: {words(spec)}"


def tags_of(typ):
    return FORMS[TYPES[typ]["form"]]["tags"].split("|")


def prefix(typ):
    """What stands in front of the numbers: `WZAB` for WZAB10-6, `FWZAC-` for FWZAC-D25-..."""
    return typ + ("-" if tags_of(typ)[0] else "")


def split_code(typ, rest):
    """(the numbers as text, alterations joined with a hyphen) of what follows the type; None when it is not written this way."""
    tags, parts = tags_of(typ), rest.split("-")
    if len(parts) < len(tags) or not all(WORD.match(p) for p in parts[len(tags):]):
        return None
    if not all(p.startswith(t) and NUMBER.match(p[len(t):]) for t, p in zip(tags, parts)):
        return None
    return [p[len(t):] for t, p in zip(tags, parts)], "-".join(parts[len(tags):])


def _size_problem(name, form, numbers):
    if found := spec_problem(name, "D", numbers[0], FIELDS[form + "-D"]):
        return found
    d, m = shown(numbers[0]), shown(numbers[1])
    row = SIZES[f"{form}-{d}"]
    if found := spec_problem(name, "M", numbers[1], row["m"], f" for D {d}") or spec_problem(name, "T", numbers[2], row["t"], f" for D {d}"):
        return found
    factor = float(THREADS[m]["t_factor"])
    if float(numbers[2]) > float(m) * factor:
        return f"{name}: T must be at most M x {shown(factor)}, {shown(float(m) * factor)} mm {PAGE}"
    return ""


def _configured_problem(name, numbers):
    if found := spec_problem(name, "D", numbers[0], FIELDS["conf-D"]) or spec_problem(name, "M", numbers[1], FIELDS["conf-M"]):
        return found
    d, m = float(numbers[0]), shown(numbers[1])
    least = float(m) + 2 * LIMITS["wall_min"]
    if d < least:
        return f"{name}: the wall (D - M)/2 must be {shown(LIMITS['wall_min'])} mm or more {PAGE}; M {m} takes D from {shown(least)}"
    return spec_problem(name, "T", numbers[2], THREADS[m]["t"], f" for M {m}")


def flats(alt):
    """The width of WSC10 as text, "" when it is another word."""
    size = alt.removeprefix("WSC")
    return size if size != alt and NUMBER.match(size) else ""


def _alteration_problem(name, form, numbers, alt):
    if alt == "":
        return ""
    if alt == "WSC":
        return f"{name}: WSC is written with its width, as in WSC10 {PAGE}"
    if not flats(alt):
        return f"{name}: the alteration {alt} is not printed {PAGE}; printed: WSC"
    if form != "conf":
        return f"{name}: WSC is only for the types with every dimension configurable {PAGE}"
    d, width = float(numbers[0]), float(flats(alt))
    if d <= LIMITS["wsc_d_over"]:
        return f"{name}: WSC is not offered for D 6 to {shown(LIMITS['wsc_d_over'])} {PAGE}"
    least = float(numbers[1]) + LIMITS["wsc_over_m"]
    if width < least or width >= d or not on_step(width, 1):
        return f"{name}: WSC must be a whole number, M + 4 = {shown(least)} or more and under D {shown(d)} {PAGE}"
    return ""


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; None when it is not written as a code. generator.rhai gives the same words."""
    got = split_code(typ, rest)
    if got is None:
        return None
    (numbers, alt), form, name = got, TYPES[typ]["form"], prefix(typ) + rest
    found = _configured_problem(name, numbers) if form == "conf" else _size_problem(name, form, numbers)
    return found or _alteration_problem(name, form, numbers, alt)


def parse(code: str, **opts) -> Washer:
    if opts:
        raise ValueError("MISUMI tapped washers have no order options")
    if not (match := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), match[2].upper()
    if typ[:-1] in TYPES and (not rest or rest[0] in " -_/."):       # FWTAAB--D12 or FWTAAB alone: SolidCraft then reads the shorter type FWTAA
        typ, rest = typ[:-1], code.strip().upper()[len(typ) - 1:]
    lead = prefix(typ)

    def read_code(whole):
        """`whole` is the type and the rest; the type is known and never changes."""
        message = problem(typ, whole[len(lead):]) if whole.startswith(lead) else None
        if message is None:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code; written as in {FORMS[TYPES[typ]['form']]['example']}")
        if message:
            raise ValueError(message)
        return _part(typ, *split_code(typ, whole[len(lead):]))

    return hyphen.parse(lead + rest, read_code, NotPrinted)


def canonical(typ, numbers, alt):
    return prefix(typ) + "-".join(t + shown(n) for t, n in zip(tags_of(typ), numbers)) + (f"-{alt}" if alt else "")


def _part(typ, numbers, alt):
    info, m, width = TYPES[typ], shown(numbers[1]), flats(alt)
    alt = "WSC" + shown(width) if width else ""
    return Washer(code=canonical(typ, numbers, alt), part_type=typ, d=float(numbers[0]), m=m, pitch=float(THREADS[m]["pitch"]), t=float(numbers[2]),
                  wsc=float(width or 0), material=info["material"], surface=info["surface"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["WTAB12-6-5", "TWTAB12-6-5.5", "FWTAS-D15-M6-T15-WSC10"]:
        print(parse(c))
