"""Reader tables of the design, written from data/ (tools/tables): per D the listed bores, the LDC range and what the reader passes on."""
from .catalogue import LDC, NOT_MODELED, SIZES, bores


def tables(design):
    if design != "set-screw-coupling":
        raise ValueError(design)
    return {
        "sizes.csv": [["key", "bores", "min", "max"]] + [[k, "|".join(bores(k)), LDC[k]["min"], LDC[k]["max"]] for k in SIZES],
        "lists.csv": [["key", "items"], ["D", "|".join(SIZES)]],
        "not_modeled.csv": [["key", "name", "reason"]] + [[k, r["name"], r["reason"]] for k, r in NOT_MODELED.items()],
    }
