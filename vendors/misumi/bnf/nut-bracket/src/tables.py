"""Reader tables of the design, written from data/ (tools/tables): the types and the sizes with their listed H."""
from .catalogue import SIZES, TYPES, heights, modeled


def tables(design):
    if design != "nut-bracket":
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "surface"]] + [[k, t["material"], t["surface"]] for k, t in TYPES.items()],
        "sizes.csv": [["key", "modeled", "H", "first"]]
        + [[k, "yes" if modeled(k) else "no", "|".join(str(h) for h in heights(k)), heights(k)[0]] for k in SIZES],
    }
