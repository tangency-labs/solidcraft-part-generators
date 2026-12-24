"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import SIZES, TYPES, numbers, page_of, teeth_of


def tables(design):
    if design != "drcbw-idler":
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "numbers"]] + [[k, r["material"], r["numbers"]] for k, r in TYPES.items()],
        "numbers.csv": [["key", "teeth", "page"]] + [[no, "|".join(teeth_of(no)), page_of(no)] for no in numbers()],
        "bearings.csv": [["key", "bearing", "groove"]] + [[k, r["bearing"], r["groove"]] for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["numbers", "|".join(numbers())]],
    }
