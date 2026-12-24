"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import DRAWING, SIZES, TYPES, shown

SIZE_COLUMNS = ("A", "T", "X", "Y", "N", "zc_d1", "zc_d2", "zc_h")


def tables(design):
    if design != "sgcb-gib-cover":
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "surface", "hardness", "page"]] + [
            [k, *(r[c] for c in ("material", "surface", "hardness", "page"))] for k, r in TYPES.items()],
        "sizes.csv": [["key", *SIZE_COLUMNS]] + [[k, *(r[c] for c in SIZE_COLUMNS)] for k, r in SIZES.items()],
        "drawing.csv": [["key", "value"]] + [[k, shown(v)] for k, v in DRAWING.items()],
        "lists.csv": [["key", "items"], ["B", "|".join(SIZES)]],
    }
