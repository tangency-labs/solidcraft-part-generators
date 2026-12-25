"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import ALTERATIONS, FIELDS, FORMS, LIMITS, RANGES, SIZES, TYPES, shown

TYPE_COLUMNS = ("form", "grade", "wall", "alterations", "t_margin", "material", "surface", "hardness")
RANGE_COLUMNS = ("d_from", "d_to", "h", "t_precision", "v_gap", "v_gap_h7")


def tables(design):
    if design != "tcl-flanged-collar":
        raise ValueError(design)
    return {
        "types.csv": [["key", *TYPE_COLUMNS]] + [[t, *(r[c] for c in TYPE_COLUMNS)] for t, r in TYPES.items()],
        "forms.csv": [["key", "tags", "example"]] + [[f, r["tags"], r["example"]] for f, r in FORMS.items()],
        "fields.csv": [["key", "items"]] + [[f, items] for f, items in FIELDS.items()],
        "sizes.csv": [["key", "d", "l"]] + [[v, r["d"], r["l"]] for v, r in SIZES.items()],
        "ranges.csv": [["key", *RANGE_COLUMNS]] + [[d, *(r[c] for c in RANGE_COLUMNS)] for d, r in RANGES.items()],
        "alterations.csv": [["key", "grade"]] + [[a, r["grade"]] for a, r in ALTERATIONS.items()],
        "limits.csv": [["key", "value"]] + [[n, shown(v)] for n, v in LIMITS.items()],
    }
