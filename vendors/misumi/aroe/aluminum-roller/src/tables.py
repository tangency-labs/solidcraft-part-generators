"""Reader tables of the design, written from data/ (tools/tables): the type, the D values and the printed ranges with their limits."""
from .catalogue import RANGES, SIZES, TYPES


def tables(design):
    if design != "aroe-aluminum-roller":
        raise ValueError(design)
    columns = ["low", "high", "less", "of", "page"]
    return {
        "types.csv": [["key", "material", "surface", "page"]] + [[k, t["material"], t["surface"], str(t["page"])] for k, t in TYPES.items()],
        "sizes.csv": [["key", "D"]] + [[k, str(s["D"])] for k, s in SIZES.items()],
        "ranges.csv": [["key", *columns]] + [[k, *("" if r[c] is None else str(r[c]) for c in columns)] for k, r in RANGES.items()],
        "lists.csv": [["key", "items"], ["sizes", "|".join(SIZES)]],
    }
