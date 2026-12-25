"""MISUMI indexing plungers with knob, p.1764 to p.1767: ordering-code parser and catalog dimensions.

Sources (every number is in data/*.csv, each row citing sources.toml): MISUMI FA catalog 2019 US, S1 p.1764 (PXA, PXK, SXPA, SXPK, PXYA, PXYK,
SXYK; PMXA, PMXK, PMXYA, PMXYK) and p.1765 (FPXA, FPXK, FPXY, FPXR; the PXT types), S2 p.1766 (the PXS and PXR types) and p.1767 (PMXSB, PMXSM,
PMXYSB, PMXYSM; PXAL, PXKL, SXPAL, SXPKL).
Every plunger lies along X with the pin fully out: the pin tip is x = 0, the body follows on +X and the knob ends at x = L. Two flats of each
hexagon face +Z and -Z. The flange of the FPX types has its long side along Y.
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


@dataclass(frozen=True)
class Family:
    name: str               # the design's name, as the code reader's messages print it
    page: str
    source: str
    nut: str | None         # the letter of the lock nut's thickness (its column), None when the family has no lock nut
    along: tuple            # printed lengths along the pin axis that both views show
    across: tuple = ()      # printed diameters and widths of the view without lock nut
    scaled: tuple = ()      # sizes the page draws but does not print: (name, "along" or "across")
    tail: str = ""          # the letter a size may end in
    mark: str = "M"         # put before a size in the messages
    fine: bool = True       # the pitch is part of the thread's designation


FAMILIES = {
    "fine": Family("MISUMI PXA, PXK, PXYA, PXYK, SXPA, SXPK and SXYK indexing plungers, fine thread", "1764", "S1", "l4", ("l", "l1", "l2", "l3", "s"),
                   ("d", "d1", "size", "b"), (("rim_h", "along"), ("stem_d", "across"))),
    "coarse": Family("MISUMI PMXA, PMXK, PMXYA and PMXYK indexing plungers, coarse thread", "1764", "S1", "l4", ("l", "l1", "l2", "l3", "s"),
                     ("d", "d1", "size", "b"), (("rim_h", "along"), ("stem_d", "across")), "M", "", False),
    "flanged": Family("MISUMI FPXA, FPXK, FPXY and FPXR flanged indexing plungers", "1765", "S1", "l4", ("l", "l1", "l2", "l3", "s", "flange_t"),
                      ("d", "d1", "size", "b", "w"), (("rim_h", "along"), ("flange_at", "along"), ("stem_d", "across")), "L"),
    "tapped": Family("MISUMI PXT indexing plungers with tapped nose", "1765", "S1", "l4", ("l", "l1", "l2", "l3", "s"),
                     ("d", "d1", "size", "b"), (("rim_h", "along"), ("tap_l", "along"), ("stem_d", "across"), ("neck_d", "across"))),
    "short_aluminum": Family("MISUMI short indexing plungers with aluminum knob, PXSAN to PXRKS", "1766", "S2", "l3", ("l", "l1", "l2", "s"),
                             ("d", "d1", "size", "b"), (("rim_h", "along"), ("thread_l", "along"), ("stem_d", "across"), ("neck_d", "across"))),
    "short_plastic": Family("MISUMI short indexing plungers with plastic knob, PXSA, PXSK, PXRA and PXRK", "1766", "S2", "l3", ("l", "l1", "l2", "s"),
                            ("d", "d1", "size", "b"), (("rim_h", "along"), ("thread_l", "along"), ("stem_d", "across"), ("neck_d", "across"))),
    "compact": Family("MISUMI PMXSB, PMXSM, PMXYSB and PMXYSM compact indexing plungers", "1767", "S2", None, ("l", "l1", "s"),
                      (), (("rim_h", "along"), ("thread_l", "along")), "", "M", False),
    "long": Family("MISUMI PXAL, PXKL, SXPAL and SXPKL long indexing plungers", "1767", "S2", "l4", ("l", "l1", "l2", "l3", "s"),
                   ("d", "d1", "size", "b"), (("rim_h", "along"), ("stem_d", "across"), ("neck_d", "across")), "L"),
}
TYPES, LIMITS, FIGURE, CHOSEN, FLANGE = (_load(n) for n in ("types", "limits", "figure", "chosen", "flange"))
SIZES = {n: _load(n) for n in FAMILIES}
NOT_PRINTED = ("SXYA",)         # the page prints a dash in its place


def down(value):
    return math.floor(value * 10 + 1e-6) / 10


def scaled(view, name, printed, columns, drawn={}):
    """`name` read from the view against every printed length of the same direction: the smallest result, rounded down to 0.1 mm."""
    point = lambda key: FIGURE[f"{view}_{key}"]["value"]
    return down(min(point(name) / drawn.get(c, point(c)) * printed[c] for c in columns))


def _limits(family, b):
    return LIMITS[f"coarse-{b}" if family == "coarse" else family]


def _values(family, key):
    """One printed size row of the return type, with the sizes scaled from the drawing and the pin diameter as drawn."""
    f, v = FAMILIES[family], dict(SIZES[family][key])
    if family == "flanged":
        v.update({n: FLANGE[n]["value"] for n in ("flange_t", "corner_c")})
    for name, direction in f.scaled:
        v[name] = scaled(family + "_a", name, v, getattr(f, direction))
    if f.nut:
        v["nut_t"] = v[f.nut]
        v["nut_at"] = scaled(family + "_k", "nut_at", v, f.along + (f.nut,))
    if "thread_l" not in v:
        v["thread_l"] = v["l3"]                 # printed: body face to the end of the thread
    if family == "tapped":
        v["tap_d"] = CHOSEN[f"tap_{v['m1']}"]["value"]
    limits = _limits(family, v["b"])
    v["pin_low"], v["pin_high"] = v["b"] + limits["b_lower"], v["b"] + limits["b_upper"]
    v["pin_d"] = float(v["b"]) if limits["b_upper"] == 0 else round((v["pin_low"] + v["pin_high"]) / 2, 6)
    return v


def _rescale(family, v):
    """The rest position types have an S of their own, and the coarse ones an L5 in place of L2: the sizes along the axis follow the smallest scale."""
    f, own = FAMILIES[family], ("s", "l5") if family == "coarse" else ("s",)
    drawn = {"s": FIGURE["fine_rest_s"]["value"]} if family == "fine" else {}         # this drawing prints an S line of its own
    for name, view in [(n, "_a") for n, direction in f.scaled if direction == "along"] + ([("nut_at", "_k")] if f.nut else []):
        v[name] = min(v[name], scaled(family + view, name, v, own, drawn if view == "_a" else {}))


def _rows(family):
    """The configuration rows: every size, as return or rest position type (-Y) where the table tells them apart, without or with lock nut (-K)."""
    out, f = {}, FAMILIES[family]
    for key in SIZES[family]:
        base = _values(family, key)
        for rest in (0, 1) if "l_rest" in base else (0,):
            for nut in (0, 1) if f.nut else (0,):
                v = dict(base, nut=nut, rest=rest)
                if rest:
                    v["l"] = v["l_rest"]
                    v["s"] = v.get("s_rest", v["s"])
                    _rescale(family, v)
                if family != "compact":
                    v["hex_t"] = v["l5"] if rest and family == "coarse" else v["l2"]
                if family == "flanged" and nut:
                    v["flange_at"] = round(v["nut_at"] + v["nut_t"], 6)        # drawn on the face of the lock nut
                v["row_name"] = key + ("-Y" if rest else "") + ("-K" if nut else "")
                out[v["row_name"]] = v
    return out


ROWS = {n: _rows(n) for n in FAMILIES}
FINE_ROWS, COARSE_ROWS, FLANGED_ROWS, TAPPED_ROWS, SHORT_ALUMINUM_ROWS, SHORT_PLASTIC_ROWS, COMPACT_ROWS, LONG_ROWS = (
    list(ROWS[n].values()) for n in FAMILIES)


@dataclass
class Plunger:
    code: str
    part_type: str
    family: str
    row: str
    values: dict = field(default_factory=dict)

    @property
    def source(self):
        return FAMILIES[self.family].source

    @property
    def page(self):
        return FAMILIES[self.family].page

    @property
    def nut(self):
        return bool(self.values["nut"])

    @property
    def bodies(self):
        return ("Main",) + (("Nut",) if self.nut else ()) + (("Flange",) if self.family == "flanged" else ())

    @property
    def designation(self):
        """The thread M: coarse without its pitch, fine with it."""
        return f"M{self.values['size']}" + (f"x{self.values['pitch']:g}" if FAMILIES[self.family].fine else "")

    @property
    def nose(self):
        """The tapped hole M1 in the pin tip."""
        return f"M{self.values['m1']}" if self.family == "tapped" else None

    @property
    def overall(self):
        return self.values["l"]


_LONGEST = "|".join(sorted([*TYPES, *NOT_PRINTED], key=len, reverse=True))
CODE = re.compile(rf"^({_LONGEST})[ \-_/.]?([0-9]+[LM]?)(?:-([0-9]+))?$")


def _strange(name, family="fine"):
    return ValueError(f"`{name}` is not a {FAMILIES[family].name} ordering code")


def _join(items, last=", "):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + last + items[-1]


def _offered(name, typ, size, family, sizes):
    f = FAMILIES[family]
    return f"{name}: {f.mark}{size} is not offered for {typ} (2019 US catalog p.{f.page}); offered: {_join(f.mark + s for s in sizes)}"


def _plunger(name, typ, family, key):
    t = TYPES[typ]
    row = key + ("-Y" if t["rest"] and key + "-Y" in ROWS[family] else "") + ("-K" if t["nut"] else "")
    return Plunger(name, typ, family, row, ROWS[family][row])


def _tapped(typ, size, stroke):
    name = typ + size
    strokes = {}
    for row in SIZES["tapped"].values():
        strokes.setdefault(str(row["size"]), []).append(str(row["s"]))
    where = "(2019 US catalog p.1765)"
    if stroke is None:
        if size in strokes:
            raise ValueError(f"{name}: the stroke S is missing {where}; did you mean {_join([f'{name}-{s}' for s in strokes[size]], ' or ')}?")
        for m in strokes:
            if size.startswith(m) and size[len(m):] in strokes[m]:
                raise ValueError(f"{name}: did you mean {typ}{m}-{size[len(m):]}?")
        raise _strange(name, "tapped")
    name += "-" + stroke
    if size not in strokes:
        raise ValueError(_offered(name, typ, size, "tapped", strokes))
    if stroke not in strokes[size]:
        text = f"{name}: S {stroke} is not offered for {typ}{size} {where}; offered: {_join(strokes[size])}"
        other = [m for m in strokes if stroke in strokes[m]]
        raise ValueError(text + (f"; did you mean {typ}{other[0]}-{stroke}?" if other else ""))
    return _plunger(name, typ, "tapped", f"{size}-{stroke}")


def parse(code: str, **opts) -> Plunger:
    if opts:
        raise ValueError("MISUMI indexing plungers have no order options")
    text = code.strip().upper()
    m = CODE.match(text)
    if not m:
        raise _strange(text)
    typ, size, stroke = m.groups()
    name = typ + size
    if typ in NOT_PRINTED:
        if stroke is not None or not size.isdigit():
            raise _strange(text)
        raise ValueError(f"{name}: {typ} is not offered (2019 US catalog p.1764 prints a dash in its place); the stainless steel rest position type is SXYK, with lock nut")
    family = TYPES[typ]["design"]
    f = FAMILIES[family]
    if size[-1] in "LM" and size[-1] != f.tail or stroke is not None and family != "tapped":
        raise _strange(text, family)
    if family == "tapped":
        return _tapped(typ, size, stroke)
    if size not in SIZES[family]:
        near = f"; did you mean {name}{f.tail}?" if size + f.tail in SIZES[family] else ""
        raise ValueError(_offered(name, typ, size, family, SIZES[family]) + near)
    return _plunger(name, typ, family, size)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["PXA10", "PMXYK10M", "FPXR8L", "PXTAB10-5", "PXRKN12", "PXSK16", "PMXSB10", "SXPKL16L"]:
        print(parse(c))
