"""Reader tables of the design, written from data/ (tools/tables): the types with their D values, the bores by pipe material and the lengths of each D,
the bearing of each D and d and the drawing values."""
from .catalogue import DRAWING, LININGS, SIZES, TYPES, bores_of, items

TYPE_COLUMNS = ["prefix", "column", "lined", "sizes", "core", "surface", "hardness", "page"]
MATERIALS = ["aluminum", "steel", "stainless"]
VALUES = ["cut_min", "cut_max", "long_over", "l_tolerance", "l_tolerance_long"]


def tables(design):
    if design != "rorla-pipe-roller":
        raise ValueError(design)
    lengths = {str(r["D"]): r["lengths"] for r in SIZES.values()}
    return {
        "types.csv": [["key", *TYPE_COLUMNS]] + [[k, *(str(t[c]) for c in TYPE_COLUMNS)] for k, t in TYPES.items()],
        "bores.csv": [["key", *MATERIALS, "lengths", "longest"]] + [[D, *("|".join(bores_of(m, D)) or "none" for m in MATERIALS), cell, items(cell)[-1]] for D, cell in lengths.items()],
        "pairs.csv": [["key", "bearing"]] + [[k, r["bearing"]] for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["sizes", "|".join(lengths)], ["linings", "|".join(LININGS)]],
        "drawing.csv": [["key", "value"]] + [[k, str(DRAWING[k])] for k in VALUES],
    }
