"""MISUMI metal collars with configurable tolerances (SNC, SNM types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2328-2329 "Metal Collars, Standard / Precision Grade with Configurable Dimensions and Tolerances".
Codes: <type>-<tolerance of D><tolerance of V>-V<V>-D<D>-L<L>, with LCB to LSE for another tolerance of L. Public catalog page only; no MISUMI CAD.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI metal collar"
PAGE = "(2019 US catalog p.2328-2329)"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
FORMS = _load("forms.csv")
FIELDS = {k: r["items"] for k, r in _load("fields.csv").items()}
FITS = _load("fits.csv")
LIMITS = {k: float(r["value"]) for k, r in _load("limits.csv").items()}

TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})[ \-_/.]?(.*)$", re.I)
NUMBER = re.compile(r"^(?:0|[1-9][0-9]{0,3})(?:\.[0-9]{1,3})?$")
SELECTION = re.compile(r"^[A-Z]{2}$")
WORD = re.compile(r"^[A-Z][A-Z0-9.]*$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Collar:
    code: str
    part_type: str
    selection: str          # the tolerance letters of D and V
    v: float                # bore
    d: float                # outside diameter
    length: float           # L
    relief: bool            # the page adds a middle relief to the bore, drawn at the middle of its printed diameter; none at L = V x 4, where it has no length
    alteration: str
    material: str
    surface: str
    page: str = "2328-2329"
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
    """What stands in front of the tolerance letters: `SNCS-`"""
    return typ + ("-" if tags_of(typ)[0] else "")


def split_code(typ, rest):
    """([tolerance letters, the numbers as text], alterations joined with a hyphen) of what follows the type; None when it is not written this way."""
    tags, (selection, *parts) = tags_of(typ), rest.split("-")
    if not SELECTION.match(selection) or len(parts) < len(tags) or not all(WORD.match(p) for p in parts[len(tags):]):
        return None
    if not all(p.startswith(t) and NUMBER.match(p[len(t):]) for t, p in zip(tags, parts)):
        return None
    return [selection, *(p[len(t):] for t, p in zip(tags, parts))], "-".join(parts[len(tags):])


def _size_problem(typ, name, selection, numbers):
    for what, letter, key in (("D", selection[0], "d_tolerance"), ("V", selection[1], "v_tolerance")):
        if letter not in FIELDS[key].split("|"):
            return f"{name}: {letter} is not a tolerance letter of {what} {PAGE}; printed: {words(FIELDS[key])}"
    for what, text in zip(tags_of(typ), numbers):
        if found := spec_problem(name, what, text, FIELDS[what]):
            return found
    sizes = dict(zip(tags_of(typ), map(float, numbers)))
    v, d, length = sizes["V"], sizes["D"], sizes["L"]
    if d <= LIMITS["d_small"] and length > LIMITS["l_small"]:
        return f"{name}: L is at most {shown(LIMITS['l_small'])} for D up to {shown(LIMITS['d_small'])} {PAGE}"
    if length > v * LIMITS["l_over_v"] + 1e-6:
        return f"{name}: L must be at most V x 8, {shown(v * LIMITS['l_over_v'])} mm {PAGE}"
    if v > d - LIMITS["wall"]:
        return f"{name}: V is at most D - 2, {shown(d - LIMITS['wall'])} mm {PAGE}"
    return _fit_problem(name, v, d, length) if selection[0] in "GH" or selection[1] == "H" else ""


def _fit_problem(name, v, d, length):
    """The narrower ranges with a ground fit: G or H for D, or H for V."""
    if d < LIMITS["fit_d"]:
        return f"{name}: the tolerances G and H need D {shown(LIMITS['fit_d'])} or more {PAGE}; take N or X"
    row = FITS["large" if d >= LIMITS["fit_large"] else "small"]
    if d - v < float(row["gap"]):
        return f"{name}: with the tolerance G or H and D {shown(d)}, V is at most {shown(d - float(row['gap']))} {PAGE}"
    return ""


def problem(typ, rest):
    """Why the catalog does not offer the code, or "" when it does; None when it is not written as a code. generator.rhai gives the same words."""
    got = split_code(typ, rest)
    if got is None:
        return None
    (selection, *numbers), alt = got
    name, codes = prefix(typ) + rest, TYPES[typ]["alterations"]
    if found := _size_problem(typ, name, selection, numbers):
        return found
    if alt and alt not in codes.split("|"):
        return f"{name}: {alt} is not an alteration of {typ} {PAGE}; printed: {words(codes)}"
    return ""


def parse(code: str, **opts) -> Collar:
    if opts:
        raise ValueError("MISUMI metal collars have no order options")
    if not (match := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = match[1].upper(), match[2].upper()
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
    return prefix(typ) + "-".join([numbers[0], *(t + shown(n) for t, n in zip(tags_of(typ), numbers[1:]))]) + (f"-{alt}" if alt else "")


def _part(typ, numbers, alt):
    info, sizes = TYPES[typ], dict(zip(tags_of(typ), map(float, numbers[1:])))
    v, length = sizes["V"], sizes["L"]
    relief = numbers[0][1] == "H" and v >= LIMITS["relief_v"] and length > v * LIMITS["relief_l"] + 1e-6
    return Collar(code=canonical(typ, numbers, alt), part_type=typ, selection=numbers[0], v=v, d=sizes["D"], length=length, relief=relief,
                  alteration=alt, material=info["material"], surface=info["surface"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SNCS-GH-V10-D25-L50.5", "SNCS-GH-V10-D25-L50-LCB"]:
        print(parse(c))
