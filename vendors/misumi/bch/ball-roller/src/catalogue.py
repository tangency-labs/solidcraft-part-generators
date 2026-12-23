"""MISUMI ball rollers BCHG BCHO BCHT BCHW BCHY BCHC BCHE BCHH and ball roller units BUHL BUHA: code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, pp.1200-1201; S2, the same
catalog p.1198 (the two rollers the units are built with). Public catalog pages only; no MISUMI CAD.
Rollers: the axis is X, x = 0 is the mounting face and the ball points to +x. Units: the frame underside is z = 0, its length is X.
"""
from __future__ import annotations
import csv
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI ball rollers"


def _load(name):
    with (DATA / name).open(newline="") as stream:
        return {r["key"]: r for r in csv.DictReader(stream)}


STUDS, PRESS, SCREW = _load("studs.csv"), _load("press.csv"), _load("screw.csv")
UNITS, FRAMES = _load("units.csv"), _load("unit_frames.csv")
HEX, FIT = _load("hex_roller.csv")["BCHL16"], _load("press_roller.csv")["BCHA24"]
HOLES = {k: [float(x) for x in r["x_list"].split("|")] for k, r in _load("hole_positions.csv").items()}
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
SCALED = {k: float(r["value"]) for k, r in _load("scaled.csv").items()}
TYPES = _load("types.csv")
ROWS = {**STUDS, **PRESS, **SCREW, **UNITS}
DESIGNS = {"BCHG": "stud-roller", "BCHO": "stud-roller", "BCHT": "stud-roller", "BCHH": "stud-roller", "BCHW": "press-roller",
           "BCHY": "press-roller", "BCHC": "flange-roller", "BCHE": "flange-roller", "BUHL": "unit-hex", "BUHA": "unit-press"}
SHAPE = re.compile(r"[0-9]{1,4}")


@dataclass
class Part:
    code: str
    part_type: str
    size_no: str
    design: str
    values: dict = field(default_factory=dict)
    material: str = ""
    load: float = 0
    page: str = "1201"
    source: str = "S1"

    def __getattr__(self, name):
        values = self.__dict__.get("values", {})
        if name in values:
            return values[name]
        raise AttributeError(name)


def listed(typ):
    return [r["no"] for r in ROWS.values() if r["type"] == typ]


def _values(typ, no):
    """What is drawn, in millimeters, from the printed letters of the row."""
    key = typ + no
    if typ in ("BCHG", "BCHO", "BCHT"):
        r = STUDS[key]
        d, top, f1 = float(r["d"]), float(r["h1"]), float(r["F1"])
        v = dict(d=d, top=top, F1=f1, stud_len=float(r["h2"]), thread=r["thread"], core_d=float(r["D"]), core_len=top - f1,
                 nose_len=0.0, nose_d=0.0, flange_d=0.0, flange_t=0.0, flange_x=0.0, slot=typ != "BCHT")
        if typ == "BCHT":
            v.update(core_len=SCALED["T_body"], nose_d=float(r["D1"]), nose_len=top - f1 - SCALED["T_body"])
    elif typ == "BCHH":
        r = SCREW[key]
        d, top, f1, f2 = float(r["d"]), float(r["h1"]), float(r["F1"]), float(r["F2"])
        t = SCALED["H_flange_t"]
        v = dict(d=d, top=top, F1=f1, stud_len=float(r["h2"]), thread=f"M{DRAWING['stud_h']:g}", core_d=float(r["B"]),
                 core_len=f2 - t, flange_d=float(r["D"]), flange_t=t, flange_x=f2 - t, nose_d=float(r["D1"]), nose_len=top - f1 - f2,
                 slot=True)
    elif typ in ("BCHW", "BCHY"):
        r = PRESS[key]
        d, top, h, h1 = float(r["d"]), float(r["H"]), float(r["h"]), float(r["h1"])
        # The ball stands h1 out of the lip, as the drawing is drawn; the lip reaches from the body face h to there.
        v = dict(d=d, top=top, core_len=h, core_d=float(r["D"] if typ == "BCHW" else r["D1"]),
                 nose_d=float(r["D1"] if typ == "BCHW" else r["D2"]), nose_len=top - h1 - h, stand=h1)
        if typ == "BCHY":
            v.update(flange_d=float(r["D"]), flange_w=SCALED["Y_width"], flange_t=SCALED["Y_flange_t"], hole_d=SCALED["Y_hole"],
                     P=float(r["P"]))
    elif typ in ("BCHC", "BCHE"):
        r = SCREW[key]
        d, top, f1, f2 = float(r["d"]), float(r["h1"]), float(r["F1"]), float(r["F2"])
        v = dict(d=d, top=top, F1=f1, F2=f2, flange_d=float(r["D"]), nose_d=float(r["D1"]), nose_len=top - f1 - f2,
                 B=float(r["B"]), dome_h=float(r["h2"]), hole_pitch=float(r["G"]), hole_d=DRAWING["hole_c" if typ == "BCHC" else "hole_e"])
    else:
        r, frame = UNITS[key], FRAMES[typ]
        v = dict(L=float(no), rollers=int(r["rollers"]), holes=HOLES[no])
        v.update({k: float(frame[k]) for k in ("overall", "width", "height", "pitch", "end", "hole_span", "hole_d", "cbore_d",
                                               "cbore_depth")})
        if typ == "BUHL":
            v.update(d=float(HEX["d"]), S=float(HEX["S"]), H=float(HEX["H"]), stud_d=float(HEX["M"]), stud_len=float(HEX["L"]),
                     bore=float(HEX["M"]), stand=float(HEX["L1"]))
        else:
            v.update(d=float(FIT["d"]), body_d=float(FIT["D1"]), body_len=float(FIT["L"]), flange_d=float(FIT["D"]),
                     flange_t=float(FIT["H"]), bore=float(frame["bore"]), stand=float(FIT["L1"]))
    return v


def parse(code: str, **opts) -> Part:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    typ = next((t for t in DESIGNS if text.startswith(t)), None)
    if typ is None:
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    rest = text[len(typ):]
    if rest[:1] in (" ", "-", "_", "/", "."):       # SolidCraft takes one separator after the type
        rest = rest[1:]
        text = typ + rest
    if not SHAPE.fullmatch(rest):
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    if rest not in listed(typ):
        bare = rest.lstrip("0")
        if bare in listed(typ):
            raise ValueError(f"{text}: did you mean {typ}{bare}?")
        page = "1200" if typ.startswith("BU") else "1201"
        what = "overall length" if typ.startswith("BU") else "No."
        raise ValueError(f"{text}: {what} {rest} is not listed for {typ}; listed: {', '.join(listed(typ))} (2019 US catalog p.{page})")
    unit = typ.startswith("BU")
    load = float(FRAMES[typ]["load"]) if unit else float(ROWS[typ + rest]["load"])
    return Part(code=typ + rest, part_type=typ, size_no=rest, design=DESIGNS[typ], values=_values(typ, rest),
                material=TYPES[typ]["material"], load=load, page="1200" if unit else "1201")


def opening(part):
    """Radius of the circle the ball makes in the face it stands out of."""
    stand = part.values.get("stand", part.values.get("F1"))
    return math.sqrt(stand * (part.d - stand))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BCHG24", "BUHL200"]:
        print(parse(c))
