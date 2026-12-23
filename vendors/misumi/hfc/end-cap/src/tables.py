"""Reader tables of the two designs, written from data/ (tools/tables): the caps with their extrusion, and the colors."""
from .catalogue import COLORS, NUMBERS, SIZES


def tables(design):
    if design not in ("cap", "l-cap"):
        raise ValueError(design)
    return {
        "caps.csv": [["key", "extrusion"]] + [[k, r["extrusion"]] for k, r in SIZES.items()],
        "colors.csv": [["key", "color"]] + [[k, r["color"]] for k, r in COLORS.items()],
        "lists.csv": [["key", "items"], ["numbers", "|".join(NUMBERS)]],
    }
