"""Reader tables of the designs, written from data/ (tools/tables): the types with their numbers, and the ranges and the bearing of each number.
Both designs of the generator hold the same tables."""
from .catalogue import SIZES, TYPES

DESIGNS = ("rorpos-straight-roller", "rorpos-double-flanged")
TYPE_COLUMNS = ["key", "group", "sizes", "material", "bearing", "page"]
SIZE_COLUMNS = ["key", *(f"{letter}_{end}" for letter in "DLEG" for end in ("min", "max")), "bearing"]


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    return {
        "types.csv": [TYPE_COLUMNS] + [[str(t[c]) for c in TYPE_COLUMNS] for t in TYPES.values()],
        "sizes.csv": [SIZE_COLUMNS] + [["" if s[c] is None else str(s[c]) for c in SIZE_COLUMNS] for s in SIZES.values()],
    }
