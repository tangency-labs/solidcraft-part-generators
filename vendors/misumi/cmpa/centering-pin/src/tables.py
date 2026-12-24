"""Reader tables of the design, written from data/ (tools/tables). Every range is in tenths of a millimeter."""
from .catalogue import CLASSES, DRAWING, TAPS, TYPES, scaled

RANGES = ("P_min", "P_max", "D_min", "D_max", "L_min", "L_max", "B_min", "B_max")


def tables(design):
    if design != "cmpa-centering-pin":
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "surface"]] + [[k, t["material"], t["surface"]] for k, t in TYPES.items()],
        "classes.csv": [["key", *RANGES]] + [[k, *(str(scaled(r[c], 1)) for c in RANGES)] for k, r in CLASSES.items()],
        "taps.csv": [["key", "D_min", "D_max", "depth"]] + [
            [k, str(scaled(r["D_min"], 1)), str(scaled(r["D_max"], 1)), str(DRAWING["tap_factor"] * r["M"])] for k, r in TAPS.items()],
        "lists.csv": [["key", "items"], ["classes", ", ".join(CLASSES)], ["taps", ", ".join(TAPS)]],
    }
