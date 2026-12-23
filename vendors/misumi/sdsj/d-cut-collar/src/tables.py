"""Reader tables of each design, written from data/ (tools/tables): its types and the printed B of each D."""
from .catalogue import SIZES, TYPES


def tables(design):
    types = [t for t, r in TYPES.items() if r["design"] == design]
    if not types:
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "surface"]] + [[t, TYPES[t]["material"], TYPES[t]["surface"]] for t in types],
        "sizes.csv": [["key", "B"]] + [[k, r["B"]] for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["d", "|".join(SIZES)]],
    }
