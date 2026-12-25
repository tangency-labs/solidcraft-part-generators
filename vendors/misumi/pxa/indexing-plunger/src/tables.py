"""Reader tables of the designs, written from data/ (tools/tables): the types, the offered sizes and the loads each code reader looks up."""
from .catalogue import SIZES, TYPES

DESIGNS = {"pxa-" + n.replace("_", "-"): n for n in SIZES}


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    family = DESIGNS[design]
    out = {"types.csv": [["key", "rest", "nut", "material", "surface", "loads"]]}
    for t in TYPES.values():
        if t["design"] == family:
            loads = "sx_load" if family == "fine" and t["key"].startswith("SX") else "load"
            out["types.csv"].append([t["key"], str(t["rest"]), str(t["nut"]), t["material"], t["surface"], loads])
    rows = SIZES[family]
    columns = ["load_min", "load_max"] + (["sx_load_min", "sx_load_max"] if family == "fine" else [])
    out["sizes.csv"] = [["key"] + columns] + [[k] + [f"{r[c]:g}" for c in columns] for k, r in rows.items()]
    if family == "tapped":
        strokes = {}
        for r in rows.values():
            strokes.setdefault(str(r["size"]), []).append(str(r["s"]))
        out["strokes.csv"] = [["key", "items"]] + [[m, "|".join(s)] for m, s in strokes.items()]
        out["lists.csv"] = [["key", "items"], ["sizes", "|".join(strokes)]]
    else:
        out["lists.csv"] = [["key", "items"], ["sizes", "|".join(rows)]]
    return out
