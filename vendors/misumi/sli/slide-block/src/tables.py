"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import ALTERATIONS, DRAWING, LIMITS, RANGES, TYPES, shown

COLUMNS = {"types.csv": (TYPES, ("material", "surface", "page")), "ranges.csv": (RANGES, ("min", "max")), "limits.csv": (LIMITS, ("b",)),
           "alterations.csv": (ALTERATIONS, ("fields", "form", "text", "refused"))}


def tables(design):
    if design != "sli-slide-block":
        raise ValueError(design)
    return {
        **{name: [["key", *columns]] + [[k, *(r[c] for c in columns)] for k, r in rows.items()] for name, (rows, columns) in COLUMNS.items()},
        "drawing.csv": [["key", "value"]] + [[k, shown(v)] for k, v in DRAWING.items()],
        "lists.csv": [["key", "items"], ["M", "|".join(LIMITS)], ["alterations", "|".join(ALTERATIONS)]],
    }
