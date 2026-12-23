"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import COVER, SIZES

COLUMNS = "d D L LD A ell C E b t M".split()


def tables(design):
    if design != "universal-joint":
        raise ValueError(design)
    return {
        "sizes.csv": [["key", *COLUMNS]] + [[k, *(r[c] for c in COLUMNS)] for k, r in SIZES.items()],
        "cover.csv": [["key", "KC"]] + [[k, r["KC"]] for k, r in COVER.items()],
    }
