"""Reader tables of the design, written from data/ (tools/tables): the types, the length range of each number and the printed numbers."""
from .catalogue import SIZES, TYPES


def tables(design):
    if design != "lbs-bushing-spacer":
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "surface"]] + [[k, t["material"], t["surface"]] for k, t in TYPES.items()],
        "sizes.csv": [["key", "l_min", "l_max"]] + [[k, str(r["l_min"]), str(r["l_max"])] for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["number", "|".join(SIZES)]],
    }
