"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import HOLES, THICKNESSES, TYPES, X_PITCH, Y_PITCH

COLUMNS = {"types.csv": (TYPES, ("places", "B_min", "B_max", "B_clear", "screws_5", "screws_10", "reason", "material", "page")),
           "x_pitch.csv": (X_PITCH, ("A_min", "A_max", "X")), "y_pitch.csv": (Y_PITCH, ("B_min", "B_max", "Y")),
           "holes.csv": (HOLES, ("head", "d", "d1", "h"))}


def tables(design):
    if design != "grpz-slide-plate":
        raise ValueError(design)
    return {
        **{name: [["key", *columns]] + [[k, *(r[c] for c in columns)] for k, r in rows.items()] for name, (rows, columns) in COLUMNS.items()},
        "lists.csv": [["key", "items"], ["T", THICKNESSES]],
    }
