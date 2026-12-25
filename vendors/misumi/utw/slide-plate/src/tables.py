"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import DRAWING, LAYOUT, LENGTHS, TYPES, shown

LAYOUT_COLUMNS = ("holes", "columns", "l", "l1")


def tables(design):
    if design != "utw-slide-plate":
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "page"]] + [[k, r["material"], r["page"]] for k, r in TYPES.items()],
        "layout.csv": [["key", *LAYOUT_COLUMNS]] + [[k, *(r[c] for c in LAYOUT_COLUMNS)] for k, r in LAYOUT.items()],
        "drawing.csv": [["key", "value"]] + [[k, shown(v)] for k, v in DRAWING.items()],
        "widths.csv": [["key", "L"]] + [[w, "|".join(lengths)] for w, lengths in LENGTHS.items()],
        "lists.csv": [["key", "items"], ["W", "|".join(LENGTHS)]],
    }
