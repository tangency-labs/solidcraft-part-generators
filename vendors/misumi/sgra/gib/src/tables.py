"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import DRAWING, SIZES, TYPES, shown

SIZE_COLUMNS = ("A", "S", "W", "T", "X", "Y", "d1", "d2", "h", "M", "sc_max", "nc_d")
TYPE_COLUMNS = ("holes", "material", "surface", "hardness", "page")


def tables(design):
    if design != "sgra-gib":
        raise ValueError(design)
    return {
        "types.csv": [["key", *TYPE_COLUMNS]] + [[k, *(r[c] for c in TYPE_COLUMNS)] for k, r in TYPES.items()],
        "sizes.csv": [["key", *SIZE_COLUMNS]] + [[k, *(r[c] for c in SIZE_COLUMNS)] for k, r in SIZES.items()],
        "drawing.csv": [["key", "value"]] + [[k, shown(v)] for k, v in DRAWING.items()],
        "lists.csv": [["key", "items"], ["B", "|".join(SIZES)]],
    }
