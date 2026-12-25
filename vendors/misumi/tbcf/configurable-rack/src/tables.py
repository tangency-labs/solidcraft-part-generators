"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import BELTS, COLUMNS, SCREWS, SIZES, TAP, WITHHELD, widths

RANGES = ("A", "B", "W", "L_min", "L_max", "P_min", "P_max", "screws")


def tables(design):
    if design != "tbcf-rack":
        raise ValueError(design)
    return {"belts.csv": [["key", "widths"]] + [[b, "|".join(widths(b))] for b in BELTS],
            "lists.csv": [["key", "items"], ["belts", "|".join(BELTS)], ["holes", "|".join(COLUMNS)]],
            "ranges.csv": [["key", *RANGES]] + [[k, *(r[c] for c in RANGES[:-1]), "/" + r["screws"].replace("|", "/")] for k, r in SIZES.items()],
            "screws.csv": [["key", "d", "pilot"]] + [["S" + k, f"{d:g}", f"{TAP[k]:g}"] for k, d in SCREWS.items()],
            "withheld.csv": [["key", "reason"]] + [[k, reason] for k, reason in WITHHELD.items()]}
