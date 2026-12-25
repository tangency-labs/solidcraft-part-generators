"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import SIZES, numbers, outsides


def tables(design):
    if design != "sdrch-idler":
        raise ValueError(design)
    return {
        "numbers.csv": [["key", "outsides"]] + [[no, "|".join(outsides(no))] for no in numbers()],
        "bearings.csv": [["key", "bearing", "ring"]] + [[k, r["bearing"], r["ring"]] for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["numbers", "|".join(numbers())]],
    }
