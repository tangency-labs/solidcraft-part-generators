"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import FIELDS, FORMS, LIMITS, SIZES, TYPES, WALLS, shown

TYPE_COLUMNS = ("form", "grade", "wall", "tkc", "material", "surface", "hardness")
WALL_COLUMNS = ("d_from", "d_to", "v_gap", "p_gap")


def tables(design):
    if design != "wz-counterbored-washer":
        raise ValueError(design)
    return {
        "types.csv": [["key", *TYPE_COLUMNS]] + [[t, *(r[c] for c in TYPE_COLUMNS)] for t, r in TYPES.items()],
        "forms.csv": [["key", "tags", "example"]] + [[f, r["tags"], r["example"]] for f, r in FORMS.items()],
        "fields.csv": [["key", "items"]] + [[f, items] for f, items in FIELDS.items()],
        "sizes.csv": [["key", "h", "t", "v", "p"]] + [[d, r["h"], r["t"], r["v"], r["p"]] for d, r in SIZES.items()],
        "walls.csv": [["key", *WALL_COLUMNS]] + [[w, *(r[c] for c in WALL_COLUMNS)] for w, r in WALLS.items()],
        "limits.csv": [["key", "value"]] + [[n, shown(v)] for n, v in LIMITS.items()],
    }
