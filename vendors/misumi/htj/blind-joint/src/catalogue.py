"""MISUMI blind joint components (HCJ, SHCJ screw joints and the HTJXL Torx bits): ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.2844-2845 "Blind Joint
Components". The tapping joints HTJ on p.2844 are refused: see HTJ_REASON. Codes: HCJ<No.>, SHCJ6, HTJXL<No.>.
The words of every refusal are the ones parametric/*/generator.rhai gives.
"""
from __future__ import annotations
import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return {r["key"]: r for r in csv.DictReader(f)}


TYPES, SETS, SCREWS, PLATES = _rows("types"), _rows("sets"), _rows("screws"), _rows("plates")
ANGLE, BITS, SCALED, APPEARANCE = _rows("angle_plate"), _rows("bits"), _rows("scaled"), _rows("appearance")
CODE = re.compile(r"^(HTJXL|SHCJ|HCJ|HTJ)[- ]?([0-9A-Z-]{1,20})$", re.I)
PAGE = "(2019 US catalog p.2844)"            # HTJ and HTJXL
JOINT_PAGE = "(2019 US catalog p.2845)"      # screw joints
HTJ_REASON = ("not built: the catalog prints no shank or thread diameter for HTJ, only the extrusion's pilot hole, and draws one "
              "figure for all three sizes")
HTJ_SIZES = ("5", "6", "8")
BIT_FOR_HTJ = {"5": "25", "6": "40", "8": "40"}
NUMBER = lambda v: float(v) if v else None


@dataclass
class Part:
    code: str
    part_type: str
    size: str
    material: str
    surface: str
    page: str = "2844"
    source: str = "S1"
    screw: dict = field(default_factory=dict)     # printed screw bolt columns, screw joints
    plate: dict = field(default_factory=dict)     # printed joint plate columns
    bit: dict = field(default_factory=dict)       # printed Torx bit columns

    @property
    def angle(self):
        return self.size == "8-60"


def refuse(code, why):
    raise ValueError(f"{code}: {why} {PAGE}")


def near_size(size, listed):
    """The listed No. that `size` stands for when only hyphens differ."""
    plain = size.replace("-", "")
    return next((s for s in listed if s.replace("-", "") == plain), None)


def option_size(size, listed):
    """The longest listed No. that `size` starts with and continues after a hyphen."""
    found = [s for s in listed if size.startswith(s + "-")]
    return max(found, key=len) if found else None


def joint_problem(kind, size):
    """Why HCJ<size> or SHCJ<size> is refused, or None."""
    code = kind + size
    listed = list(SETS)
    if size not in listed:
        same = near_size(size, listed)
        if same:
            return f"{code}: did you mean {kind}{same}? {JOINT_PAGE}"
        base = option_size(size, listed)
        if base:
            return f"{code}: no option is printed for screw joints; order {kind}{base} {JOINT_PAGE}"
        return f"{code}: No.{size} is not listed for {kind}; listed: {', '.join(listed)} {JOINT_PAGE}"
    if kind not in SETS[size]["types"].split("|"):
        return f"{code}: SHCJ is listed for No.6 only; No.{size} is made in steel, HCJ{size} {JOINT_PAGE}"
    return None


def bit_problem(size):
    code = "HTJXL" + size
    if size in BITS:
        return None
    plain = size.replace("-", "").removeprefix("T")
    if plain in BITS:
        return f"{code}: did you mean HTJXL{plain}? {PAGE}"
    if plain in BIT_FOR_HTJ:
        return f"{code}: HTJXL is numbered by its Torx drive; the bit for HTJ{plain} is HTJXL{BIT_FOR_HTJ[plain]} {PAGE}"
    return f"{code}: No.{size} is not listed for HTJXL; listed: {', '.join(BITS)} {PAGE}"


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError("MISUMI blind joint components have no order options")
    shown = code.strip().upper()
    m = CODE.match(shown)
    if not m:
        raise ValueError(f"`{shown}` is not a MISUMI blind joint ordering code")
    kind, size = m[1], m[2]                  # SolidCraft's template reads one hyphen or space after the type, so this does too
    shown = kind + size
    if kind == "HTJ":
        plain = size.lstrip("-")
        if plain in HTJ_SIZES:
            refuse("HTJ" + plain, HTJ_REASON)
        refuse(shown, "HTJ is listed as No.5, 6 and 8, and none of them is built")
    if kind == "HTJXL":
        problem = bit_problem(size)
        if problem:
            raise ValueError(problem)
        t = TYPES[kind]
        return Part(code=shown, part_type=kind, size=size, material=t["material"], surface=t["surface"],
                    bit={k: (v if k == "drive" else NUMBER(v)) for k, v in BITS[size].items() if k in ("drive", "tip_b", "l", "e", "f")})
    problem = joint_problem(kind, size)
    if problem:
        raise ValueError(problem)
    t, row = TYPES[kind], SETS[size]
    screw = {k: NUMBER(v) for k, v in SCREWS[row["screw"]].items() if k not in ("key", "source", "page", "status")}
    table = ANGLE if size == "8-60" else PLATES
    plate = {k: NUMBER(v) for k, v in table[size].items() if k not in ("key", "source", "page", "status")}
    if size == "8-60":
        plate["hole_x"] = float(SCALED["hole_x"]["value"])
    return Part(code=shown, part_type=kind, size=size, material=t["material"], surface=t["surface"], page="2845", screw=screw, plate=plate)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["HCJ6", "HCJ8-60", "HTJXL25"]:
        print(parse(c))
