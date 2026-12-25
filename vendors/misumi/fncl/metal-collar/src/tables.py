"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import FIELDS, FORMS, LIMITS, RANGES, TYPES, _load, shown

TYPE_COLUMNS = ("form", "grade", "wall", "d_max", "long_small", "long_large", "od_tolerance", "material", "surface")
RANGE_COLUMNS = ("d_from", "d_to", "v_gap", "fit_gap")


def tables(design):
    if design != "fncl-metal-collar":
        raise ValueError(design)
    return {
        "types.csv": [["key", *TYPE_COLUMNS]] + [[t, *(r[c] for c in TYPE_COLUMNS)] for t, r in TYPES.items()],
        "forms.csv": [["key", "tags", "example"]] + [[f, r["tags"], r["example"]] for f, r in FORMS.items()],
        "fields.csv": [["key", "items"]] + [[f, items] for f, items in FIELDS.items()],
        "ranges.csv": [["key", *RANGE_COLUMNS]] + [[d, *(r[c] for c in RANGE_COLUMNS)] for d, r in RANGES.items()],
        "tapers.csv": [["key", "tangent"]] + [[q, r["tangent"]] for q, r in _load("tapers.csv").items()],
        "limits.csv": [["key", "value"]] + [[n, shown(v)] for n, v in LIMITS.items()],
    }
