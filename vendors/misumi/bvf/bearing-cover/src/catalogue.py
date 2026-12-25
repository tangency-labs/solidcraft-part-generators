"""MISUMI bearing cover plates, p.1058 and p.1059: ordering-code parser and catalog dimensions.

Every number is in data/*.csv, each row citing sources.toml (S1, MISUMI FA catalog 2019 US). p.1058: BVFCC types (standard) and BVFPC types (with
seal). p.1059: flat BVFCM, BVFCS (round flange), BVFS, BVFSM (square flange); with pilot BVICM, BVICA (round), BVIS, BVISM, BVISA (square); with
the alterations FC (blind hole), MXC (six mounting holes) and NC (mounting holes without counterbore).
Every cover lies along X: the outer face, with the counterbores of the mounting screws, is x = 0; the face toward the bearing is x = T, and a
pilot stands on it toward +X.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} | {"key": r["key"]} for r in read_csv(DATA / (name + ".csv"))}


TYPES, COVER, PLATE, DRAWING = (_load(n) for n in ("types", "cover", "plate", "drawing"))
DRAWN = {k: r["value"] for k, r in DRAWING.items()}
FAMILIES = {
    "standard": "MISUMI BVFCC, BVFCCM and BVFCCS standard bearing covers",
    "sealed": "MISUMI BVFPC, BVFPCM and BVFPCS bearing covers with seal",
    "flat_round": "MISUMI BVFCM and BVFCS flat bearing cover plates with round flange",
    "flat_square": "MISUMI BVFS and BVFSM flat bearing cover plates with square flange",
    "pilot_round": "MISUMI BVICM and BVICA bearing cover plates with pilot and round flange",
    "pilot_square": "MISUMI BVIS, BVISM and BVISA bearing cover plates with pilot and square flange",
}
COVERS = ("standard", "sealed")         # the types of p.1058, which take no alterations


def sizes(family):
    return COVER if family in COVERS else PLATE


def fc_values(row):
    """The depths FC printed for a size of p.1059: 3 <= FC <= T-1 in 1 mm steps."""
    return [str(n) for n in range(DRAWN["fc_min"], row["flange_t"] - DRAWN["fc_rest"] + 1)]


def _rows(family):
    out = {}
    for key, printed in sizes(family).items():
        v = dict(printed, row_name=key)
        if family in COVERS:
            v.update({n: DRAWN[n] for n in ("web_t", "recess_t", "groove_t", "gasket_t")}, pilot_h=DRAWN["cover_pilot_h"])
        else:
            low, high = int(key) + DRAWN["v_lower"], int(key) + DRAWN["v_upper"]
            v.update(v=int(key), bore_low=low, bore_high=high, bore_d=round((low + high) / 2, 6), chamfer_c=DRAWN["chamfer_c"], corner_r=DRAWN["corner_r"],
                     cbore_t=v["hole_d"])           # printed h (=d)
        out[key] = v
    return out


ROWS = {n: _rows(n) for n in FAMILIES}
STANDARD_ROWS, SEALED_ROWS, FLAT_ROUND_ROWS, FLAT_SQUARE_ROWS, PILOT_ROUND_ROWS, PILOT_SQUARE_ROWS = (list(ROWS[n].values()) for n in FAMILIES)


@dataclass
class Cover:
    code: str
    part_type: str
    family: str
    row: str
    fc: int = 0                 # depth of the blind hole, 0 for the through hole
    holes: int = 4
    plain: bool = False         # NC: mounting holes without counterbore
    values: dict = field(default_factory=dict)
    source: str = "S1"

    @property
    def page(self):
        return "1058" if self.family in COVERS else "1059"

    @property
    def square(self):
        return self.family in ("flat_square", "pilot_square")

    @property
    def pilot(self):
        return self.family not in ("flat_round", "flat_square")

    @property
    def bodies(self):
        return ("Main", "Gasket") if self.family == "sealed" else ("Main",)

    @property
    def overall(self):
        """Outer face to the end toward the bearing."""
        return self.values["flange_t"] + (self.values["pilot_h"] if self.pilot else 0)

    @property
    def hole_places(self):
        """(y, z) of the mounting holes: on the center lines on p.1058, on the diagonals on p.1059, six with two of them on the Z axis (MXC)."""
        first, step = (0, 90) if self.family in COVERS else (30, 60) if self.holes == 6 else (45, 90)
        r = self.values["pitch_d"] / 2
        return [(r * math.cos(math.radians(first + k * step)), r * math.sin(math.radians(first + k * step))) for k in range(self.holes)]


_TYPES = "|".join(sorted(TYPES, key=len, reverse=True))
CODE = re.compile(rf"^({_TYPES})[ \-_/.]?([0-9]{{1,3}})(?:-FC([0-9]{{1,2}}))?(-MXC)?(-NC)?$")
LOOSE = re.compile(rf"^({_TYPES})[ \-_/.]?([A-Z0-9-]{{1,24}})$")
WORD = re.compile(r"FC[0-9]{1,2}|MXC|NC")


def _name(typ, size, fc, six, plain):
    return typ + size + (f"-FC{fc}" if fc else "") + ("-MXC" if six else "") + ("-NC" if plain else "")


def _problem(typ, size, fc, six, plain):
    """Why the page does not offer the code; "" when it does."""
    t = TYPES[typ]
    covers = t["design"] in COVERS
    where, name, table = f"(2019 US catalog p.{'1058' if covers else '1059'})", _name(typ, size, fc, six, plain), sizes(t["design"])
    if size not in table:
        return f"{name}: {'No.' if covers else 'V'} {size} is not offered {where}; offered: {', '.join(table)}"
    if covers and (fc or six or plain):
        return f"{name}: the alterations FC, MXC and NC are printed for the types of p.1059 only (2019 US catalog)"
    if fc and fc not in fc_values(table[size]):
        return f"{name}: FC {fc} is not offered for V {size} {where}: 3 to T-1 in 1 mm steps; offered: {', '.join(fc_values(table[size]))}"
    if six and t["square"]:
        near = f"; did you mean {_name(t['round_type'], size, fc, six, plain)}?" if t["round_type"] else ""
        return f"{name}: MXC is printed for the round flange types only {where}{near}"
    return ""


def _loose(typ, rest):
    """A code that is not written as the page prints it: hyphens left out, alterations in another order. Always refused, with the code it stands for."""
    strange = ValueError(f"`{typ}{rest}` is not a {FAMILIES[TYPES[typ]['design']]} ordering code")
    text = rest.replace("-", "")
    size = re.match(r"[0-9]*", text).group()
    words, at = [], len(size)
    while at < len(text):
        m = WORD.match(text, at)
        if not m:
            raise strange
        words.append(m.group())
        at = m.end()
    kinds = [w[:2] if w.startswith("FC") else w for w in words]
    if not 1 <= len(size) <= 3 or len(set(kinds)) != len(kinds):
        raise strange
    parts = size, next((w[2:] for w in words if w.startswith("FC")), ""), "MXC" in words, "NC" in words
    raise ValueError(_problem(typ, *parts) or f"{typ}{rest}: did you mean {_name(typ, *parts)}?")


def parse(code: str, **opts) -> Cover:
    if opts:
        raise ValueError("MISUMI bearing cover plates have no order options")
    text = code.strip().upper()
    m = CODE.match(text)
    if not m:
        loose = LOOSE.match(text)
        if loose:
            _loose(*loose.groups())
        raise ValueError(f"`{text}` is not a {FAMILIES['standard']} ordering code")
    typ, size, fc, six, plain = m.group(1), m.group(2), m.group(3) or "", bool(m.group(4)), bool(m.group(5))
    wrong = _problem(typ, size, fc, six, plain)
    if wrong:
        raise ValueError(wrong)
    family = TYPES[typ]["design"]
    return Cover(_name(typ, size, fc, six, plain), typ, family, size, int(fc or 0), 6 if six else 4, plain, dict(ROWS[family][size]))


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["BVFCC10", "BVFPC20", "BVFS10", "BVFCM10-FC3-NC", "BVICA64-MXC"]:
        print(parse(c))
