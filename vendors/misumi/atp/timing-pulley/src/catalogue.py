"""MISUMI H type (12.7 mm pitch) timing pulleys ATP, ATPA, ATPB, ATPK, ATPN, ATPT and ATPP: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml):
  - S1: MISUMI FA catalog 2019 US, p.1360 "Timing Pulleys, H Type" and its continuation p.1361
The pulley lies along X from x = 0: the toothed body is x = 0 to W, and the hub of the B and D shapes is x = W to L (+X side).
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
TEETH = {r["key"]: r for r in read_csv(DATA / "teeth.csv")}
WIDTHS = {r["key"]: r for r in read_csv(DATA / "widths.csv")}
INCH = {r["key"]: float(r["mm"]) for r in read_csv(DATA / "inch.csv")}
THREADS = read_csv(DATA / "threads.csv")
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
TAPS = {r["key"]: float(r["value"]) for r in read_csv(DATA / "appearance.csv")}
DIM = {r["key"]: float(r["value"]) for r in read_csv(DATA / "dimensions.csv")}
KEYWAYS = {r["key"]: r for r in read_csv(DATA / "keyways.csv")}
PAGE = "1360"
LETTERS = "ABCDEFGHJKLMNPQRS"
SPECS = ("HU", "PU", "NU", "WB", "H", "P", "N", "C", "V", "F", "Y")
ALTERATIONS = ("KC90", "QSC", "QFC", "QTC", "ZTC", "ZFC", "ZSC", "SRG", "BTC", "NFC", "RFC", "LFC", "TPC", "SLH", "KSC", "KTC", "KFC", "BC", "FC")
TEETH_TEXT = "14, 15, 16, 17, 18, 19, 20, 21, 22, 24, 25, 26, 28, 30, 32, 34, 36, 38, 40, 42, 44, 48, 50, 60, 72"
FORMS = {"H": "H<d>", "HU": "HU<letter>", "P": "P<d>", "N": "N<d>", "V": "V<d>-Z<Z>-J<J>", "F": "F<d>-Z<Z>-J<J>",
         "Y": "Y<d>-Q<Q>-R<R>-S<S>-T<T>", "WB": "WB<d>-Q<Q>-R<R>-S<S>-T<T>"}
RANGES = {"H": "h", "HU": "hu", "P": "p", "N": "n", "V": "v_d", "F": "v_d", "Y": "y_d", "WB": "y_d"}
HEAD = re.compile(r"^(ATPA|ATPB|ATPK|ATPN|ATPT|ATPP|ATP)([0-9]{2})(H[0-9]{3})-([A-Z])-([A-Z0-9.\-]+)$")
INTEGER = re.compile(r"^[1-9][0-9]{0,2}$")
LENGTH = re.compile(r"^[1-9][0-9]?(\.[0-9])?$")


@dataclass
class Pulley:
    code: str
    type: str
    teeth: int
    width: str
    shape: str
    spec: str
    bore: float
    near_d: float          # counterbore at x = 0 (V: Z, Y and WB: Q); 0 = none
    near_h: float
    near2_d: float         # second step from x = 0 (WB: R, to the depth S + T)
    near2_h: float
    far_d: float           # counterbore at the far end (F: Z, Y: R); 0 = none
    far_h: float
    pd: float
    od: float
    flange_f: float        # 0 for the D shape, which has no flange
    flange_t: float
    shoulder_e: float      # E of this shape
    hub_d: float           # 0 for the A shape
    belt_a: float
    width_w: float
    overall: float         # W for the A shape, L for the B and D shapes
    recess_h: float        # D shape only, else 0
    thread: str            # "" without tapped holes
    thread_size: int
    tap_hole: float
    screw_x: float
    screw_reach: float     # radius of the surface the tapped holes open on
    page: str = PAGE
    source: str = "S1"
    key_b: float = 0.0     # N: keyway width, 0 without a keyway
    key_t: float = 0.0     # N: keyway depth from the bore on the keyway center line


def number(value):
    return ("%g" % value)


def whole(text):
    return int(text) if INTEGER.match(text) else None


def span(row, column):
    low, high = row[column].split(":")
    return low, high


def thread_of(bore):
    for row in THREADS:
        if float(row["d_from"]) <= bore <= float(row["d_to"]):
            return row
    return None


def split_spec(text):
    for spec in SPECS:
        if text.startswith(spec):
            return spec, text[len(spec):]
    return "", text


def check_family(name, kind, teeth, width):
    if width == "H300":
        raise ValueError(f"{name}: H300 is not offered as a pulley (2019 US catalog p.{PAGE} lists H075, H100, H150 and H200; H300 is only in the dimension table)")
    if width not in WIDTHS:
        raise ValueError(f"{name}: {width} is not a belt width on 2019 US catalog p.{PAGE}; offered: H075, H100, H150, H200")
    if "T" + teeth not in TEETH:
        raise ValueError(f"{name}: {teeth} teeth is not offered (2019 US catalog p.{PAGE}); offered: {TEETH_TEXT}")
    count = int(teeth)
    if count > int(TYPES[kind]["max_teeth"]):
        raise ValueError(f"{name}: {kind} is an aluminum type, offered with 14 to 36 teeth; only the steel types ATPT, ATP and ATPP have {teeth} teeth (2019 US catalog p.{PAGE})")
    if count > 36 and width in ("H075", "H200"):
        raise ValueError(f"{name}: H075 and H200 are offered up to 36 teeth; {teeth} teeth has H100 and H150 (2019 US catalog p.{PAGE})")


def shapes_of(count):
    if count <= 36:
        return "A and B"
    if count >= 60:
        return "D"
    return "A" if count == 50 else "A and D"


def check_shape(name, count, shape):
    if shape not in ("A", "B", "D"):
        raise ValueError(f"{name}: {shape} is not a pulley shape on 2019 US catalog p.{PAGE}; the page has A, B and D")
    if shape == "D" and count == 50:
        raise ValueError(f"{name}: the D shape at 50 teeth is not offered: the table prints E (175) under 50 teeth and its note gives the values in parentheses to 38-48 teeth (2019 US catalog p.{PAGE})")
    if shape == "B" and count > 36 or shape == "D" and count < 38 or shape == "A" and count >= 60:
        raise ValueError(f"{name}: shape {shape} is not offered for {count} teeth (2019 US catalog p.{PAGE}); offered: {shapes_of(count)}")


def check_spec(name, spec, shape):
    if spec in ("NU", "C"):
        raise ValueError(f"{name}: the keyed bore {spec} is not modeled: its keyway dimensions are on p.1338, not on p.{PAGE}")
    if spec == "PU":
        raise ValueError(f"{name}: the tapped inch bore PU is not modeled: the tapped hole table on p.{PAGE} is headed P / N / C and prints "
                         "no thread size for an inch bore")
    if spec == "":
        raise ValueError(f"{name}: unknown shaft bore specification (2019 US catalog p.{PAGE}); offered here: H, HU, P, N, V, F, Y, WB")
    if spec == "V" and shape == "D":
        raise ValueError(f"{name}: the V bore is not available for the D shape (2019 US catalog p.{PAGE})")
    if spec == "F" and shape != "B":
        raise ValueError(f"{name}: the F bore is for the B shape only (2019 US catalog p.{PAGE})")
    if spec in ("Y", "WB") and shape != "A":
        raise ValueError(f"{name}: the {spec} bore is for the A shape only (2019 US catalog p.{PAGE})")


def grammar(name, head, spec):
    return ValueError(f"{name}: not written as the catalog orders it; expected {head}{FORMS[spec]}")


def read_extras(name, head, spec, value, extras):
    """The numbers after the bore value, by their letters; then any alteration is refused."""
    letters = {"V": "ZJ", "F": "ZJ", "Y": "QRST", "WB": "QRST"}.get(spec, "")
    if value == "" or (spec == "HU" and value not in LETTERS) or (spec != "HU" and whole(value) is None):
        raise grammar(name, head, spec)
    if len(extras) < len(letters):
        raise grammar(name, head, spec)
    found = {}
    for letter, token in zip(letters, extras):
        text = token[1:]
        if token[:1] != letter or not (LENGTH.match(text) if letter == "J" else whole(text) is not None):
            raise grammar(name, head, spec)
        found[letter] = float(text)
    for token in extras[len(letters):]:
        for alteration in ALTERATIONS:
            if token.startswith(alteration):
                raise ValueError(f"{name}: the alteration {token} is not modeled here")
        raise grammar(name, head, spec)
    return found


def bore_mm(spec, value):
    return INCH[value] if spec == "HU" else float(value)


def near_bore(spec, value, low, high, head):
    """A bore code next to a refused one, or "" when none is certain."""
    if spec not in ("H", "HU", "P", "N"):
        return ""
    if spec == "HU":
        pick = low if LETTERS.index(value) < LETTERS.index(low) else high
    else:
        if spec == "P":
            high = str(min(int(high), 65))
        if spec == "N":
            high = str(min(int(high), 50))
        pick = low if int(value) < int(low) else high
    return f"; did you mean {head}{spec}{pick}?"


def check_bore(name, head, row, side, shape, spec, value):
    column = RANGES[spec] + "_" + side if spec not in ("Y", "WB") else "y_d"
    low, high = span(row, column)
    if spec == "HU":
        inside = LETTERS.index(low) <= LETTERS.index(value) <= LETTERS.index(high)
    else:
        inside = int(low) <= int(value) <= int(high)
    if not inside:
        near = near_bore(spec, value, low, high, head)
        raise ValueError(f"{name}: bore {value} is outside {low} to {high} for {row['teeth']} teeth, {shape} shape, {spec} (2019 US catalog p.{PAGE}){near}")


def check_thread(name, head, value):
    bore = float(value)
    if thread_of(bore) is None:
        near = f"; did you mean {head}P65?"
        raise ValueError(f"{name}: no tapped hole size is printed for a {number(bore)} mm bore (the table gives 12, 13-17, 18-30, 31-46 and 47-65, p.{PAGE}){near}")


def check_keyway(name, head, value):
    bore = int(value)
    if 51 <= bore <= 54:
        raise ValueError(f"{name}: N bores of 51 to 54 mm cannot be manufactured (2019 US catalog p.{PAGE}); did you mean {head}N50?")
    if value not in KEYWAYS:
        raise ValueError(f"{name}: no keyway size is printed for a {value} mm bore (the New JIS table, European catalog p.1498, ends at 50N); did you mean {head}N50?")


def check_stepped(name, row, spec, side, shape, bore, found, width_w, overall):
    low, high = span(row, "v_z_" + side)
    z, j = found["Z"], found["J"]
    if not int(low) <= z <= int(high):
        raise ValueError(f"{name}: Z{number(z)} is outside {low} to {high} for {row['teeth']} teeth, {shape} shape (2019 US catalog p.{PAGE})")
    if spec == "F" and z <= bore:           # the page prints Z - d >= 2 for V only; F needs a step at all
        raise ValueError(f"{name}: Z{number(z)} is not larger than d{number(bore)}, so there is no step (2019 US catalog p.{PAGE})")
    if spec == "V" and z - bore < DIM["step_min"]:
        raise ValueError(f"{name}: Z - d must be at least 2 (2019 US catalog p.{PAGE})")
    limit = (width_w if shape == "A" else overall) - DIM["j_margin"]
    if not DIM["j_min"] <= j <= limit:
        raise ValueError(f"{name}: J must be from 3.0 to {number(limit)} mm, {'W' if shape == 'A' else 'L'} - 3.0 (2019 US catalog p.{PAGE})")


def check_both(name, row, spec, bore, found, width_w):
    low, high = span(row, "y_qr")
    for letter in "QR":
        if not int(low) <= found[letter] <= int(high):
            raise ValueError(f"{name}: {letter}{number(found[letter])} is outside {low} to {high} for {row['teeth']} teeth (2019 US catalog p.{PAGE})")
    pairs = (("Q", "d"), ("R", "d")) if spec == "Y" else (("Q", "R"), ("R", "d"))
    values = dict(found, d=bore)
    for large, small in pairs:
        if values[large] - values[small] < DIM["step_min"]:
            raise ValueError(f"{name}: {large} - {small} must be at least 2 (2019 US catalog p.{PAGE})")
    for letter in "ST":
        if not DIM["s_min"] <= found[letter] <= DIM["s_max"]:
            raise ValueError(f"{name}: {letter} must be from 3 to 28 mm (2019 US catalog p.{PAGE})")
    limit = width_w - DIM["st_margin"]
    if found["S"] + found["T"] > limit:
        raise ValueError(f"{name}: S + T must be at most {number(limit)} mm, W - 3 (2019 US catalog p.{PAGE})")


def parse(code: str, **opts) -> Pulley:
    if opts:
        raise ValueError("MISUMI ATP pulleys have no order options")
    name = code.strip().upper()
    m = HEAD.match(name)
    if not m:
        raise ValueError(f"{name}: not a MISUMI H type timing pulley code; expected e.g. ATP18H150-B-H20 (type, teeth, belt width, pulley shape, shaft bore)")
    kind, teeth, width, shape, rest = m.groups()
    check_family(name, kind, teeth, width)
    count = int(teeth)
    check_shape(name, count, shape)
    parts = rest.split("-")
    spec, value = split_spec(parts[0])
    check_spec(name, spec, shape)
    head = f"{kind}{teeth}{width}-{shape}-"
    found = read_extras(name, head, spec, value, parts[1:])
    row, size = TEETH["T" + teeth], WIDTHS[width]
    side = "a" if shape == "A" else "b"
    check_bore(name, head, row, side, shape, spec, value)
    bore = bore_mm(spec, value)
    width_w = float(size["part_w"])
    hub_length = size["l_14_36" if count <= 36 else "l_72" if count == 72 else "l_38_60"]
    overall = width_w if shape == "A" else float(hub_length)
    tapped = spec in ("P", "N")
    key = None
    if spec == "N":
        check_keyway(name, head, value)
        key = KEYWAYS[value]
    if tapped:
        check_thread(name, head, value)
    if spec in ("V", "F"):
        check_stepped(name, row, spec, side, shape, bore, found, width_w, overall)
    if spec in ("Y", "WB"):
        check_both(name, row, spec, bore, found, width_w)
    near = near2 = far = (0.0, 0.0)
    if spec == "V":
        near = (found["Z"], found["J"])
    if spec == "F":
        far = (found["Z"], found["J"])
    if spec in ("Y", "WB"):
        near = (found["Q"], found["S"])
    if spec == "Y":
        far = (found["R"], found["T"])
    if spec == "WB":
        near2 = (found["R"], found["S"] + found["T"])
    thread = thread_of(bore) if tapped else None
    od = float(row["od"])
    hub_d = 0.0 if shape == "A" else float(row["hub_d"])
    screw_x = 0.0
    if tapped:
        screw_x = width_w / 2 if shape == "A" else overall - DIM["screw_from_end_b" if shape == "B" else "screw_from_end_d"]
    return Pulley(
        name, kind, count, width, shape, spec, bore, near[0], near[1], near2[0], near2[1], far[0], far[1], float(row["pd"]), od,
        0.0 if shape == "D" else float(row["flange_f"]), 0.0 if shape == "D" else float(row["flange_t"]),
        float(row["e_d" if shape == "D" else "e_ab"]), hub_d, float(size["part_a"]), width_w, overall,
        float(size["recess_h"]) if shape == "D" else 0.0, thread["thread"] if thread else "", int(thread["size"]) if thread else 0,
        TAPS["tap_hole_m" + thread["size"]] if thread else 0.0, screw_x, (od if shape == "A" else hub_d) / 2 if tapped else 0.0,
        key_b=float(key["b"]) if key else 0.0, key_t=float(key["t"]) if key else 0.0)
