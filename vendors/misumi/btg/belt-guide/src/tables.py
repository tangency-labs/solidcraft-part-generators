"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import DRAWING, RANGES, SCREWS, SIZES, TYPES, offered


def tables(design):
    if design != "btg-guide":
        raise ValueError(design)
    return {
        "types.csv": [["key", "meaning", "holes", "material"]] + [[k, r["meaning"], r["holes"], r["material"]] for k, r in TYPES.items()],
        "sizes.csv": [["key", "holes", "belts"]] + [[k, r["holes"], r["belts"]] for k, r in SIZES.items()],
        "screws.csv": [["key", "d", "d1", "h"]] + [[k, r["d"], r["d1"], r["h"]] for k, r in SCREWS.items()],
        "ranges.csv": [["key", "low", "high", "step", "offered"]] + [
            [k, r["low"], r["high"], r["step"], offered(k)] for k, r in RANGES.items()],
        "lists.csv": [["key", "items"], ["nominals", "|".join(SIZES)], ["screws", "|".join(SCREWS)], ["f_min", f"{DRAWING['f_min']:g}"]],
    }
