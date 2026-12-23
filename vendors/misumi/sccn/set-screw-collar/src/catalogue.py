"""MISUMI set screw shaft collars, standard, wide and compact type: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.330 (standard and wide) and
p.331 (compact), one PDF spread. Code: <type><D>-<B>. Public catalog pages only; no MISUMI CAD.

Frame: the collar axis is Z, the faces at z = 0 and z = B. The end with the chamfer from d1 to D1 (30 degrees) is at z = B; the two
set screw holes are radial at z = B/2, drawn toward +X and +Y as the front view shows them.
"""
from __future__ import annotations
import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI set screw shaft collars"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


TYPES = _load("types.csv")
LINES = {"standard": _load("standard.csv"), "wide": _load("wide.csv"), "compact": _load("compact.csv")}
DRILLS = {k: float(r["drill"]) for k, r in _load("tap.csv").items()}
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
PAGES = {"standard": "330", "wide": "330", "compact": "331"}
KNOBS = ("KB", "WKB")

TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$", re.I)
REST = re.compile(r"^([1-9][0-9]?)-([1-9][0-9]?)(?:-([A-Z0-9]{1,8}))?$")


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass
class Collar:
    code: str
    part_type: str
    series: str
    d: int                     # D as printed
    bore: float                # as drawn
    bore_limits: tuple
    b: int
    d1: float                  # D1, the outside diameter
    face_d: float | None       # d1, the end face diameter; None when the page prints a dash
    c: float
    m: str                     # set screw thread
    screw_length: int
    material: str
    surface: str
    accessory: str
    page: str
    source: str = "S1"

    @property
    def angled(self):
        """The end at z = B carries the 30 degree chamfer from d1."""
        return self.face_d is not None and self.face_d < self.d1

    @property
    def plain(self):
        """d1 = D1 (wide type, D 5 and D 6): the end at z = B has no outside chamfer."""
        return self.face_d is not None and self.face_d == self.d1


def _by_width(series):
    """One row for each D and B of a printed table (tools/row-check reads it)."""
    return [{**r, "size": r["D"], "w": b} for r in LINES[series].values() for b in r["B"].split("|")]


STANDARD_SIZES, WIDE_SIZES = _by_width("standard"), _by_width("wide")


def lines_of(series, d):
    """The printed lines of D in the table of a series: (key, row)."""
    return [(k, r) for k, r in LINES[series].items() if r["D"] == d]


def diameters(series):
    return list(dict.fromkeys(r["D"] for r in LINES[series].values()))


def widths(series, d):
    return [b for _, r in lines_of(series, d) for b in r["B"].split("|")]


def line_of(series, d, b):
    return next((r for _, r in lines_of(series, d) if b in r["B"].split("|")), None)


def starred(row, b):
    return b in (row.get("star_B") or "").split("|")


def reason(typ, d, b):
    """Why a listed D and B is not offered in `typ`: "" when it is, else one of dash, d18, d50, star, unnamed, conflict."""
    series = TYPES[typ]["series"]
    row = line_of(series, d, b)
    if row[typ] != "yes":
        return "dash"
    if series == "standard":
        if d == "18" and typ.startswith("SCCA"):
            return "d18"
        if d == "50" and b == "20":
            return "" if typ in ("SCCN", "SSCCN") else "d50"
        if starred(row, b):
            if typ.startswith("SCCA"):
                return "star"
            if typ == "SSCCN":
                return "unnamed"
    if series == "wide" and starred(row, b) and typ != "SCC":
        return "conflict" if all(starred(row, x) for x in row["B"].split("|")) else "star"
    return ""


def offered_as(series, d, b):
    """The codes under which the page does offer this D and B."""
    return [f"{t}{d}-{b}" for t, kind in TYPES.items() if kind["series"] == series and not reason(t, d, b)]


