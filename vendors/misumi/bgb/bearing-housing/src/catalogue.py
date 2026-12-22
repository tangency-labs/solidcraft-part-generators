"""MISUMI bearings with housings, bottom mount (one or two bearings) and L-shaped: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml):
  - S1: MISUMI FA catalog 2019 US, p.1004 (BGBK and BGBF types, one bearing and a retaining ring) and p.1005 (BGBW, BGBWF and BGBWT types,
    two bearings, no retaining ring)
  - S2: MISUMI FA catalog 2019 US, p.991 (BGLK and BGLF types, L-shaped, one bearing and a retaining ring)
Code: <type><bearing><seal>-<h>, or <type><bearing><seal>-<T>-<h> for two bearings, then -KKC or -NA. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from runtime import fieldtemplate, hyphen
from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
DESIGNS = ("block-double", "block-single", "l-shape")


def _table(name):
    return {r["key"]: r for r in read_csv(DATA / (name + ".csv"))}


SIZES = {design: _table(design) for design in DESIGNS}
TYPES, SEALS = _table("types"), _table("seals")
KKC = [(float(r["d_min"]), float(r["d_max"]), float(r["value"])) for r in _table("alterations").values()]
DRAWING = {(r["design"], r["key"].rsplit("-", 1)[0]): float(r["value"]) for r in _table("drawing").values()}
APPEARANCE = {r["name"]: r["value"] for r in read_csv(DATA / "appearance.csv")}
ALTERATIONS = ("KKC", "NA", "KCC")
# SolidCraft's answer to a code that none of the templates reads: it names the generator's first design.
FIRST_NAME = "MISUMI bottom mount double bearings with housing"

ANY_TYPE = "|".join(sorted(TYPES, key=len, reverse=True))
BEARING = "|".join(SIZES["block-single"])
SEP = r"(?:[ \-_/.](?![ \-_/.])|(?![ \-_/.]))"       # a SolidCraft template lets one separator stand between two fields
NUMBER = r"(0|[1-9]\d{0,2})"
CODE = re.compile(rf"({ANY_TYPE}){SEP}({BEARING}){SEP}(ZZ|VV|DD)-(?:{NUMBER}-)?{NUMBER}(?:-(KKC|NA|KCC))?(?:-(KKC|NA|KCC))?", re.I | re.A)
STRICT = re.compile(rf"(?:{ANY_TYPE})(?:{BEARING})(?:ZZ|VV|DD)[0-9A-Z-]*")
LOOSE = re.compile(rf"({ANY_TYPE}){SEP}([A-Z0-9.\-]{{1,32}})", re.I | re.A)


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class HousedBearing:
    code: str
    part_type: str
    design: str
    bearing: str
    seal: str
    h: int
    T: float
    alteration: str
    d: float
    D: float
    dh: float
    B: float
    top: float
    L: float
    L1: float
    kkc: float
    shoulder: float
    M: Optional[float]
    tap_depth: Optional[float]
    G: Optional[float]
    W: Optional[float]
    W1: Optional[float]
    S: Optional[float]
    d1: Optional[float]
    ring_t: Optional[float]
    housing_material: str
    bearing_material: str
    ring_material: str
    surface: str
    source: str
    page: str

    @property
    def H(self):
        """Overall height: the page prints it as h + a number."""
        return self.h + self.top

    @property
    def double(self):
        return self.design == "block-double"


def kkc_of(d):
    """The printed KKC chamfer for the bore d."""
    return next(value for low, high, value in KKC if low <= d <= high)


def ring_thickness(D):
    """Appearance, approximate: the page draws the retaining ring without a dimension."""
    limits = sorted((float(k[len("ring_t_"):]), float(v)) for k, v in APPEARANCE.items() if k.startswith("ring_t_"))
    return next(t for limit, t in limits if D <= limit)


def _list(cell):
    return [int(x) for x in cell.split("|")]


def _range(cell):
    return tuple(int(x) for x in cell.split(":"))


def _words(cell):
    return cell.replace("|", ", ")


def problem(typ, bearing, seal, t, h, alteration, second):
    """Why the catalog page (or this generator) does not offer the code; "" when it does."""
    kind = TYPES[typ]
    row = SIZES[kind["design"]][bearing]
    page = f"(2019 US catalog p.{kind['page']})"
    name = f"{typ}{bearing}{seal}"
    if bearing not in kind["bearings"].split("|"):
        return f"{name}: the Available Types table has no dot for bearing {bearing} and type {typ} {page}"
    if bearing in SEALS[seal]["not_for"].split("|"):
        return f"{name}: bearing {bearing} is not available with the seal {seal} {page}"
    code = name + (f"-{t}" if t is not None else "") + f"-{h}"
    if second:
        return f"{code}-{alteration}-{second}: one alteration per code; the page prints KKC, NA and KCC as alternatives {page}"
    if alteration == "KCC":
        return f"{code}-KCC: valid, but not modeled: the page does not show which top edges get the C2 chamfer {page}"
    if alteration == "KKC" and kind["T_mode"] == "configure":
        return f"{code}-KKC: KKC is printed for the h configurable type only; the page does not say that this includes {typ} (T and h configurable) {page}"
    if alteration == "KKC" and kind["h_mode"] != "configure":
        return f"{code}-KKC: KKC is printed for the h configurable type only {page}"
    if t is not None and kind["T_mode"] == "select" and t not in _list(row["T_select"]):
        return f"{code}: T must be one of {_words(row['T_select'])} mm for {typ}{bearing} {page}"
    if t is not None and kind["T_mode"] == "configure":
        (a, b), (c, d) = _range(row["T_range_1"]), _range(row["T_range_2"])
        if not (a <= t <= b or c <= t <= d):
            return f"{code}: T must be {a} to {b} or {c} to {d} mm for {typ}{bearing} {page}"
    if kind["h_mode"] == "select" and h not in _list(row["h_select"]):
        return f"{code}: h must be one of {_words(row['h_select'])} mm for {typ}{bearing} {page}"
    if kind["h_mode"] == "configure" and not int(row["h_min"]) <= h <= int(row["h_max"]):
        return f"{code}: h must be {row['h_min']} to {row['h_max']} mm for {typ}{bearing} {page}"
    return ""


def split_code(code):
    """-> (type, bearing, seal, T or None, h, alteration, second alteration) or None when the code is not written like that."""
    m = CODE.fullmatch(code)
    if not m or (m[4] is not None) != (TYPES[m[1].upper()]["design"] == "block-double"):
        return None
    return (m[1].upper(), m[2], m[3].upper(), int(m[4]) if m[4] is not None else None, int(m[5]), (m[6] or "").upper(), (m[7] or "").upper())


def _strict(code):
    """A suggestion is always the printed spelling of a code this generator makes."""
    found = split_code(code) if STRICT.fullmatch(code) else None
    if found is None or problem(*found):
        raise ValueError(code)


def refusal(code):
    """The refusal of a code that is not written as the page prints it."""
    m = LOOSE.fullmatch(code)
    if not m:
        return fieldtemplate.default_no_match(code, FIRST_NAME)
    typ, rest = m[1].upper(), m[2].upper()
    codes = hyphen.suggestions(typ + rest, _strict)
    if codes:
        return hyphen.message(typ + rest, codes)
    kind = TYPES[typ]
    form, what = ("-25-30", "-T-h") if kind["design"] == "block-double" else ("-30", "-h")
    return (f"{typ}{rest}: expected a code like {typ}6000ZZ{form}: type, a bearing number of the page, the seal ZZ, VV or DD, then {what} "
            f"in whole millimeters (2019 US catalog p.{kind['page']})")


def parse(code: str, **opts) -> HousedBearing:
    if opts:
        raise ValueError("MISUMI bearings with housings have no order options")
    code = code.strip()
    found = split_code(code)
    if found is None:
        raise NotPrinted(refusal(code))
    why = problem(*found)
    if why:
        raise ValueError(why)
    typ, bearing, seal, t, h, alteration, _ = found
    kind = TYPES[typ]
    design = kind["design"]
    row = SIZES[design][bearing]

    def value(column):
        return float(row[column]) if column in row else None
    M = float(row["M"][1:]) if "M" in row else None
    tap = DRAWING.get((design, "tap-depth"))
    return HousedBearing(
        code=f"{typ}{bearing}{seal}" + (f"-{t}" if t is not None else "") + f"-{h}" + (f"-{alteration}" if alteration else ""),
        part_type=typ, design=design, bearing=bearing, seal=seal, h=h, T=float(t) if t is not None else value("T"), alteration=alteration,
        d=value("d"), D=value("D"), dh=value("dh"), B=value("B"), top=value("top"), L=value("L"), L1=value("L1"), kkc=kkc_of(value("d")),
        shoulder=DRAWING.get((design, "shoulder"), 0.0), M=M, tap_depth=M * tap if M else None, G=value("G"), W=value("W"), W1=value("W1"),
        S=value("S"), d1=value("d1"), ring_t=None if design == "block-double" else ring_thickness(value("D")),
        housing_material=kind["housing_material"], bearing_material=SEALS[seal]["bearing_material"] or kind["bearing_material"],
        ring_material=kind["ring_material"], surface=kind["surface"], source=row["source"], page=row["page"])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BGBK6000ZZ-30", "BGBW6000ZZ-25-30", "BGLK6000DD-30"]:
        print(parse(c))
