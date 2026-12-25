"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import DRAWING, POSITIONS, SIZES, TAP, TYPES, shown

TYPE_COLUMNS = ("form", "holes", "t_column", "other", "material", "surface", "page")
SIZE_COLUMNS = ("m", "n", "t_steel", "t_aluminum", "b_min_tapped", "b_max_tapped", "b_min_through", "b_max_through", "x_min")


def tables(design):
    if design != "bltb-spacer-block":
        raise ValueError(design)
    return {
        "types.csv": [["key", *TYPE_COLUMNS]] + [[t, *(r[c] for c in TYPE_COLUMNS)] for t, r in TYPES.items()],
        "sizes.csv": [["key", *SIZE_COLUMNS]] + [[s, *(r[c] for c in SIZE_COLUMNS)] for s, r in SIZES.items()],
        "positions.csv": [["key", *(f"x_{s}" for s in SIZES)]] + [[a, *(r[f"x_{s}"] for s in SIZES)] for a, r in POSITIONS.items()],
        "tap.csv": [["key", "drill"]] + [[m, r["drill"]] for m, r in TAP.items()],
        "drawing.csv": [["key", "value"]] + [[k, shown(v)] for k, v in DRAWING.items()],
        "lists.csv": [["key", "items"], ["numbers", "|".join(SIZES)], ["a", "|".join(POSITIONS)]],
    }
