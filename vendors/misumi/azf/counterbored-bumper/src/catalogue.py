"""MISUMI counterbored urethane bumpers and their flanged collars: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.2580 "Counterbored Urethane Bumpers /
Counterbored Urethane & Rubber Collars" and p.2581 "Abrasion Resistant / Heat Resistant Counterbored Urethane Bumpers".
Codes: <type>-D<D>-V<V>-H<H>-G<G>-L<L>, with -N or -B where the color is selectable, and <type><No.> for a collar.
H is the material left under the counterbore, not its depth: the counterbore is L - H deep. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI counterbored urethane bumpers"
COLLAR_NAME = "MISUMI collars for counterbored urethane bumpers"
LETTERS = "DVHGL"              # the order of the code


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
BANDS = _load("bands.csv")
LIMITS = {k: r["value"] for k, r in _load("limits.csv").items()}
COLORS = _load("colors.csv")
TOLERANCES = _load("tolerances.csv")
COLLARS = _load("collars.csv")
COLLAR_TYPES = _load("collar_types.csv")
COLLAR_TOLERANCES = _load("collar_tolerances.csv")


def _either(names):
    return "|".join(sorted(names, key=len, reverse=True))


# SolidCraft takes one separator between the type and the rest, and ignores case; the hyphens of a bumper are part of the code.
BUMPER = re.compile(rf"^({_either(TYPES)})([ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]{{0,59}})$", re.I | re.A)
REST = re.compile("^" + "-".join(rf"{letter}([0-9][0-9.]{{0,4}})" for letter in LETTERS) + r"(?:-([A-Z0-9]{1,3}))?$")
WHOLE = re.compile(r"^(?:0|[1-9][0-9]*)$")
COLLAR = re.compile(rf"^({_either(COLLAR_TYPES)})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9]{{1,3}})$", re.I | re.A)


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Bumper:
    code: str
    part_type: str
    band: str              # the printed D range
    outer_d: int           # D
    hole_d: int            # V, the through hole, open at the end that H is measured from
    floor: int             # H, from that end to the floor of the counterbore
    counterbore_d: int     # G, open at the other end
    height: int            # L
    color: str
    material: str
    hardness: str
    limits: dict           # letter -> (smallest, largest) printed
    page: str
    source: str


@dataclass
class Collar:
    code: str
    part_type: str
    number: str
    bore_d: float          # d
    sleeve_d: float        # D
    sleeve_l: float        # H, the sleeve without the flange
    flange_t: float        # T
    length: float          # L
    flange_d: float        # h
    material: str
    surface: str
    limits: dict
    page: str
    source: str


def band_of(outer):
    """The printed D range that offers this diameter, or None."""
    return next((b for b in BANDS.values() if b["d_min"] <= outer <= b["d_max"] and (outer - b["d_min"]) % b["d_step"] == 0), None)


def offered_diameters():
    """8 to 80 mm in 1 mm steps, 85 to 100 mm in 5 mm steps: neighboring ranges with one step are one."""
    runs = []
    for b in BANDS.values():
        if runs and runs[-1][2] == b["d_step"] and b["d_min"] == runs[-1][1] + b["d_step"]:
            runs[-1][1] = b["d_max"]
        else:
            runs.append([b["d_min"], b["d_max"], b["d_step"]])
    return ", ".join(f"{low} to {high} mm in {step} mm steps" for low, high, step in runs)


def _size_problem(kind, d, v, h, g, l):
    """What the printed ranges say against the five numbers, or ""."""
    band = band_of(d)
    if band is None:
        return f"D {d} mm is not offered; offered: {offered_diameters()}"
    if d > kind["d_max"]:
        return f"D {d} mm is not offered in {kind['material']}, only up to {kind['d_max']} mm"
    of_d = f"for D {band['d_min']} to {band['d_max']} mm"
    if not band["v_min"] <= v <= band["v_max"]:
        return f"V {v} mm is outside the printed range {band['v_min']} to {band['v_max']} mm {of_d}"
    if not band["l_min"] <= l <= band["l_max"]:
        return f"L {l} mm is outside the printed range {band['l_min']} to {band['l_max']} mm {of_d}"
    if l > kind["l_max"]:
        return f"L {l} mm is not offered in {kind['material']}, only up to {kind['l_max']} mm"
    if h < band["h_min"] or h >= l:
        return f"H {h} mm must be at least {band['h_min']} mm {of_d} and less than L {l} mm"
    if v == LIMITS["narrow_v"] and h > LIMITS["narrow_h_max"]:
        return f"H {h} mm is not offered with V {v} mm, only up to {LIMITS['narrow_h_max']} mm"
    if not LIMITS["g_min"] <= g <= LIMITS["g_max"]:
        return f"G {g} mm is outside the printed range {LIMITS['g_min']} to {LIMITS['g_max']} mm"
    shallow = l - h <= LIMITS["shallow_max"]
    widest = d - LIMITS["wall_shallow" if shallow else "wall_deep"]
    if g > widest:
        side = f"{LIMITS['shallow_max']} mm or less" if shallow else f"more than {LIMITS['shallow_max']} mm"
        return f"G {g} mm is too wide for D {d} mm: at most {widest} mm when the counterbore depth L - H is {side}"
    if g <= v:
        return f"G {g} mm is not wider than V {v} mm; the counterbore G is drawn wider than the hole V"
    return ""


def problem(typ, numbers, color):
    """Why the catalog does not offer the bumper, or "" when it does. generator.rhai gives the same words."""
    kind = TYPES[typ]
    page = f"(2019 US catalog p.{kind['page']})"
    plain = typ + "".join(f"-{letter}{n}" for letter, n in zip(LETTERS, numbers))
    name = plain + (f"-{color}" if color else "")
    for letter, n in zip(LETTERS, numbers):
        if not WHOLE.match(n):
            return f"{name}: {letter} {n} is not a whole number of millimeters {page}"
    if message := _size_problem(kind, *map(int, numbers)):
        return f"{name}: {message} {page}"
    if kind["color_field"] == "no":
        return f"{name}: the color of {typ} is not selectable ({kind['color']}); the code is {plain} {page}" if color else ""
    if color not in COLORS:
        what = f"color {color} is not printed" if color else "the color is missing"
        return f"{name}: {what}; the codes are " + " and ".join(f"{plain}-{c} ({r['name']})" for c, r in COLORS.items()) + f" {page}"
    return ""


def collar_problem(typ, number):
    page = f"(2019 US catalog p.{COLLAR_TYPES[typ]['page']})"
    if number not in COLLARS:
        listed = ", ".join(k for k, r in COLLARS.items() if typ in r["types"].split("|"))
        return f"{typ}{number}: No. {number} is not listed {page}; listed: {listed}"
    types = COLLARS[number]["types"].split("|")
    if typ not in types:
        return f"{typ}{number}: No. {number} is for {' and '.join(types)} only {page}; the code is {types[0]}{number}"
    return ""


def printed_limits(grade, letter, value):
    """(smallest, largest) that the page allows for this dimension."""
    for row in TOLERANCES.values():
        if (row["grade"], row["letter"]) == (grade, letter) and row["from"] <= value <= row["to"]:
            return value + row["lower"], value + row["upper"]
    raise ValueError(f"no printed tolerance for {letter} {value} ({grade})")


def parse(code: str, **opts):
    if opts:
        raise ValueError("MISUMI counterbored bumpers have no order options")
    text = code.strip()
    if m := COLLAR.match(text):
        return _collar(m[1].upper(), m[2].upper())
    if not (m := BUMPER.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[3].upper()

    def read_code(whole):
        """`whole` is the type and the rest; the type is known, so AZF-H22 never turns into AZFH."""
        parts = REST.match(whole[len(typ) + 1:]) if whole.startswith(typ + "-") else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _bumper(typ, parts.groups("")[:5], parts[6] or "")

    return hyphen.parse(typ + ("-" if m[2] == "-" else "") + rest, read_code, NotPrinted)


def _bumper(typ, numbers, color):
    if message := problem(typ, numbers, color):
        raise ValueError(message)
    kind = TYPES[typ]
    d, v, h, g, l = map(int, numbers)
    band = band_of(d)
    limits = {letter: printed_limits(kind["grade"], letter, value) for letter, value in zip(LETTERS, (d, v, h, g, l))}
    return Bumper(code=f"{typ}-D{d}-V{v}-H{h}-G{g}-L{l}" + (f"-{color}" if color else ""), part_type=typ, band=band["key"], outer_d=d,
                  hole_d=v, floor=h, counterbore_d=g, height=l, color=COLORS[color]["name"] if color else kind["color"],
                  material=kind["material"], hardness=kind["hardness"], limits=limits, page=str(kind["page"]), source=kind["source"])


def _collar(typ, number):
    if message := collar_problem(typ, number):
        raise ValueError(message)
    kind, row = COLLAR_TYPES[typ], COLLARS[number]
    limits = {letter: (row[letter] + t["lower"], row[letter] + t["upper"]) for letter, t in COLLAR_TOLERANCES.items()}
    return Collar(code=typ + number, part_type=typ, number=number, bore_d=row["d"], sleeve_d=row["D"], sleeve_l=row["H"], flange_t=row["T"],
                  length=row["L"], flange_d=row["h"], material=kind["material"], surface=kind["surface"], limits=limits,
                  page=str(row["page"]), source=row["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["AZFS-D22-V5-H10-G10-L38-N", "AZC4A"]:
        print(parse(c))