def problem(typ, d, b):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    series = TYPES[typ]["series"]
    page = f"(2019 US catalog p.{PAGES[series]})"
    name = f"{typ}{d}-{b}"
    if d not in diameters(series):
        return f"{name}: D {d} mm is not listed for the {series} type {page}; listed: {', '.join(diameters(series))}"
    if b not in widths(series, d):
        return f"{name}: B {b} mm is not listed for D {d} {page}; listed: {', '.join(widths(series, d))}"
    why = reason(typ, d, b)
    if not why:
        return ""
    text = {
        "dash": f"{name}: the table prints a dash for {typ} at D {d} with B {b} {page}",
        "d18": f"{name}: D 18 is not available for SCCA, SCCAW and SCCAB {page}",
        "d50": f"{name}: D 50 with B 20 is available for SCCN and SSCCN only {page}",
        "star": f"{name}: B {b} is marked * for D {d}, which the note leaves out for {typ} {page}",
        "unnamed": f"{name}: B {b} is marked * for D {d}; the note names SCCN, PSCCN and SCCN only, so SSCCN is not printed for it {page}",
        "conflict": (f"{name}: the line has a dot for {typ}, but the notes say a * marked B is not available for it; "
                     f"the page disagrees with itself, so it is refused {page}"),
    }[why]
    others = offered_as(series, d, b)
    return text + (f"; offered as {', '.join(others)}" if others else "")


def alteration_problem(typ, d, b, alt):
    """The answer to a code with a suffix: the knob alterations are separate parts and are not modeled."""
    series = TYPES[typ]["series"]
    name = f"{typ}{d}-{b}-{alt}"
    if alt not in KNOBS:
        return f"{name}: alteration {alt} is not printed; printed: {', '.join(KNOBS)} (2019 US catalog p.330)"
    low, high, narrow, wide = (int(DRAWING[k]) for k in ("knob_d_min", "knob_d_max", "knob_b_min", "knob_b_max"))
    if series == "compact" or not low <= int(d) <= high or not narrow <= int(b) <= wide:
        return (f"{name}: {alt} is printed for D {low} to {high} with B {narrow} to {wide} and not for the compact type "
                f"(2019 US catalog p.330)")
    return f"{name}: the {alt} knurled knob is a separate part and is not modeled; the collar itself is {typ}{d}-{b} (2019 US catalog p.330)"


def parse(code: str, **opts) -> Collar:
    if opts:
        raise ValueError("MISUMI set screw shaft collars have no order options")
    if not (m := TYPE.match(code.strip())):
        raise NotPrinted(f"`{code.strip().upper()}` is not a {NAME} ordering code")
    typ, rest = m[1].upper(), m[2].upper()
    series = TYPES[typ]["series"]
    if rest in diameters(series):
        listed = [f"{typ}{rest}-{b}" for b in widths(series, rest) if not reason(typ, rest, b)]
        if listed:
            raise ValueError(f"{typ}{rest}: B is missing; did you mean {' or '.join(listed)}?")

    def read_code(whole):
        parts = REST.match(whole[len(typ):]) if whole.startswith(typ) else None
        if not parts:
            raise NotPrinted(f"`{whole}` is not a {NAME} ordering code")
        return _collar(typ, *parts.groups(""))

    return hyphen.parse(typ + rest, read_code, NotPrinted)


def _collar(typ, d, b, alt):
    if message := problem(typ, d, b):
        raise ValueError(message)
    if alt:
        raise ValueError(alteration_problem(typ, d, b, alt))
    kind = TYPES[typ]
    series = kind["series"]
    row = line_of(series, d, b)
    size = int(d)
    if series == "wide":                      # H7: the nominal value is the lower limit
        bore, limits = float(size), (float(size), size + float(row["bore_upper"]))
    else:                                     # +0.01 to +0.05: drawn at the middle
        limits = (size + DRAWING["bore_lower"], size + DRAWING["bore_upper"])
        bore = round(sum(limits) / 2, 6)
    thread, length = row["M"], row["screw_length"]
    if series == "standard" and row["small_B"] == b:
        thread, length = row["small_M"], row["small_length"]
    return Collar(code=f"{typ}{d}-{b}", part_type=typ, series=series, d=size, bore=bore, bore_limits=limits, b=int(b),
                  d1=float(row["D1"]), face_d=float(row["d1"]) if row["d1"] else None, c=float(row["C"]), m=thread,
                  screw_length=int(length), material=kind["material"], surface=kind["surface"], accessory=kind["accessory"],
                  page=row["page"], source=row["source"])


def angled_depth(part):
    """The length along the axis of the chamfer from d1 to D1: from its two diameters and the printed angle to the end face."""
    return (part.d1 - part.face_d) / 2 * math.tan(math.radians(DRAWING["face_angle"]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SCCN12-10", "SCC8-8", "SSCCJ25-10"]:
        print(parse(c))
