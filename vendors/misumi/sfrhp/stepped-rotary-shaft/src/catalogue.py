"""MISUMI rotary shafts with one stepped end (NSFRMHP, SFRMHP, SFRHP, SFRP and their sister types): ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.870 (types, drawing, tolerances,
ordering tables) and p.871 (available types, part number example, alterations).
Code: <type><D>-<L>-F<F>-P<P>, L and F in 0.1 mm steps, with -LKC, -CKC, -UC<n> or -SC<n> for an alteration. L is the thick part alone;
F is the length of the step. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen
from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI rotary shafts with one stepped end"
LEFT, RIGHT = "(2019 US catalog p.870)", "(2019 US catalog p.871)"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SIZES = _load("sizes.csv")
FLATS = _load("flats.csv")
GROOVES = _load("grooves.csv")
FITS = _load("fits.csv")
LENGTHS = _load("lengths.csv")
ALTERATIONS = _load("alterations.csv")
DRAWING = {k: r["value"] for k, r in _load("drawing.csv").items()}

# SolidCraft takes one separator between the type and D, and ignores case; the other hyphens are part of the code.
TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([0-9]{1,3})-([0-9][0-9.]{0,6})-F([0-9][0-9.]{0,6})-P([0-9]{1,3})(?:-([A-Z0-9][A-Z0-9.\-]{0,29}))?$")
SWAPPED = re.compile(r"^([^-]+-[^-]+)-(P[0-9]{1,3})-(F[0-9][0-9.]{0,6})((?:-.+)?)$")
LENGTH = re.compile(r"^(0|[1-9][0-9]*)(?:\.([0-9]))?$")
WHOLE = re.compile(r"^(0|[1-9][0-9]*)$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Shaft:
    code: str
    part_type: str
    d: int
    length: float              # L, from the shoulder to the plain end
    step_l: float              # F, from the end face of the step to the shoulder
    step_d: int                # P
    small_step: bool           # D - P of 2 mm or less: the shoulder chamfer is printed "0.2 or less"
    alteration: str
    groove: tuple | None       # (UC, l1, d)
    flats: tuple | None        # (SC, l2, W)
    d_fit: tuple               # printed deviations of D and of P: (class, upper, lower)
    p_fit: tuple
    length_tolerance: float | None
    material: str
    surface: str
    source: str


def tenths(text):
    """A length in 0.1 mm steps as tenths of a millimeter; None when it is not written like that."""
    m = LENGTH.match(text)
    return 10 * int(m[1]) + int(m[2] or 0) if m else None


def shown(value):
    return f"{value // 10}.{value % 10}" if value % 10 else str(value // 10)


def listed(typ):
    return str(TYPES[typ]["D_list"]).split("|")


def others(typ, d):
    """The types of the same material and finish that the page offers in d."""
    kind = TYPES[typ]
    return [t for t, k in TYPES.items() if (k["material"], k["surface"]) == (kind["material"], kind["surface"]) and d in listed(t)]


def fit(value, name):
    row = next(r for r in FITS.values() if r["above"] < value <= r["up_to"])
    return name, float(row[name + "_upper"]), float(row[name + "_lower"])


def length_tolerance(value):
    """The printed tolerance of a length; None where the page prints none (2 mm and less, more than 800 mm)."""
    return next((r["tolerance"] for r in LENGTHS.values() if r["over"] < value <= r["up_to"]), None)


def problem(typ, d, length, step_l, step_d, alt):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    name = f"{typ}{d}-{length}-F{step_l}-P{step_d}" + (f"-{alt}" if alt else "")
    if d not in listed(typ):
        near = others(typ, d)
        return (f"{name}: D {d} mm is not offered in {typ} {LEFT}; offered: {', '.join(listed(typ))}"
                + (f"; D {d} mm in the same material and finish: {', '.join(near)}" if near else ""))
    row = SIZES[f"{TYPES[typ]['size_table']}-{d}"]
    long, step = tenths(length), tenths(step_l)
    if long is None:
        return f"{name}: L {length} is not a length in 0.1 mm steps, such as 33 or 33.5 {LEFT}"
    if not 10 * row["l_min"] <= long <= 10 * row["l_max"]:
        return f"{name}: L {length} mm is outside the printed range {row['l_min']} to {row['l_max']} mm for D {d} mm {LEFT}"
    if not WHOLE.match(step_d):
        return f"{name}: P {step_d} is not a whole number of millimeters {LEFT}"
    if not row["p_min"] <= int(step_d) < int(d):
        return f"{name}: P {step_d} mm is outside the printed range {row['p_min']} to {int(d) - 1} mm for D {d} mm {LEFT}"
    if step is None:
        return f"{name}: F {step_l} is not a length in 0.1 mm steps, such as 33 or 33.5 {LEFT}"
    if step < 10 * DRAWING["f_min"]:
        return f"{name}: F {step_l} mm is less than the printed {DRAWING['f_min']} mm {LEFT}"
    if step > 10 * DRAWING["f_factor"] * int(step_d):
        return f"{name}: F {step_l} mm is over the printed P x {DRAWING['f_factor']} = {DRAWING['f_factor'] * int(step_d)} mm {LEFT}"
    if long + step > 10 * row["y_max"]:
        return f"{name}: L + F is {shown(long + step)} mm, over the printed largest Y {row['y_max']} mm {LEFT}"
    return alteration_problem(name, typ, d, long, alt) if alt else ""


def split(token):
    """An alteration as its letters and the rest: UC10 -> UC, 10."""
    m = re.match(r"^([A-Z]*)(.*)$", token)
    return m[1], m[2]


def alteration_problem(name, typ, d, long, alt):
    tokens = alt.split("-")
    head, value = split(tokens[0])
    if head not in ALTERATIONS:
        return f"{name}: alteration {tokens[0]} is not printed; printed: {', '.join(ALTERATIONS)} {RIGHT}"
    if not ALTERATIONS[head]["modeled"]:
        return f"{name}: alteration {head} is printed but not modeled: {ALTERATIONS[head]['reason']} {RIGHT}"
    if len(tokens) > 1:
        return f"{name}: only one alteration in a code is modeled {RIGHT}"
    if head in ("LKC", "CKC"):
        return tolerance_problem(name, typ, d, long, head, value)
    return cut_problem(name, d, long, head, value)


def tolerance_problem(name, typ, d, long, head, value):
    if value:
        return f"{name}: {head} takes no number {RIGHT}"
    if head == "LKC":
        limit = DRAWING["lkc_below"]
        return f"{name}: LKC is printed for L less than {limit} mm only {RIGHT}" if long >= 10 * limit else ""
    if TYPES[typ]["d_class"] == "h9":
        return f"{name}: CKC is not applicable to a D part of h9 (cold-drawn) {RIGHT}"
    limit = ckc_longest(d)
    return f"{name}: CKC is printed for L up to {limit} mm with D {d} mm {RIGHT}" if long > 10 * limit else ""


def ckc_longest(d):
    return DRAWING["ckc_small_l"] if int(d) <= DRAWING["ckc_small_d"] else DRAWING["ckc_large_l"]


def cut_problem(name, d, long, head, value):
    if head == "UC" and d not in GROOVES:
        return f"{name}: UC is not applicable to D 13 mm or more {RIGHT}"
    if not WHOLE.match(value):
        return f"{name}: {head} needs a whole number of millimeters, such as {head}10 {RIGHT}"
    if head == "UC" and int(value) < DRAWING["uc_min"]:
        return f"{name}: UC {value} mm is less than the printed {DRAWING['uc_min']} mm {RIGHT}"
    width, what = (GROOVES[d]["l1"], "groove") if head == "UC" else (FLATS[d]["l2"], "flats")
    if 10 * (int(value) + width) > long:
        return f"{name}: {head} {value} mm and the {width} mm {what} do not fit in L {shown(long)} mm {RIGHT}"
    return ""


def parse(code: str, **opts) -> Shaft:
    if opts:
        raise ValueError("MISUMI rotary shafts with one stepped end have no order options")
    text = code.strip()
    if not (m := TYPE.match(text)):
        raise NotPrinted(f"`{text.upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()

    def read_code(whole):
        """`whole` is the type and the rest; a hyphen inside the type never makes a code."""
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _shaft(typ, *parts.groups(""))

    if swapped := SWAPPED.match(rest):                    # P before F: the order the catalog does not print
        fixed = typ + "-".join(swapped.group(1, 3, 2)) + swapped[4]
        try:
            read_code(fixed)
        except ValueError:
            pass
        else:
            raise NotPrinted(hyphen.message(typ + rest, [fixed]))
    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _shaft(typ, d, length, step_l, step_d, alt):
    if message := problem(typ, d, length, step_l, step_d, alt):
        raise ValueError(message)
    kind = TYPES[typ]
    long, step = tenths(length), tenths(step_l)
    head, value = split(alt)
    tolerance = length_tolerance(long / 10)
    if head == "LKC":
        tolerance = DRAWING["lkc_fine"] if long < 10 * DRAWING["lkc_fine_below"] else DRAWING["lkc_coarse"]
    return Shaft(code=f"{typ}{d}-{shown(long)}-F{shown(step)}-P{step_d}" + (f"-{alt}" if alt else ""), part_type=typ, d=int(d),
                 length=long / 10, step_l=step / 10, step_d=int(step_d), small_step=int(d) - int(step_d) <= DRAWING["step_gap"], alteration=alt,
                 groove=(int(value), GROOVES[d]["l1"], GROOVES[d]["d"]) if head == "UC" else None,
                 flats=(int(value), FLATS[d]["l2"], FLATS[d]["W"]) if head == "SC" else None,
                 d_fit=fit(int(d), kind["d_class"]), p_fit=fit(int(step_d), kind["p_class"]), length_tolerance=tolerance,
                 material=kind["material"], surface=kind["surface"], source=kind["source"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SFRMHP30-250-F30-P10", "SFRHP25-200-F25-P15"]:
        print(parse(c))
