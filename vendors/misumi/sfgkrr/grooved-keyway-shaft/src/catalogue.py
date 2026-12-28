"""Independent catalog parsing from data/, never parametric tables. Dimensions: sources.toml."""
from dataclasses import dataclass
from pathlib import Path
import re
from runtime.table import read_csv
DATA = Path(__file__).resolve().parent.parent / "data"
SIZES = {str(r["key"]): r for r in read_csv(DATA / "sizes.csv")}
GROOVE_ROWS = {r["key"]: r for r in read_csv(DATA / "grooves.csv")}
for key, row in SIZES.items():
    row.update({k:v for k,v in GROOVE_ROWS[key].items() if k not in ("key","source","page","status")})
TYPES = {r["key"]: r for r in read_csv(DATA / "types.csv")}
REFUSALS = {str(r["key"]): r["reason"] for r in read_csv(DATA / "refusals.csv")} if (DATA / "refusals.csv").exists() else {}
GROOVES = True
FIT = "g6"
NAME = "MISUMI SFGKRR g6 grooved keyway shafts"
DESIGN = "sfgkrr-shaft"
SHAPE = "Use L-KA<KA>-A<A>, with F<F>-S<S> before KA for grooved types."

def number(text, fractional=False):
    pattern = r"(?:0|[1-9][0-9]*)(?:\.[0-9])?" if fractional else r"(?:0|[1-9][0-9]*)"
    return float(text) if re.fullmatch(pattern, text) else None

def problem(typ, key, rest):
    r = SIZES.get(key)
    if key in REFUSALS: return REFUSALS[key]
    if r is None: return "D is not a printed size for this series."
    k = TYPES[typ]
    if int(k["accessories"]): return "Supplied retaining rings are printed but not modeled; use the type without A."
    if int(k["stainless"]) and ((FIT == "h9" and key == "6") or (FIT == "g6" and key in ("13", "16", "18", "22"))):
        return "This diameter is not offered in stainless steel for this series."
    p = rest.split("-")
    expected = 5 if GROOVES else 3
    if len(p) < expected: return SHAPE
    if len(p) > expected: return "Extra keyways and alterations are not modeled."
    labels = ["F", "S", "KA", "A"] if GROOVES else ["KA", "A"]
    if any(not v.startswith(label) for v,label in zip(p[1:],labels)): return SHAPE
    values = [number(p[0], True)] + [number(v[len(label):]) for v,label in zip(p[1:],labels)]
    if any(v is None for v in values): return "L takes 0.1 mm steps; keyway and groove positions and A take whole millimeters."
    L = values[0]
    if not float(r["l_min"]) <= L <= float(r["l_max"]): return "L is outside the printed range for this diameter."
    KA,A = values[-2:]
    if not float(r["b"]) <= A <= 100: return "A must be at least nominal b and at most 100 mm."
    F,S = values[1:3] if GROOVES else (0,0)
    if GROOVES and not (float(r["fs_min"]) <= F <= 150 and float(r["fs_min"]) <= S <= 150): return "F and S must lie between the printed minimum and 150 mm."
    if KA < F or KA+A > L-S: return "The keyway must lie within the printed axial limits."
    if KA <= max(F,0.5) or KA+A >= min(L-S,L-0.5): return "End-open keyways and keyways touching a groove or end bevel are not modeled."
    return ""

@dataclass
class Shaft:
    code: str
    part_type: str
    no: str
    rest: str
    row: dict
    L: float
    KA: float
    A: float
    F: float
    S: float
    D: float
    material: str
    surface: str
    design: str = DESIGN
    grooves: bool = GROOVES

def parse(code, **opts):
    text = code.strip().upper()
    match = re.fullmatch(r"([A-Z]+)([0-9]{1,2})-(.+)", text)
    accessory = bool(match and match[1].endswith("A") and match[1][:-1] in TYPES)
    if not match or (match[1] not in TYPES and not accessory):
        raise ValueError(f"`{text}` is not a {NAME} ordering code")
    typ,key,rest=match.groups(); key=str(int(key))
    if accessory: typ=typ[:-1]
    why = problem(typ,key,rest)
    if opts: why = "This series takes no separate order options."
    if why: raise ValueError(why)
    if accessory: raise ValueError("Supplied retaining rings are printed but not modeled; use " + typ + key + "-" + rest + ".")
    p=rest.split("-"); r=SIZES[key]; kind=TYPES[typ]
    F,S=(float(p[1][1:]),float(p[2][1:])) if GROOVES else (0.,0.)
    return Shaft(typ+key+"-"+rest,typ,key,rest,r,float(p[0]),float(p[-2][2:]),float(p[-1][1:]),F,S,float(r["D"]),kind["material"],kind["surface"])
