"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import HOLES, LAYOUT, LENGTHS, TYPES

LAYOUT_COLUMNS = ("holes", "columns", "X", "l1", "Y", "l2")
TYPE_COLUMNS = ("thick", "head", "W", "L", "material", "page")
HOLE_COLUMNS = ("d", "d1", "t", "screw")


def tables(design):
    if design != "strl-slide-plate":
        raise ValueError(design)
    return {
        "types.csv": [["key", *TYPE_COLUMNS]] + [[k, *(r[c] for c in TYPE_COLUMNS)] for k, r in TYPES.items()],
        "layout.csv": [["key", *LAYOUT_COLUMNS]] + [[k, *(r[c] for c in LAYOUT_COLUMNS)] for k, r in LAYOUT.items()],
        "holes.csv": [["key", *HOLE_COLUMNS]] + [[k, *(r[c] for c in HOLE_COLUMNS)] for k, r in HOLES.items()],
        "widths.csv": [["key", "L"]] + [[w, "|".join(lengths)] for w, lengths in LENGTHS.items()],
        "lists.csv": [["key", "items"], ["W", "|".join(LENGTHS)]],
    }
