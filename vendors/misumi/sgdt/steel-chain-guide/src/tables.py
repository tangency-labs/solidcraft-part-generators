"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import LENGTHS, MACHINING, SIZES


def tables(design):
    if design != "sgdt-guide":
        raise ValueError(design)
    return {
        "lengths.csv": [["key", "holes", "X", "Y"]] + [[k, r["holes"], r["X"], r["Y"]] for k, r in LENGTHS.items()],
        "machining.csv": [["key", "meaning", "mode"]] + [[k, r["meaning"], mode] for mode, (k, r) in enumerate(MACHINING.items())],
        "lists.csv": [["key", "items"], ["numbers", "|".join(SIZES)], ["lengths", "|".join(LENGTHS)], ["machining", "|".join(MACHINING)]],
    }
