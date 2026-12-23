"""MISUMI cast pillow blocks and diamond flange units (PBT to PDRCP): ordering-code parser and catalog dimensions.

Source (every printed number is in data/*.csv, each row citing sources.toml): S1, MISUMI FA catalog 2019 US, p.1050 (PBT, PBR, PBRS, PBRSX,
HBT, HBR, HBRS, HBRSX) and p.1051 (PDR, PDB, PDRCP). Code: <type><D>. Public catalog pages only; no MISUMI CAD.
"""
from __future__ import annotations
import re
from pathlib import Path

from runtime.table import read_csv, num

DATA = Path(__file__).resolve().parent.parent / "data"
NAME = "MISUMI pillow block or diamond flange unit"
CITATION = ("source", "page", "status")


def _load(name):
    return {r["key"]: {k: num(v) for k, v in r.items() if k not in CITATION} for r in read_csv(DATA / name)}


TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
SIZES = {typ: r["d_list"].split("|") for typ, r in TYPES.items()}
PAGES = {typ: r["page"] for typ, r in TYPES.items()}
ELSEWHERE = {typ: dict(item.split(":") for item in r["elsewhere"].split("|") if ":" in item) for typ, r in TYPES.items()}
PILLOW, DIAMOND, SCREWS = _load("pillow.csv"), _load("diamond.csv"), _load("screws.csv")
PDR_PDB, PDRCP = _load("pdr-pdb.csv"), _load("pdrcp.csv")
# SolidCraft takes one separator between the type and D and ignores case.
CODE = re.compile(r"^(PBRSX|PBRS|PBR|PBT|HBRSX|HBRS|HBR|HBT|PDRCP|PDR|PDB)(?:[ \-_/.](?=[A-Z0-9._\-]))?([A-Z0-9._\-]{1,12})$", re.I)


def printed(typ, d):
    """The printed cells of one size, under the letter names the type uses. A column of two types ends in _<type> or _set, _ring, _sx."""
    if typ in ("PDR", "PDB"):
        row = {k: v for k, v in PDR_PDB[d].items() if not k.endswith(("_pdr", "_pdb"))}
        for name in ("tap_m", "thread_l") if typ == "PDR" else ("slot_l", "slot_w", "jis"):       # the other type's columns
            del row[name]
        end = "_" + typ.lower()
        row.update({k[:-4]: v for k, v in PDR_PDB[d].items() if k.endswith(end)})
        return row
    if typ == "PDRCP":
        return dict(PDRCP[d])
    row = dict(PILLOW[d] if typ.startswith("PB") else DIAMOND[d])
    kind = "_set" if typ.endswith("T") else "_ring"
    out = {k: v for k, v in row.items() if not k.endswith(("_set", "_ring", "_sx"))}
    out.update({k[:-len(kind)]: v for k, v in row.items() if k.endswith(kind)})
    if typ == "PBRSX":
        out.update({k[:-3]: v for k, v in row.items() if k.endswith("_sx")})
    out["m1"] = SCREWS[d]["m" + kind]
    return out


class Unit:
    """One size of one type: every printed cell of its row as an attribute (ring_b is B, height_h is H, and so on)."""

    def __init__(self, typ, d):
        self.__dict__.update(printed(typ, d))
        self.part_type, self.d = typ, int(d)
        self.code = f"{typ}{d}"
        self.page, self.material = PAGES[typ], TYPES[typ]["material"]
        self.design = TYPES[typ]["design"]
        self.eccentric = typ[:3] in ("PBR", "HBR")                 # one set screw and an eccentric ring; the others have two set screws
        self.screws = 1 if self.eccentric else 2
        self.jis = getattr(self, "jis", "")                         # the page gives the JIS number for PDR only
        kind = "ring" if self.eccentric else "set"
        self.figure = {"pbt-pillow": f"pillow-{kind}", "pbt-diamond": f"diamond-{kind}"}.get(self.design, typ)


def near(typ, value):
    sizes = SIZES[typ]
    low = [s for s in sizes if float(s) <= value][-1:]
    high = [s for s in sizes if float(s) >= value][:1]
    return " or ".join(dict.fromkeys(typ + s for s in low + high))


def problem(typ, d):
    """Why the catalog does not offer the code, or "" when it does. generator.rhai gives the same words."""
    sizes = SIZES[typ]
    if d in sizes:
        return ""
    page = f"(2019 US catalog p.{PAGES[typ]})"
    name = typ + d
    if d in ELSEWHERE[typ]:
        return f"{name}: D {d} is not printed for {typ} {page}; did you mean {ELSEWHERE[typ][d]}?"
    if re.fullmatch(r"[0-9]+(\.[0-9]+)?", d):
        return f"{name}: D {d} is not a listed size of {typ} {page}; listed: {', '.join(sizes)}; did you mean {near(typ, float(d))}?"
    start = re.match(r"[0-9]*", d)[0]
    if start in sizes:
        return f"{name}: no alteration or suffix is printed for {typ} {page}; did you mean {typ}{start}?"
    return f"`{name}` is not a {NAME} ordering code"


def parse(code: str, **opts) -> Unit:
    if opts:
        raise ValueError("MISUMI pillow blocks and diamond flange units have no order options")
    if not (m := CODE.match(code.strip())):
        raise ValueError(f"`{code.strip()}` is not a {NAME} ordering code")
    typ, d = m[1].upper(), m[2].upper()
    if message := problem(typ, d):
        raise ValueError(message)
    return Unit(typ, d)


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:] or ["PBR15", "HBT15", "PDR15", "PDRCP12"]:
        print(vars(parse(c)))
