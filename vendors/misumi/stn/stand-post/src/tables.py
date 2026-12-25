"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import DRAWING, SIZES, TAP, TYPES, shown

SIZE_COLUMNS = ("l_min", "l_max", "types", "taps")


def tables(design):
    if design != "stn-stand-post":
        raise ValueError(design)
    return {
        "types.csv": [["key", "form", "other", "material", "surface"]] + [
            [t, *(r[c] for c in ("form", "other", "material", "surface"))] for t, r in TYPES.items()],
        "sizes.csv": [["key", *SIZE_COLUMNS]] + [[d, *(r[c] for c in SIZE_COLUMNS)] for d, r in SIZES.items()],
        "tap.csv": [["key", "drill"]] + [[m, r["drill"]] for m, r in TAP.items()],
        "drawing.csv": [["key", "value"], ["tap_factor", shown(DRAWING["tap_factor"])]],
        "lists.csv": [["key", "items"], ["d", "|".join(SIZES)]],
    }
