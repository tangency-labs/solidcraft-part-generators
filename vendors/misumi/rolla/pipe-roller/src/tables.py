"""Reader tables of the design, written from data/ (tools/tables): the types with their D values, the bores and lengths of each D and the drawing values."""
from .catalogue import DRAWING, LININGS, SIZES, TYPES, bores_of, items, sizes_of

TYPE_COLUMNS = ["prefix", "lined", "core", "surface", "hardness", "page"]
VALUES = ["cut_min", "cut_max", "long_over", "l_tolerance", "l_tolerance_long"]


def tables(design):
    if design != "rolla-pipe-roller":
        raise ValueError(design)
    lengths = {str(r["D"]): r["lengths"] for r in SIZES.values()}
    return {
        "types.csv": [["key", *TYPE_COLUMNS, "sizes"]] + [[k, *(str(t[c]) for c in TYPE_COLUMNS), "|".join(sizes_of(k))] for k, t in TYPES.items()],
        "bores.csv": [["key", "bores", "lengths", "longest"]] + [[D, "|".join(bores_of(D)), cell, items(cell)[-1]] for D, cell in lengths.items()],
        "lists.csv": [["key", "items"], ["sizes", "|".join(lengths)], ["linings", "|".join(LININGS)]],
        "drawing.csv": [["key", "value"]] + [[k, str(DRAWING[k])] for k in VALUES],
    }
