"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import FIELDS, FITS, FORMS, LIMITS, TYPES, shown

TYPE_COLUMNS = ("form", "grade", "l_min", "alterations", "material", "surface")
FIT_COLUMNS = ("d_from", "d_to", "gap", "l_min")


def tables(design):
    if design != "sws-metal-washer":
        raise ValueError(design)
    return {
        "types.csv": [["key", *TYPE_COLUMNS]] + [[t, *(r[c] for c in TYPE_COLUMNS)] for t, r in TYPES.items()],
        "forms.csv": [["key", "tags", "example"]] + [[f, r["tags"], r["example"]] for f, r in FORMS.items()],
        "fields.csv": [["key", "items"]] + [[f, items] for f, items in FIELDS.items()],
        "fits.csv": [["key", *FIT_COLUMNS]] + [[f, *(r[c] for c in FIT_COLUMNS)] for f, r in FITS.items()],
        "limits.csv": [["key", "value"]] + [[n, shown(v)] for n, v in LIMITS.items()],
    }
