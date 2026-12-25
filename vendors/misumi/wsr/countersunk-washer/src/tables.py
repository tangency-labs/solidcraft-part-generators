"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import FIELDS, FORMS, LIMITS, SIZES, TYPES, shown


def tables(design):
    if design != "wsr-countersunk-washer":
        raise ValueError(design)
    return {
        "types.csv": [["key", "form", "material", "surface"]] + [[t, r["form"], r["material"], r["surface"]] for t, r in TYPES.items()],
        "forms.csv": [["key", "tags", "example"]] + [[f, r["tags"], r["example"]] for f, r in FORMS.items()],
        "fields.csv": [["key", "items"]] + [[f, items] for f, items in FIELDS.items()],
        "sizes.csv": [["key", "t", "e"]] + [[d, r["t"], r["e"]] for d, r in SIZES.items()],
        "limits.csv": [["key", "value"], ["wall_min", shown(LIMITS["wall_min"])]],
    }
