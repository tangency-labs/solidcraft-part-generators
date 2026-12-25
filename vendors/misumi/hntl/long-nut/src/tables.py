"""Reader tables, written from data/ (tools/tables)."""
from .catalogue import LIMITS, REFUSED, TYPES


def tables(design):
    if design != "hntl-nut":
        raise ValueError(design)
    columns = ["key", "form", "section", "insertion", "material", "surface", "l_min", "l_max", "order", "example", "page"]
    return {
        "types.csv": [columns] + [[str(t[c]) for c in columns] for t in TYPES.values()],
        "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items()],
        "limits.csv": [["key", "value"]] + [[k, str(v)] for k, v in LIMITS.items()],
    }
