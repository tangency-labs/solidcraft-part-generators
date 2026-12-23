"""MISUMI miniature slide screws with resin nut (MSSRA, MSSRW, MSSR, MSSRN) and the nut bracket MSSRH: code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S850, MISUMI FA catalog 2019 US, the spread with p.850 (one end and
both ends stepped) and p.851 (straight screw, nut alone, nut bracket); S2409 for the tap drills. Public catalog pages only; no MISUMI CAD.
Codes: MSSRA<D><lead>-<L>-S<S>-Q<Q>, MSSRW<D><lead>-<L>-F<F>-V<V>-S<S>-Q<Q>, MSSR<D><lead>-<L>, MSSRN<D><lead>, MSSRH<No.>.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI miniature slide screw"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


def _text(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


SIZES = _text("sizes.csv")
NUTS = _load("nut.csv")
BRACKETS = _load("bracket.csv")
AXIS = _load("axis.csv")
THREADS = _load("threads.csv")
TYPES = _text("types.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

CODE = re.compile(r"^(MSSRA|MSSRW|MSSRN|MSSRH|MSSR)(?:[ \-_/.](?=[A-Z0-9]))?([0-9]{1,4})(?:-([A-Z0-9][A-Z0-9.\-]{0,59}))?$", re.I)     # as the template: no second separator
WHOLE = re.compile(r"^(0|[1-9][0-9]{0,3})$")
NUMBER = re.compile(r"^[0-9]{1,4}(\.[0-9]{1,3})?$")
ALTERATION = re.compile(r"^(AC|AQ|SC|SQ|SW|SY|MC|MQ|BV|BC|ZC|ZQ|KV|KC|C|W|A)([0-9]{1,3}(\.[0-9])?)$")


def limits():
    """(size, V or Q) -> (largest F or S as printed: factor times V or Q; the footnote's bound it must stay below, or None)."""
    out = {}
    for size, row in SIZES.items():
        for v in row["vq"].split("|"):
            largest = float(v) * int(row["factor"])
            below = DRAWING["strict_factor"] * float(v) if v == row["strict"] else None
            out[(size, v)] = (largest, below)
    return out


LIMITS = limits()


def letters(typ):
    text = TYPES[typ]["letters"]
    return text.split("-") if text else []


def form(typ, size):
    return f"{typ}{size}-<L>" + "".join(f"-{x}<{x}>" for x in letters(typ))


def problem(typ, size, rest):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = typ + size + ("" if rest is None else "-" + rest)
    page = f"(2019 US catalog p.{TYPES[typ]['page']})"
    if typ == "MSSRH":
        if size not in BRACKETS:
            return f"{name}: bracket No. {size} is not listed {page}; listed: {', '.join(BRACKETS)}"
        if rest is not None:
            return f"{name}: the bracket has no further field; did you mean MSSRH{size}? {page}"
        return ""
    if size not in SIZES:
        return f"{name}: size {size} (D and lead) is not listed {page}; listed: {', '.join(SIZES)}"
    if typ == "MSSRN":
        if rest is not None:
            return f"{name}: the nut alone takes no length or other field; did you mean MSSRN{size}? {page}"
        return ""
    return _screw_problem(typ, size, rest, name, page)


def _screw_problem(typ, size, rest, name, page):
    parts = [] if rest is None else rest.split("-")
    wanted = letters(typ)
    written = f"{name}: written {form(typ, size)} {page}"
    if len(parts) < 1 + len(wanted):
        return written
    row, length = SIZES[size], parts[0]
    if not WHOLE.match(length):
        return f"{name}: L {length} is not a whole number of mm {page}" if NUMBER.match(length) else written
    value = {}
    for letter, part in zip(wanted, parts[1:]):
        if not part.startswith(letter) or not NUMBER.match(part[1:]):
            return written
        value[letter] = part[1:]
    if not int(row["l_min"]) <= int(length) <= int(row["l_max"]):
        return f"{name}: L {length} mm is outside the printed range {row['l_min']} to {row['l_max']} mm for size {size} {page}"
    for letter in ("V", "Q"):
        if letter in value and (size, value[letter]) not in LIMITS:
            return f"{name}: {letter} {value[letter]} is not printed for size {size}; printed: {row['vq'].replace('|', ', ')} {page}"
    for letter, across in (("F", "V"), ("S", "Q")):
        if letter not in value:
            continue
        x, v = value[letter], value[across]
        if not WHOLE.match(x):
            return f"{name}: {letter} {x} is not a whole number of mm {page}"
        largest, below = LIMITS[(size, v)]
        if not DRAWING["short_min"] <= int(x) <= largest:
            return f"{name}: {letter} {x} mm is outside the printed range 2 to {largest:g} mm for {across} {v} {page}"
        if below is not None and int(x) >= below:
            return (f"{name}: {letter} {x} mm with {across} {v} is not offered here: the page's footnote says less than 3 times it, "
                    f"so only up to {below - 1:g} mm is accepted {page}")
    extra = parts[1 + len(wanted):]
    if extra:
        if typ == "MSSR":
            return f"{name}: MSSR has no field after L; written {form(typ, size)} {page}"
        if m := ALTERATION.match(extra[0]):
            return f"{name}: the alteration {m[1]} is not modeled {page}"
        return f"{name}: {extra[0]} is not a printed option {page}"
    thread = int(length) - int(value.get("F", "0")) - int(value.get("S", "0"))
    nut = NUTS[row["d"]]["A"]
    if thread < nut:
        return (f"{name}: the steps leave {thread} mm of thread, less than the nut length A {nut:g} mm; "
                f"not offered by this generator {page}")
    return ""


@dataclass
class Part:
    code: str
    part_type: str
    size: str
    page: str
    d: int = 0
    lead: int = 0
    starts: int = 0
    length: int = 0
    f: int = 0          # left step (MSSRW)
    v: float = 0.0
    s: int = 0          # right step, on the flange side of the nut (MSSRA, MSSRW)
    q: float = 0.0
    nut: dict | None = None
    bracket: dict | None = None
    source: str = "S850"


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI miniature slide screws have no order options")
    text = code.strip()
    if not (m := CODE.match(text)):
        raise ValueError(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, size, rest = m[1].upper(), m[2], None if m[3] is None else m[3].upper()
    if message := problem(typ, size, rest):
        raise ValueError(message)
    name = typ + size + ("" if rest is None else "-" + rest)
    part = Part(code=name, part_type=typ, size=size, page=TYPES[typ]["page"])
    if typ == "MSSRH":
        part.bracket = dict(BRACKETS[size], axis=AXIS[size]["axis"])
        return part
    row = SIZES[size]
    part.d, part.lead, part.starts = int(row["d"]), int(row["lead"]), int(row["starts"])
    part.nut = NUTS[row["d"]]
    if typ == "MSSRN":
        return part
    fields = rest.split("-")
    part.length = int(fields[0])
    value = {x: field[1:] for x, field in zip(letters(typ), fields[1:])}
    part.f, part.s = int(value.get("F", 0)), int(value.get("S", 0))
    part.v, part.q = float(value.get("V", 0)), float(value.get("Q", 0))
    return part


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["MSSRA812-300-S10-Q5", "MSSRH8"]:
        print(parse(c))
