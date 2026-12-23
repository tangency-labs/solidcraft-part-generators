"""Reader tables of the four designs, written from data/ (tools/tables): the types and the listed lengths."""
from .catalogue import SIZES, TYPES

FAMILIES = {"rubber-handle": "ugfn", "tab-handle": "uwasn", "pedestal-handle": "uwang", "oval-handle": "usast"}


def tables(design):
    if design not in FAMILIES:
        raise ValueError(design)
    family = FAMILIES[design]
    columns = ["key", "material", "surface", "accessory", "page"]
    return {
        "types.csv": [columns] + [[str(f"{t[c]:g}" if c == "page" else t[c]) for c in columns] for t in TYPES.values() if t["family"] == family],
        "lists.csv": [["key", "items"], ["L", "|".join(SIZES[family])]],
    }
