"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import DRAWING, HOLES, RANGES, SIZES, TYPES, shown

COLUMNS = {
    "types.csv": (TYPES, ("group", "A", "material", "surface", "hardness", "page")),
    "sizes.csv": (SIZES, ("T", "S", "W", "Y", "d1", "d2", "h")),
    "ranges.csv": (RANGES, ("holes", *(f"{letter}_{end}" for letter in "A" + HOLES for end in ("min", "max")))),
}


def tables(design):
    if design != "grrf-l-gib":
        raise ValueError(design)
    return {
        **{name: [["key", *columns]] + [[k, *(r[c] for c in columns)] for k, r in rows.items()] for name, (rows, columns) in COLUMNS.items()},
        "drawing.csv": [["key", "value"]] + [[k, shown(v)] for k, v in DRAWING.items()],
        "lists.csv": [["key", "items"], ["B", "|".join(SIZES)], ["holes", "|".join(HOLES)]],
    }
