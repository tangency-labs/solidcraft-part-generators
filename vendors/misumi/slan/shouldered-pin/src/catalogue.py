"""MISUMI shouldered locating pins with a selectable tip, threaded and set screw flat: code parser and dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.1650 and 1651 (file
2019_US_1650_001). Public catalog pages only; no MISUMI CAD. P is compared in tenths of a millimeter, as
parametric/*/generator.rhai does.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NOT_A_CODE = ("not a MISUMI shouldered locating pin ordering code; write it as SLANAA6-P6.8-B14-L8-A30-E2, SLATAB8-P7.5-B15-A60 or "
              "R-SANAB10-P4.5-B10-L5-A60-KD (2019 US catalog pp.1650-1651)")
SLACK = 1e-6                    # a size exactly on a printed limit passes


def _load(name):
    return {str(r["key"]): r for r in read_csv(DATA / name)}


def _t(value):
    return int(round(10 * float(value)))


def _items(value):
    return [v for v in str(value).split("|") if v]


TYPES = _load("types.csv")
THREADED = _load("threaded.csv")
FLAT = _load("flat.csv")
LANDS = _load("lands.csv")
ANGLES = _load("angles.csv")
WRENCH = {k: float(r["H1"]) for k, r in _load("wrench.csv").items()}
THREAD_LENGTHS = {k: float(r["fc_max_per_m"]) for k, r in _load("thread_lengths.csv").items()}
MC_SIZES = [int(k[1:]) for k in _load("mc_sizes.csv")]
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
LIMITS = {k: float(r["value"]) for k, r in _load("limits.csv").items()}
SEP = r"[ \-_/.]?"              # SolidCraft lets one separator stand between two fields
CODE = re.compile(r"^(%s)%s([AB])%s([0-9T]{1,4})-P%s([0-9.]{1,8})-B%s([0-9.]{1,8})(?:-L%s([0-9.]{1,8}))?-A%s([0-9.]{1,8})"
                  r"(?:-E%s([0-9.]{1,8})|(?!-E.))(?:-([A-Z0-9-]{1,24}))?$"
                  % ("|".join(sorted(TYPES, key=len, reverse=True)), *([SEP] * 7)), re.I)
NUMBER = re.compile(r"^(0|[1-9][0-9]{0,2})(?:\.([0-9]+))?$")


@dataclass
class Pin:
    code: str
    part_type: str
    kind: str               # threaded or flat (set screw)
    diamond: bool
    tip: str                # A tapered, B tapered with a ball end
    d_code: str
    d: float                # D, the shank
    p: float                # P, the pin
    b: float                # B, flange to the start of the tip
    l: float                # L, shank
    a: int                  # A, full angle of the tip
    e: float                # E of tip A, 0 on tip B
    r: float                # R of tip B, 0 on tip A
    l1: float               # threaded: the thread; flat: the end land, and once more the neck
    h: float                # H, the flange
    m: int                  # thread, 0 on the set screw types
    neck: float             # d of the set screw neck, 0 on the threaded types
    w: float                # land width of the diamond
    h1: float               # SC: across the wrench flats
    alteration: str         # "", KC, KD, SC, MC.. or FC..
    material: str
    surface: str
    page: str
    source: str = "S1"


def tenths(text):
    """Tenths of a millimeter of 7, 7.5 or 7.50, else None."""
    m = NUMBER.match(text or "")
    if not m or (m[2] or "")[1:].strip("0"):
        return None
    return int(m[1]) * 10 + int((m[2] or "0")[0])


def one(value):
    return f"{value // 10}.{value % 10}"


def short(value):
    return one(value).removesuffix(".0")


def whole(text, low, high):
    """The whole number the text writes if it lies in the range, else None."""
    value = tenths(text)
    return value // 10 if value is not None and value % 10 == 0 and low <= value // 10 <= high else None


class _Reading:
    """The fields of one code, checked in the order they are written."""

    def __init__(self, typ, tip, d, p, b, l, a, e, alt):
        self.typ, self.tip, self.d, self.p, self.b, self.l, self.a, self.e, self.alt = typ, tip, d, p, b, l, a, e, alt
        self.row = TYPES[typ]
        self.threaded, self.diamond = self.row["kind"] == "threaded", self.row["shape"] == "diamond"
        self.dicoat = int(self.row["dicoat"]) == 1
        self.page = "1650" if self.threaded else "1651"

    def spelled(self, l=None, e=None):
        l, e = self.l if l is None else l, self.e if e is None else e
        return (f"{self.typ}{self.tip}{self.d}-P{self.p}-B{self.b}" + (f"-L{l}" if l else "") + f"-A{self.a}" + (f"-E{e}" if e else "")
                + (f"-{self.alt}" if self.alt else ""))

    def refuse(self, why):
        raise ValueError(f"{self.spelled()}: {why} (2019 US catalog p.{self.page})")

    def size(self):
        table = THREADED if self.threaded else FLAT
        if self.d not in table:
            self.refuse(f"D {self.d} is not listed; listed: {', '.join(table)}")
        return table[self.d]

    def pin(self, size):
        low, high, value = _t(size["p_min"]), _t(size["p_max"]), tenths(self.p)
        if value is None or not low <= value <= high:
            self.refuse(f"P {self.p} is not offered for D {self.d}: {one(low)} to {one(high)} in 0.1 mm steps")
        return value

    def length_b(self, p):
        own = self.dicoat and not self.threaded
        low, high = int(LIMITS["b_min_dicoat_flat" if own else "b_min"]), int(LIMITS["b_max"])
        value = whole(self.b, low, high)
        if value is None:
            self.refuse(f"B {self.b} is not offered{' for the Dicoat treated set screw types' if own else ''}: {low} to {high} in 1 mm steps")
        most = int(LIMITS["b_per_p"]) * p
        if 10 * value > most:
            self.refuse(f"B {value} is more than P x 4 = {short(most)}")
        return value

    def length_l(self, size):
        if not self.threaded:
            if self.l:
                self.refuse(f"L is {size['L']} for D {self.d} and is not part of the code; write {self.spelled(l='')}")
            return int(size["L"])
        listed, limited = _items(size["l_list"]), _items(size["l_round_only"])
        open_to = [v for v in listed if v not in limited] if self.diamond or self.dicoat else listed
        if not self.l:
            self.refuse(f"L is missing; listed for D {self.d}: {', '.join(open_to)}")
        value = whole(self.l, 1, 99)
        if str(value) in limited and str(value) not in open_to:
            self.refuse(f"L {value} is printed in ( ) for D {self.d}, so it is not for the diamond shape or Dicoat treatment; "
                        f"listed: {', '.join(open_to)}")
        if str(value) not in open_to:
            self.refuse(f"L {self.l} is not listed for D {self.d}; listed: {', '.join(open_to)}")
        return value

    def angle(self):
        listed = [k for k, r in ANGLES.items() if self.tip == "A" or r["tip_b"] == "yes"]
        value = whole(self.a, 1, 180)
        if str(value) not in listed:
            of = " for tip shape B" if self.tip == "B" else ""
            self.refuse(f"A {self.a} is not offered{of}; listed: {', '.join(listed)}")
        return value

    def length_e(self, p, a):
        if self.tip == "B":
            if self.e:
                self.refuse(f"tip shape B has no E; write {self.spelled(e='')}")
            return 0
        low, high = int(LIMITS["e_min"]), int(LIMITS["e_max"])
        if not self.e:
            self.refuse(f"tip shape A needs E, {low} to {high} in 1 mm steps")
        value = whole(self.e, low, high)
        if value is None:
            self.refuse(f"E {self.e} is not offered: {low} to {high} in 1 mm steps")
        least = LIMITS["tip_min_dicoat" if self.dicoat else "tip_min"]
        if p / 10 - 2 * value * float(ANGLES[str(a)]["tan_half"]) < least - SLACK:
            self.refuse(f"the flat end P - 2E tan(A/2) would be less than {least:g}")
        return value

    def alteration(self, size, p):
        """(thread size, thread length, across the wrench flats, the alteration as it is printed)."""
        m, l1, alt = int(size["M"]) if self.threaded else 0, float(size["l1"]), self.alt
        if not alt:
            return m, l1, 0, ""
        if "-" in alt:
            self.refuse("this generator takes one alteration at a time: KC, KD, SC, MC or FC")
        if alt in ("KC", "KD", "SC"):
            if alt == "KC" and not self.diamond:
                self.refuse("KC is for the diamond shape only")
            if alt != "KC" and self.diamond:
                self.refuse(f"{alt} is for the round shape only")
            if alt == "KD" and _t(size["H"]) - p < _t(LIMITS["kd_gap"]):
                self.refuse(f"KD needs H - P of 2 or more; H is {size['H']}")
            return m, l1, WRENCH[str(size["H"])] if alt == "SC" else 0, alt
        if alt == "MK":
            self.refuse("MK is not modeled: the page does not print where the four grooves lie")
        if alt in ("RTC1", "RTC2", "RTC3"):
            self.refuse("RTC is not modeled: the page does not print the length of the 0.1 mm step behind the radius")
        value = whole(alt[2:], 1, 99) if alt[2:].isdigit() else None
        if alt[:2] not in ("MC", "FC") or value is None:
            self.refuse(f"alteration {alt} is not printed; this generator takes KC, KD, SC, MC and FC")
        if not self.threaded:
            self.refuse(f"{alt[:2]} is for the threaded types only")
        return (*self.thread(alt[:2], value, m, l1), 0, alt)

    def thread(self, alt, value, m, l1):
        if alt == "MC":
            fits = [v for v in MC_SIZES if m <= LIMITS["mc_part"] * v and v < m]
            if value not in fits:
                listed = ", ".join(f"MC{v}" for v in fits)
                if value < LIMITS["mc_min"] or m > LIMITS["mc_part"] * value or value >= m:
                    self.refuse(f"MC{value} is not offered for D {self.d}, the page prints D/3 to below D, 3 or more; drawn: {listed}")
                self.refuse(f"MC{value} is not modeled: the page prints no list, and M{value} is no first or second choice coarse thread; "
                            f"drawn for D {self.d}: {listed}")
            return value, l1
        if self.dicoat:
            self.refuse("FC is not for Dicoat treatment")
        most = int(m * THREAD_LENGTHS[str(m)])
        if not m <= value <= most:
            self.refuse(f"FC{value} is not offered for D {self.d}: {m} to {most} in 1 mm steps")
        return m, float(value)


def land(d_code, p):
    """W for P in tenths of a millimeter."""
    return next(float(r["W"]) for r in LANDS.values() if str(r["D"]) == d_code and _t(r["p_min"]) <= p <= _t(r["p_max"]))


def parse(code: str, **opts) -> Pin:
    if opts:
        raise ValueError("MISUMI shouldered locating pins have no order options")
    if not (m := CODE.match(code.strip())):
        raise ValueError(NOT_A_CODE)
    t = _Reading(*((v or "").upper() for v in m.groups()))
    size = t.size()
    p = t.pin(size)
    b, l, a = t.length_b(p), t.length_l(size), t.angle()
    e = t.length_e(p, a)
    thread, l1, h1, alt = t.alteration(size, p)
    number = (f"{t.typ}{t.tip}{t.d}-P{one(p)}-B{b}" + (f"-L{l}" if t.threaded else "") + f"-A{a}" + (f"-E{e}" if e else "")
              + (f"-{alt}" if alt else ""))
    return Pin(code=number, part_type=t.typ, kind=t.row["kind"], diamond=t.diamond, tip=t.tip, d_code=t.d, d=float(size["D"]), p=p / 10,
               b=float(b), l=float(l), a=a, e=float(e), r=float(size["R"]) if t.tip == "B" else 0.0, l1=l1, h=float(size["H"]), m=thread,
               neck=0.0 if t.threaded else float(size["d"]), w=land(t.d, p) if t.diamond else 0.0, h1=h1, alteration=alt,
               material=t.row["material"], surface=t.row["surface"], page=t.page)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["SLANAA6-P6.8-B14-L8-A30-E2", "SLATAB8-P7.5-B15-A60"]:
        print(parse(c))
