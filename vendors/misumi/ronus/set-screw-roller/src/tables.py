"""Reader tables of the design, written from data/ (tools/tables): the types, both size tables, the alteration and the lists named in refusals."""
from .catalogue import ALTERATIONS, DRAWING, SIZES, TYPES, sizes_of

TYPE_COLUMNS = ["group", "prefix", "ends", "core", "surface", "hardness", "page"]
SIZE_COLUMNS = ["bores", "lengths", "linings", "collar", "tap"]


def tables(design):
    if design != "ronus-set-screw-roller":
        raise ValueError(design)
    return {
        "types.csv": [["key", *TYPE_COLUMNS]] + [[k, *(str(t[c]) for c in TYPE_COLUMNS)] for k, t in TYPES.items()],
        "sizes.csv": [["key", *SIZE_COLUMNS]] + [[k, *(str(s[c]) for c in SIZE_COLUMNS)] for k, s in SIZES.items()],
        "alterations.csv": [["key", "types"]] + [[k, a["types"]] for k, a in ALTERATIONS.items()],
        "lists.csv": [["key", "items"], *([group, "|".join(sizes_of(group))] for group in ("fixed", "thick")),
                      ["alterations", "|".join(ALTERATIONS)], ["antistatic", ALTERATIONS["UDC"]["surface"]], ["l_tolerance", DRAWING["l_tolerance"]]],
        "drawing.csv": [["key", "value"], ["bore_land", str(DRAWING["bore_land"])]],
    }
