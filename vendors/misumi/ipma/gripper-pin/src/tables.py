"""Reader tables of the three designs, written from data/ (tools/tables). Every range is in tenths of a millimeter."""
from .catalogue import DRAWING, LETTERS, SIZES, TYPES, scaled


def tables(design):
    shape = {"ipma-stepped": "stepped", "ipma-counterbored": "counterbored", "ipma-tapped": "tapped"}[design]
    ends = [letter + end for letter in LETTERS[shape] for end in ("_min", "_max")]
    tapped = shape == "tapped"
    return {
        "types.csv": [["key", "material", "surface"]] + [[k, t["material"], t["surface"]] for k, t in TYPES.items() if t["shape"] == shape],
        "sizes.csv": [["key", *ends, *(["tap_l"] if tapped else [])]] + [
            [k, *(str(scaled(r[c], 1)) for c in ends), *([str(DRAWING["tap_factor"] * r["M"])] if tapped else [])] for k, r in SIZES[shape].items()],
        "lists.csv": [["key", "items"], ["sizes", ", ".join(SIZES[shape])]],
    }
