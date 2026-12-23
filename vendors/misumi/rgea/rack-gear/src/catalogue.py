"""MISUMI rack gears (RGEA family of 2019 US p.1505, configurable RGEAL and LRGEA of p.1506): ordering-code parser and catalog values.

Every number is in data/*.csv with its source (sources.toml). Codes:
  p.1505  <type><module>-<nominal>-<N|A|ST|Z>[-MC<M>|-WMC<M>]
  p.1506  <type><module><N|HT|ST|Z>-<L>[-A<a>[-B<b>[-C<c>]]][-MC<M>|-WMC<M>]     (RGEAL, RGEABL, RGEASL, RGEAML)
          <type><module><N|HT|ST|Z>-<L>[-K<k>-B<b>][-MC<M>|-WMC<M>]              (LRGEA, LRGEAS)
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI rack gears"


def _load(name):
    return {r["key"]: r for r in read_csv(DATA / name)}


TYPES = _load("types.csv")
SECTIONS = _load("sections.csv")
STANDARD = _load("standard.csv")
CONFIGURABLE = _load("configurable.csv")
THREADS = _load("threads.csv")
ALTERATIONS = _load("alterations.csv")
DRAWING = {k: float(r["value"]) for k, r in _load("drawing.csv").items()}
MODULES = ["0.5", "0.8", "1.0", "1.5", "2.0", "2.5", "3.0"]
TAN20 = math.tan(math.radians(DRAWING["pressure_angle"]))
NUMBER = re.compile(r"^(?:0|[1-9][0-9]{0,4})$")
ALTERATION = re.compile(r"^(MC|WMC)([0-9]{1,2})$")
TYPE = re.compile(rf"^({'|'.join(sorted(TYPES, key=len, reverse=True))})(?:[ \-_/.](?=[A-Z0-9]))?([A-Z0-9][A-Z0-9.\-]*)$")


@dataclass
class Rack:
    code: str
    part_type: str
    form: str               # std, economy, position or count
    section: str
    module: float
    width: float
    height: float           # H, to the tooth tips
    pitch_height: float     # h, to the pitch line
    pitch: float            # P as printed
    length: float
    teeth: int | None       # printed number of effective teeth
    holes: str              # N, A or HT (bottom tapped), ST (side tapped), Z (side counterbored)
    positions: tuple        # x of each hole from the datum end
    thread: int             # M of the mounting holes, 0 when the type prints none
    d1: float
    d2: float
    z1: float
    alteration: str         # "", MC or WMC
    end_thread: int
    material: str
    surface: str
    page: str
    source: str

    def gaps(self):
        """Tooth gaps the model cuts: every one that starts before the far end face; the first is centered on the datum end."""
        pitch = math.pi * self.module
        half = pitch / 4 + self.module * TAN20
        return math.floor((self.length - 0.02 + half) / pitch) + 1


def _number(text):
    return int(text) if NUMBER.match(text) else None


def _listed(values):
    return ", ".join(values)


def parse(code: str, **opts) -> Rack:
    if opts:
        raise ValueError(f"{NAME} have no order options")
    text = code.strip().upper()
    if not (m := TYPE.match(text)):
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    typ, rest = m[1], m[2]
    name = typ + rest
    kind = TYPES[typ]
    page = f"(2019 US catalog p.{kind['page']})"
    fields = rest.split("-")
    head = fields[0]
    module = next((x for x in MODULES if head.startswith(x)), None)
    if module is None:
        if head[:1] in ("1", "2", "3") and not head[1:2] == "." and not head[1:2].isdigit():
            raise ValueError(f"{name}: the module is written {head[:1]}.0, as in {typ}{head[:1]}.0 {page}")
        raise ValueError(f"{name}: the module is not listed; listed: {_listed(MODULES)} {page}")
    table = STANDARD if kind["form"] in ("std", "economy") else CONFIGURABLE
    modules = list(dict.fromkeys(r["module"] for r in table.values() if r["type"] == typ))
    if module not in modules:
        raise ValueError(f"{name}: {typ} is not offered in module {module}; offered: {_listed(modules)} {page}")
    tail = head[len(module):]
    alteration, end_m = "", 0
    if len(fields) > 1 and (found := ALTERATION.match(fields[-1])):
        alteration, end_m = found[1], int(found[2])
        fields = fields[:-1]
    if table is STANDARD:
        spec = _standard(name, typ, module, tail, fields, page)
    else:
        spec = _configurable(name, typ, kind["form"], module, tail, fields, page)
    row, holes, length, positions = spec
    section = SECTIONS[row["section"]]
    thread = int(row["M"][1:]) if row["M"] else 0
    rack = Rack(code="", part_type=typ, form=kind["form"], section=row["section"], module=float(module), width=float(section["W"]),
                height=float(section["H"]), pitch_height=float(section["h"]), pitch=float(section["P"]), length=length,
                teeth=int(row["teeth"]) if row.get("teeth") else None, holes=holes, positions=tuple(positions), thread=thread,
                d1=float(row["d1"] or 0), d2=float(row["d2"] or 0), z1=float(row["Z1"] or 0), alteration=alteration,
                end_thread=end_m, material=kind["material"], surface=kind["surface"], page=str(kind["page"]), source=row["source"])
    if alteration:
        _altered(name, rack, module, page)
    _fits(name, rack, page)
    rack.code = typ + rest
    return rack


def _standard(name, typ, module, tail, fields, page):
    usage = f"{name}: write {typ}{module}-<nominal>-<N, A, ST or Z>, such as {typ}{module}-500-N {page}"
    if tail or len(fields) != 3:
        raise ValueError(usage)
    nominal, holes = fields[1], fields[2]
    row = STANDARD.get(f"{typ}{module}-{nominal}")
    if row is None:
        listed = [r["nominal"] for r in STANDARD.values() if r["type"] == typ and r["module"] == module]
        raise ValueError(f"{name}: nominal {nominal} is not listed for {typ}{module}; listed: {_listed(listed)} {page}")
    if holes == "HT":
        raise ValueError(f"{name}: bottom tapped holes are written A on this page, not HT {page}")
    offered = row["holes"].split("|")
    if holes not in offered:
        raise ValueError(f"{name}: hole machining {holes} is not offered for {typ}{module}-{nominal}; offered: {_listed(offered)} {page}")
    length = float(row["L"])
    positions = []
    if holes != "N":
        k, b = int(row["K"]), float(row["B"])
        first = (length - b * (k - 1)) / 2
        positions = [first + i * b for i in range(k)]
    return row, holes, length, positions


def _configurable(name, typ, form, module, tail, fields, page):
    row = CONFIGURABLE[typ + module]
    offered = row["holes"].split("|")
    if tail == "A":
        raise ValueError(f"{name}: bottom tapped holes are written HT on this page, not A {page}")
    if tail not in offered:
        raise ValueError(f"{name}: write the hole machining after the module, one of {_listed(offered)} for {typ}{module} {page}")
    if len(fields) < 2 or _number(fields[1]) is None:
        raise ValueError(f"{name}: write the length L in whole mm after {typ}{module}{tail} {page}")
    length = _number(fields[1])
    low, high = int(row["l_min"]), int(row["l_max"])
    if not low <= length <= high:
        more = "; the drawing heading says 980 or 1980 and the example uses 1800, so longer racks are left out" \
            if form == "count" and length > high else ""
        raise ValueError(f"{name}: L {length} mm is outside the printed range {low} to {high} mm{more} {page}")
    rest = fields[2:]
    if tail == "N":
        if rest:
            raise ValueError(f"{name}: with hole machining N the code ends at L {page}")
        return row, tail, float(length), []
    positions = _positions(name, typ, length, rest, page) if form == "position" else _count(name, row, length, rest, page)
    return row, tail, float(length), positions


def _positions(name, typ, length, rest, page):
    usage = f"{name}: write the hole positions as -A<a>, then -B<b> and -C<c> for a second and third hole {page}"
    if not 1 <= len(rest) <= 3:
        raise ValueError(usage)
    values = []
    for letter, field in zip("ABC", rest):
        value = _number(field[1:]) if field.startswith(letter) else None
        if value is None:
            raise ValueError(usage)
        low, high = int(DRAWING["pos_min"]), int(DRAWING["pos_max"])
        if not low <= value <= high:
            raise ValueError(f"{name}: {letter} {value} mm is outside the printed range {low} to {high} mm {page}")
        values.append(value)
    margin = int(DRAWING["pos_margin"])
    if sum(values) > length - margin:
        raise ValueError(f"{name}: the positions add to {sum(values)} mm; the page requires at most L less {margin} mm {page}")
    return [float(sum(values[:i + 1])) for i in range(len(values))]


def _count(name, row, length, rest, page):
    usage = f"{name}: write the number of holes and their pitch as -K<k>-B<b> {page}"
    if len(rest) != 2 or not rest[0].startswith("K") or not rest[1].startswith("B"):
        raise ValueError(usage)
    k, b = _number(rest[0][1:]), _number(rest[1][1:])
    if k is None or b is None:
        raise ValueError(usage)
    low, high = int(row["k_min"]), int(row["k_max"])
    if not low <= k <= high:
        raise ValueError(f"{name}: K {k} is outside the printed range {low} to {high} holes {page}")
    low, high = int(DRAWING["b_min"]), int(DRAWING["b_max"])
    if not low <= b <= high:
        raise ValueError(f"{name}: B {b} mm is outside the printed range {low} to {high} mm {page}")
    least = int(DRAWING["f_min"])
    if length - b * (k - 1) < 2 * least:
        raise ValueError(f"{name}: F = (L - B x (K - 1)) / 2 must be at least {least} mm {page}")
    first = (length - b * (k - 1)) / 2
    return [first + i * b for i in range(k)]


def _altered(name, rack, module, page):
    row = ALTERATIONS.get(f"{rack.alteration}-{module}")
    if row is None:
        raise ValueError(f"{name}: {rack.alteration} is printed for module 1.0 to 3.0 only {page}")
    sizes = row["M"].split("|")
    if str(rack.end_thread) not in sizes:
        raise ValueError(f"{name}: {rack.alteration} takes M {_listed(sizes)} for module {module} {page}")
    if rack.part_type in ("RGEAS", "RGEASL") and module == "1.0" and rack.end_thread == 4:
        raise ValueError(f"{name}: M4 is not available for module 1.0 in 304 stainless steel {page}")
    clear = int(DRAWING["end_clear"])
    if rack.positions:
        if rack.form == "position":
            if rack.positions[0] < clear:
                raise ValueError(f"{name}: with {rack.alteration} the page requires A of at least {clear} mm {page}")
            if rack.alteration == "WMC" and rack.length - rack.positions[-1] < clear:
                raise ValueError(f"{name}: with WMC the page requires L - A - B - C of at least {clear} mm {page}")
        elif rack.positions[0] < clear:
            raise ValueError(f"{name}: with {rack.alteration} the page requires F of at least {clear} mm {page}")
    if rack.alteration == "WMC" and rack.length < 2 * DRAWING["end_factor"] * rack.end_thread + 1:
        raise ValueError(f"{name}: the two end taps would meet; our own limit, not the catalog's: that part is not modeled {page}")


def _fits(name, rack, page):
    """Our own limit: the page's ranges allow positions where a hole would leave the bar or run into the next one."""
    if not rack.positions:
        return
    radius = (rack.d2 if rack.holes == "Z" else rack.thread) / 2
    edges = [rack.positions[0], rack.length - rack.positions[-1]]
    steps = [b - a for a, b in zip(rack.positions, rack.positions[1:])]
    if min(edges) < radius + 0.1 or steps and min(steps) < 2 * radius + 0.1:
        raise ValueError(f"{name}: a hole would open an end face or run into the next hole; our own limit, not the catalog's: that part is not modeled {page}")


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["RGEA1.0-500-A", "RGEAL2.0Z-300-A50-B100-C100-MC4"]:
        print(parse(c))
