"""Reader tables of the design, written from data/ (tools/tables): the types, the nominals and the lists the refusals name."""
from .catalogue import SIZES, THICKNESSES, TYPES


def tables(design):
    if design != "lcsr-flange-spacer":
        raise ValueError(design)
    return {
        "types.csv": [["key", "shape", "name", "material", "page"]] + [[str(t[c]) for c in ("key", "shape", "name", "material", "page")]
                                                                       for t in TYPES.values()],
        "lists.csv": [["key", "items"], ["nominal", "|".join(SIZES)], ["thickness", "|".join(THICKNESSES)]],
    }
