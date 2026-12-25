"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import BELTS, SIZES, WITHHELD, widths


def tables(design):
    if design != "tbck-clamp":
        raise ValueError(design)
    return {"belts.csv": [["key", "widths"]] + [[b, "|".join(widths(b))] for b in BELTS],
            "lists.csv": [["key", "items"], ["belts", "|".join(BELTS)]],
            "screws.csv": [["key", "screw", "holes"]] + [[k, r["screw"], r["holes"]] for k, r in SIZES.items()],
            "withheld.csv": [["key", "reason"]] + [[k, reason] for k, reason in WITHHELD.items()]}
