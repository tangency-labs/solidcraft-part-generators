"""MISUMI counterbored metal washers (WZAB, TWZAB, FWZAB types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2316-2317 "Metal Washers, Counterbored".
Codes: <type><D>-<T>, <type><D>-<H>-<T> and <type>-D<D>-V<V>-P<P>-H<H>-T<T>, the last with -TKC. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI counterbored washer"
PAGE = "(2019 US catalog p.2316-2317)"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
FORMS = _load("forms.csv")
FIELDS = {k: r["items"] for k, r in _load("fields.csv").items()}
SIZES = _load("sizes.csv")
WALLS = _load("walls.csv")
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
    v: float                # diameter of the counterbore
    p: float                # diameter of the hole
    h: float                # depth of the counterbore
    t: float                # thickness
    t_tolerance: float
    material: str
    surface: str
    hardness: str
    page: str = "2316-2317"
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


def _depth_problem(name, form, h, t, p):
    if t - h < LIMITS["floor_min"]:
        return f"{name}: T must be H + {shown(LIMITS['floor_min'])} mm or more {PAGE}, here {shown(h + LIMITS['floor_min'])}"
    longest = p * LIMITS["p_factor"]
    if form == "conf" and t - h > longest:
        return f"{name}: T - H must be at most P x 8, {shown(longest)} mm {PAGE}"
    if form != "conf" and t > longest:
        return f"{name}: T must be at most P x 8, {shown(longest)} mm {PAGE}"
    return ""


def _size_problem(typ, name, form, numbers):
    """A washer whose D brings its own V and P."""
    d = shown(numbers[0])
    if found := spec_problem(name, "D", numbers[0], FIELDS[form + "-D"]):
        return found
    if form == "fixed":
        return spec_problem(name, "T", numbers[1], SIZES[d]["t"], f" for D {d}")
    if found := spec_problem(name, "H", numbers[1], FIELDS["tconf-H"]) or spec_problem(name, "T", numbers[2], FIELDS["tconf-T"]):
        return found
    return _depth_problem(name, form, float(numbers[1]), float(numbers[2]), float(SIZES[d]["p"]))


def _wall(typ, d):
    for key in FIELDS["walls-" + TYPES[typ]["wall"]].split("|"):
        if float(WALLS[key]["d_from"]) <= d <= float(WALLS[key]["d_to"]):
            return WALLS[key]


def _configured_problem(typ, name, numbers):
    for what, text in zip("DVPHT", numbers):
        if found := spec_problem(name, what, text, FIELDS["conf-" + what]):
            return found
    d, v, p, h, t = map(float, numbers)
    if TYPES[typ]["grade"] == "precision" and d > LIMITS["d_max_precision"]:
        return f"{name}: {typ} is offered up to D {shown(LIMITS['d_max_precision'])} only {PAGE}"
    row = _wall(typ, d)
    widest = d - float(row["v_gap"])
    if v > widest:
        return f"{name}: V {shown(v)} leaves too little wall {PAGE}; D {shown(d)} takes V up to {shown(widest)}"
    widest = v - float(row["p_gap"])
    if p > widest:
        return f"{name}: P {shown(p)} is too large {PAGE}; V {shown(v)} takes P up to {shown(widest)} with D {shown(d)}"
    return _depth_problem(name, "conf", h, t, p)


def _alteration_problem(typ, name, d, alt):
    if alt == "":
        return ""
    if alt != "TKC":
        return f"{name}: the alteration {alt} is not printed {PAGE}; printed: TKC"
    info = TYPES[typ]
    if info["form"] != "conf":
        return f"{name}: TKC is only for the types with every dimension configurable {PAGE}"
    if info["grade"] == "precision":
        return f"{name}: TKC is for the standard grade {PAGE}; {typ} has T +-0.01 mm without it"
    if info["tkc"] == "no":
        return f"{name}: TKC is not offered for {typ} {PAGE}"
    if float(d) > float(info["tkc"]):
        return f"{name}: TKC is not offered for {typ} above D {info['tkc']} {PAGE}"
    return ""


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; None when it is not written as a code. generator.rhai gives the same words."""
    got = split_code(typ, rest)
    if got is None:
        return None
    (numbers, alt), form, name = got, TYPES[typ]["form"], prefix(typ) + rest
    found = _configured_problem(typ, name, numbers) if form == "conf" else _size_problem(typ, name, form, numbers)
    return found or _alteration_problem(typ, name, numbers[0], alt)


def parse(code: str, **opts) -> Washer:
    if opts:
        raise ValueError("MISUMI counterbored washers have no order options")
    if not (match := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), match[2].upper()
    if typ[:-1] in TYPES and (not rest or rest[0] in " -_/."):       # FWZAAB--... or FWZAAB alone: SolidCraft then reads the shorter type FWZAA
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
    info, values = TYPES[typ], [float(n) for n in numbers]
    if info["form"] == "conf":
        d, v, p, h, t = values
    else:
        row = SIZES[shown(values[0])]
        d, v, p = values[0], float(row["v"]), float(row["p"])
        h, t = (float(row["h"]), values[1]) if info["form"] == "fixed" else values[1:]
    fine = info["grade"] == "precision" or alt == "TKC"
    return Washer(code=canonical(typ, numbers, alt), part_type=typ, d=d, v=v, p=p, h=h, t=t, t_tolerance=.01 if fine else .1,
                  material=info["material"], surface=info["surface"], hardness=info["hardness"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["WZAS15-10", "TWZAB10-3.5-10", "FWZASS-D25-V12-P6-H5.5-T10.5"]:
        print(parse(c))
