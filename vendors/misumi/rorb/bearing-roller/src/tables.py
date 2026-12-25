"""Reader tables of the designs, written from data/ (tools/tables): the types, the sizes, the alterations and the lists named in refusals.
All designs of the generator hold the same tables."""
from .catalogue import ALTERATIONS, DRAWING, SIZES, TYPES

DESIGNS = ("rorb-straight-roller", "rorb-crowned-core", "rorb-crowned-lined")
TYPE_COLUMNS = ["key", "prefix", "group", "shape", "sizes", "pair", "core", "surface", "hardness", "bearing", "page"]


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    return {
        "types.csv": [TYPE_COLUMNS] + [[str(t[c]) for c in TYPE_COLUMNS] for t in TYPES.values()],
        "sizes.csv": [["key", "lengths", "l_min", "l_max", "bearing"]] + [
            [k, str(s["lengths"] or "range"), str(s["l_min"] or ""), str(s["l_max"] or ""), s["bearing"]] for k, s in SIZES.items()],
        "alterations.csv": [["key", "types", "why_not", "page"]] + [[k, a["types"], a["why_not"], str(a["page"])] for k, a in ALTERATIONS.items()],
        "lists.csv": [["key", "items"], ["alterations", "|".join(ALTERATIONS)], ["alteration_page", str(next(iter(ALTERATIONS.values()))["page"])],
                      ["antistatic", ALTERATIONS["UDC"]["becomes"]], ["l_tolerance", DRAWING["l_tolerance"]]],
    }
