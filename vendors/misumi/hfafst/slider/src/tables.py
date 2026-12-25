"""Reader tables, written from data/ (tools/tables). The refused part numbers are read by the design with the T-shaped head."""
from .catalogue import REFUSED, TYPES


def tables(design):
    name = design.removeprefix("hfafst-")
    if name not in ("key", "tee"):
        raise ValueError(design)
    columns = ["key", "shape", "material", "extrusion", "screws"]
    return {"types.csv": [columns] + [[str(t[c]) for c in columns] for t in TYPES.values() if t["design"] == name],
            "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items() if r["design"] == name]}
