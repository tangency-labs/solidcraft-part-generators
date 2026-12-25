"""Reader tables, written from data/ (tools/tables). Each design gets the types it reads."""
from .catalogue import HOLDERS, REFUSED, TYPES


def tables(design):
    name = design.removeprefix("lcsa-")
    if name not in ("cross", "along"):
        raise ValueError(design)
    columns = ["key", "shape", "extrusion", "posts", "material", "surface"]
    return {"types.csv": [columns] + [[str(t[c]) for c in columns] for t in TYPES.values() if t["design"] == name],
            "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items() if r["design"] == name],
            "screws.csv": [["key", "screw"]] + [[k, h["screw"]] for k, h in HOLDERS.items() if TYPES[h["type"]]["design"] == name]}
