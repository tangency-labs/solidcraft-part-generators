"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import FIELDS, FORMS, LIMITS, SIZES, TYPES, shown


def tables(design):
    if design != "wba-screw-hole-washer":
        raise ValueError(design)
    return {
        "types.csv": [["key", "form", "t_min", "material", "surface"]] + [[t, r["form"], r["t_min"], r["material"], r["surface"]] for t, r in TYPES.items()],
        "forms.csv": [["key", "tags", "example"]] + [[f, r["tags"], r["example"]] for f, r in FORMS.items()],
        "fields.csv": [["key", "items"]] + [[f, items] for f, items in FIELDS.items()],
        "sizes.csv": [["key", "v", "q", "hole", "screw"]] + [[d, r["v"], r["q"], r["hole"], r["screw"]] for d, r in SIZES.items()],
        "limits.csv": [["key", "value"]] + [[n, shown(v)] for n, v in LIMITS.items()],
    }
