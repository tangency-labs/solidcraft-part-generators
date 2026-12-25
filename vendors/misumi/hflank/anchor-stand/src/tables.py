"""Reader tables, written from data/ (tools/tables)."""
from .catalogue import REFUSED, TYPES


def tables(design):
    columns = ["key", "shape", "material", "surface", "extrusion", "screws", "nuts"]
    return {"types.csv": [columns] + [[str(t[c]) for c in columns] for t in TYPES.values()],
            "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items()]}
