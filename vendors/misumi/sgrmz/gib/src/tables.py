"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import SIZES, TYPES

SIZE_COLUMNS = ("T", "A", "X", "Y", "d1", "d2", "h", "three")


def tables(design):
    if design != "sgrmz-gib":
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "page"]] + [[k, r["material"], r["page"]] for k, r in TYPES.items()],
        "sizes.csv": [["key", *SIZE_COLUMNS]] + [[k, *(r[c] for c in SIZE_COLUMNS)] for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["B", "|".join(SIZES)]],
    }
