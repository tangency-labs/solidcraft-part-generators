"""Reader tables of the design, written from data/ (tools/tables): the types and the sizes with what the code reader needs."""
from .catalogue import COVERS, INNER, SCALED, SIZES, TYPES


def tables(design):
    if design != "angular-housing":
        raise ValueError(design)
    types = ["key", "material", "surface", "screws"]
    return {
        "types.csv": [types] + [[str(t[c]) for c in types] for t in TYPES.values()],
        "sizes.csv": [["key", "L_short", "L_long", "Rb", "collar_od", "tap_short", "tap_long"]] + [
            [k, *(f"{v:g}" for v in (s["L_short"], s["L_long"], COVERS[k]["Rb"], INNER[k]["collar_od"], SCALED[k]["tap_short"],
                                     SCALED[k]["tap_long"]))] for k, s in SIZES.items()],
        "lists.csv": [["key", "items"], ["numbers", "|".join(SIZES)]],
    }
