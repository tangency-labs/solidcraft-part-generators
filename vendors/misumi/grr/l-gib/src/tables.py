"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import DRAWING, NOT_MODELED, PITCH, SIZES, TYPES, shown

SIZE_COLUMNS = ("A", "S", "W", "T", "X", "Y", "d1", "d2", "h", "d3", "three")
TYPE_COLUMNS = ("dowel", "s_lower", "s_upper", "not_for", "material", "surface", "hardness", "page")
REFUSED_COLUMNS = ("near", "reason", "page")


def tables(design):
    if design != "grr-l-gib":
        raise ValueError(design)
    return {
        "types.csv": [["key", *TYPE_COLUMNS]] + [[k, *(r[c] for c in TYPE_COLUMNS)] for k, r in TYPES.items()],
        "refused.csv": [["key", *REFUSED_COLUMNS]] + [[k, *(r[c] for c in REFUSED_COLUMNS)] for k, r in NOT_MODELED.items()],
        "sizes.csv": [["key", *SIZE_COLUMNS]] + [[k, *(r[c] for c in SIZE_COLUMNS)] for k, r in SIZES.items()],
        "pitch.csv": [["key", "l"]] + [[k, r["l"]] for k, r in PITCH.items()],
        "drawing.csv": [["key", "value"]] + [[k, shown(v)] for k, v in DRAWING.items()],
        "lists.csv": [["key", "items"], ["B", "|".join(SIZES)]],
    }
