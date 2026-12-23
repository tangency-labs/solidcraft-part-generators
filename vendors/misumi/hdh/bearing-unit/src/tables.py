"""Reader tables of the designs, written from data/ (tools/tables): the printed sizes of each type and each part's JIS number and set screw."""
from .catalogue import PAGES, ROWS, Unit

DESIGNS = {"diamond": ("HDH", "HDHCP"), "square": ("HDF",), "pilot": ("HDMC",), "take-up": ("HDTKP",)}


def tables(design):
    types = DESIGNS[design]
    return {
        "types.csv": [["key", "page", "d_list"]] + [[t, PAGES[t], "|".join(ROWS[t])] for t in types],
        "parts.csv": [["key", "jis", "m1"]] + [[t + d, Unit(t, d).jis or "-", str(ROWS[t][d]["m1"])] for t in types for d in ROWS[t]],
    }
