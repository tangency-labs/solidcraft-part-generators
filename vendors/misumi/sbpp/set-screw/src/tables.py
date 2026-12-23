"""Reader tables of the designs, written from data/ (tools/tables): the types, the listed lengths per size and the pad rows."""
from .catalogue import CAP, PADS, SET, TYPES


def tables(design):
    family = {"set-screw": "set", "cap-set-screw": "cap", "crush-pad": "pad"}.get(design)
    if family is None:
        raise ValueError(design)
    columns = ["key", "name", "material", "surface", "pad", "paren", "sizes", "package_qty", "page"]
    out = {"types.csv": [columns] + [[t[c] for c in columns] for t in TYPES.values() if t["family"] == family]}
    if family == "set":
        out["set.csv"] = [["key", "lengths", "paren_lengths"]] + [[k, r["lengths"], r["paren_lengths"]] for k, r in SET.items()]
    elif family == "cap":
        out["cap.csv"] = [["key", "lengths"]] + [[k, r["lengths"]] for k, r in CAP.items()]
    else:
        out["pads.csv"] = [["key", "page"]] + [[k, r["page"]] for k, r in PADS.items()]
    return out
