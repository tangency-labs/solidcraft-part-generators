"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import LENGTHS, PINS, TYPES, bearings, lengths


def tables(design):
    if design != "idp-pin":
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "kinds"]] + [[k, r["material"], r["kinds"]] for k, r in TYPES.items()],
        "pins.csv": [["key", "M", "lengths"]] + [[k, r["M"], "|".join(lengths(k))] for k, r in PINS.items()],
        "lengths.csv": [["key", "B_min", "B_max", "B_step"]] + [[k, r["B_min"], r["B_max"], r["B_step"]] for k, r in LENGTHS.items()],
        "lists.csv": [["key", "items"], ["bearings", "|".join(bearings())], ["kinds", "S|W"]],
    }
