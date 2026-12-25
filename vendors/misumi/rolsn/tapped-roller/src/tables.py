"""Reader tables of the designs, written from data/ (tools/tables): the types, the sizes, the alterations, the lists named in refusals
and the drawing values. All designs of the generator hold the same tables."""
from .catalogue import ALTERATIONS, DRAWING, SIZES, TYPES

DESIGNS = ("rolsn-straight-roller", "rolsn-crowned-core", "rolsn-crowned-lined")
TYPE_COLUMNS = ["key", "shape", "lined", "lengths", "sizes", "pair", "core", "surface", "hardness", "page"]
SIZE_COLUMNS = ["key", "bores", "lengths", "l_min", "l_max", "tap"]


def _text(value):
    return "" if value is None else f"{value:g}" if isinstance(value, float) else str(value)


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    return {
        "types.csv": [TYPE_COLUMNS] + [[_text(t[c]) for c in TYPE_COLUMNS] for t in TYPES.values()],
        "sizes.csv": [SIZE_COLUMNS] + [[_text(s[c]) for c in SIZE_COLUMNS] for s in SIZES.values()],
        "alterations.csv": [["key", "types", "page"]] + [[k, a["types"], str(a["page"])] for k, a in ALTERATIONS.items()],
        "lists.csv": [["key", "items"], ["sizes", "|".join(SIZES)], ["alterations", "|".join(ALTERATIONS)],
                      ["alteration_page", str(next(iter(ALTERATIONS.values()))["page"])],
                      ["antistatic", ALTERATIONS["UDC"]["surface"]], ["l_tolerance", DRAWING["l_tolerance"]]],
        "drawing.csv": [["key", "value"], ["bore_land", _text(DRAWING["bore_land"])]],
    }
