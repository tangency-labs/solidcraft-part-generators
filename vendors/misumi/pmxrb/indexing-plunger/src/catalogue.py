"""MISUMI indexing plungers of p.1770-1771: ordering-code parser and catalog dimensions.

Source (every number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1770 (PMXRB, PMXRM; PXVB, PXVBK,
SPXVB, SPXVBK) and p.1771 (PMXSR, PXSR; PMXPB, PMXPM; PXSP, PXSPL).
Every plunger lies along X with the pin fully out: the pin tip is x = 0, the body follows on +X. Levers point to +Y. On the plate mounted
types the knob faces +Z, so with the pin down and the knob toward the viewer +Y is on the left.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from runtime.table import num, read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
SWING = math.radians(15)        # printed 150 degrees of swing: the lever rests (180 - 150) / 2 above the horizontal


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items()} | {"key": r["key"]} for r in read_csv(DATA / (name + ".csv"))}


TYPES, LIMITS, FIGURE, CHOSEN = (_load(n) for n in ("types", "limits", "figure", "chosen"))
SIZES = {n: _load(n) for n in ("lever", "fine", "switch", "push")}
PINS, PLATE = _load("fine_pins"), _load("plate")
PLATE_DRAWING = {k: float(r["value"]) for k, r in _load("plate_drawing").items()}

NAMES = {
    "lever": "MISUMI PMXRB and PMXRM indexing plungers with lever",
    "fine": "MISUMI PXVB and SPXVB indexing plungers with lever, fine thread",
    "switch": "MISUMI PMXSR and PXSR indexing plungers with switch lever",
    "push": "MISUMI PMXPB and PMXPM push button indexing plungers",
    "plate": "MISUMI PXSP and PXSPL plate mounted indexing plungers",
}
ALONG = {        # the printed lengths of each figure along the pin axis (data column: figure key)
    "lever": ("l", "l1", "h", "l2", "s"), "fine": ("l", "l1", "h", "l2", "s"),
    "switch": ("l", "l1", "l2", "l3", "l4", "s"), "push": ("l", "l1", "l2", "l3", "l4", "s", "s1"),
}
ACROSS = {"switch": ("size", "d1", "b", "d"), "push": ("size", "d", "d1", "d2", "d3", "b")}
SCALED = {       # sizes the page draws but does not print, by direction
    "lever": (("nut_at",), ()), "fine": (("nut_at",), ()),
    "switch": (("thread_l", "nut_at", "stem_l", "yoke_top"), ("neck_d", "stem_d", "yoke_d")),
    "push": (("thread_l", "nut_at", "body_l", "button_h", "rim_h"), ("neck_d", "shaft_d")),
}
PLATE_SCALED = (
    (("collar_d", "catch_h", "shaft_d", "hub_d"), ("block_h", "hole_pitch", "knob_x", "hole_low", "knob_d", "stroke")),
    (("knob_t", "hub_end", "catch_l"), ("total_t", "block_t", "collar_t", "plate_t")),
)


def down(value):
    return math.floor(value * 10 + 1e-6) / 10


def scaled(figure, name, printed, columns):
    """`name` read from the figure against every printed length of the same direction: the smallest result, rounded down to 0.1 mm."""
    pt = lambda key: FIGURE[f"{figure}_{'m' if key == 'size' else key}"]["value"]
    return down(min(pt(name) / pt(c) * printed[c] for c in columns))


def _values(figure, size):
    v = dict(SIZES[figure][size])
    for names, columns in zip(SCALED[figure], (ALONG[figure], ACROSS.get(figure, ()))):
        v.update({n: scaled(figure, n, v, columns) for n in names})
    if figure in ("lever", "fine"):
        v["lever_w"] = CHOSEN[f"{figure}-{size}"]["lever_w"]
    return v


def _pin(figure, v):
    """The pin as drawn: the nominal B when the printed limits hold it, else the middle of the limits."""
    low, high = v["b"] + LIMITS[figure]["b_lower"], v["b"] + LIMITS[figure]["b_upper"]
    v["pin_low"], v["pin_high"] = low, high
    v["pin_d"] = float(v["b"]) if low <= v["b"] <= high else round((low + high) / 2, 6)
    return v


def _rows():
    out = {n: {} for n in NAMES}
    for size in SIZES["lever"]:
        out["lever"][size] = _pin("lever", _values("lever", size)) | {"thread_no": int(size)}
    for key, pin in PINS.items():
        for nut in (0, 1):
            v = _values("fine", str(pin["size"])) | {"b": pin["b"], "mass": pin["mass"], "nut": nut, "thread_no": pin["size"]}
            out["fine"][key + ("-K" if nut else "")] = _pin("fine", v)
    for fine in (0, 1):
        for size in SIZES["switch"]:
            out["switch"]["CF"[fine] + size] = _pin("switch", _values("switch", size)) | {"thread_no": int(size) + 100 * fine}
    for size in SIZES["push"]:
        out["push"][size] = _pin("push", _values("push", size)) | {"thread_no": int(size)}
    for key, row in PLATE.items():
        v = dict(PLATE_DRAWING) | {"b": row["b"], "plate_side": row["plate_side"], "load_min": row["load_min"], "load_max": row["load_max"]}
        for names, columns in PLATE_SCALED:
            v.update({n: scaled("plate", n, v, columns) for n in names})
        out["plate"][key] = _pin("plate", v)
    for rows in out.values():
        for key, v in rows.items():
            v["row_name"] = key
    return out


ROWS = _rows()
LEVER_ROWS, FINE_ROWS, SWITCH_ROWS, PUSH_ROWS, PLATE_ROWS = (list(ROWS[n].values()) for n in NAMES)


@dataclass
class Plunger:
    code: str
    part_type: str
    family: str
    row: str
    values: dict = field(default_factory=dict)
    source: str = "S1"

    @property
    def page(self):
        return "1770" if self.family in ("lever", "fine") else "1771"

    @property
    def nut(self):
        return bool(TYPES[self.part_type]["nut"])

    @property
    def bodies(self):
        return ("Main", "Nut") if self.nut else ("Main",)

    @property
    def designation(self):
        """The thread: coarse without its pitch, fine with it."""
        if self.family == "plate":
            return None
        fine = TYPES[self.part_type]["thread"] == "fine"
        return f"M{self.values['size']}" + ("x1.5" if fine else "")

    @property
    def overall(self):
        v = self.values
        if self.family in ("lever", "fine"):
            return v["s"] + v["l"]
        if self.family == "switch":
            return v["l"]
        return v["stroke"] + v["block_h"] if self.family == "plate" else v["s"] + v["l1"] + v["l3"]


_LONGEST = "|".join(sorted(TYPES, key=len, reverse=True))
CODE = re.compile(rf"^({_LONGEST})[ \-_/.]?([0-9]+)(?:-([0-9]+))?$")


def _strange(name, family="lever"):
    return ValueError(f"`{name}` is not a {NAMES[family]} ordering code")


def _join(items, last=", "):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + last + items[-1]


def _fine(typ, size, pin):
    name = typ + size
    pins = {}
    for row in PINS.values():
        pins.setdefault(str(row["size"]), []).append(str(row["b"]))
    where = "(2019 US catalog p.1770)"
    if pin is None:
        if size in pins:
            raise ValueError(f"{name}: the pin diameter B is missing {where}; did you mean {_join([f'{name}-{b}' for b in pins[size]], ' or ')}?")
        for m in pins:
            if size.startswith(m) and size[len(m):] in pins[m]:
                raise ValueError(f"{name}: did you mean {typ}{m}-{size[len(m):]}?")
        raise _strange(name, "fine")
    name += "-" + pin
    if size not in pins:
        text = f"{name}: M{size} is not offered for {typ} {where}; offered: {_join('M' + m for m in pins)}"
        raise ValueError(text + (f"; did you mean {typ}{pin}-{size}?" if size in pins.get(pin, ()) else ""))
    if pin not in pins[size]:
        other = [m for m in pins if pin in pins[m]]
        text = f"{name}: B {pin} is not offered for {typ}{size} {where}; offered: {_join(pins[size])}"
        raise ValueError(text + (f"; did you mean {typ}{other[0]}-{pin}?" if other else ""))
    row = f"{size}-{pin}" + ("-K" if TYPES[typ]["nut"] else "")
    return Plunger(name, typ, "fine", row, ROWS["fine"][row])


def parse(code: str, **opts) -> Plunger:
    if opts:
        raise ValueError("MISUMI indexing plungers have no order options")
    text = code.strip().upper()
    m = CODE.match(text)
    if not m:
        raise _strange(text)
    typ, size, pin = m.groups()
    family = TYPES[typ]["design"]
    if family == "fine":
        return _fine(typ, size, pin)
    if pin is not None:
        raise _strange(text, family)
    name = typ + size
    if family == "plate":
        b = str(PLATE[typ]["b"])
        if size != b:
            raise ValueError(f"{name}: B {size} is not offered for {typ} (2019 US catalog p.1771); offered: {b}; did you mean {typ}{b}?")
        return Plunger(name, typ, "plate", typ, ROWS["plate"][typ])
    page = "1770" if family == "lever" else "1771"
    if size not in SIZES[family]:
        offered = _join("M" + s for s in SIZES[family])
        raise ValueError(f"{name}: M{size} is not offered for {typ} (2019 US catalog p.{page}); offered: {offered}")
    row = ("F" if TYPES[typ]["thread"] == "fine" else "C") + size if family == "switch" else size
    return Plunger(name, typ, family, row, ROWS[family][row])


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["PMXRB10", "PXVBK16-8", "PXSR12", "PMXPB10", "PXSPL6"]:
        print(parse(c))
