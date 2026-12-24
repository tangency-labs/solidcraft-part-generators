"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import DRAWING, HOLES, THICK, TYPES, shown

COLUMNS = {"types.csv": (TYPES, ("columns", "rows", "X_min", "X_max", "Y_min", "Y_max", "material", "page")),
           "thick.csv": (THICK, ("A_min", "A_max", "B_min", "B_max", "screws")), "holes.csv": (HOLES, ("d", "d1", "h"))}


def tables(design):
    if design != "grfz-slide-plate":
        raise ValueError(design)
    return {
        **{name: [["key", *columns]] + [[k, *(r[c] for c in columns)] for k, r in rows.items()] for name, (rows, columns) in COLUMNS.items()},
        "drawing.csv": [["key", "value"]] + [[k, shown(v)] for k, v in DRAWING.items()],
        "lists.csv": [["key", "items"], ["T", "|".join(THICK)]],
    }
