"""Reader tables of the design, written from data/ (tools/tables). An option the page does not print for a size is 0."""
from .catalogue import ALTERATIONS, GREASES, HOLES, NOT_MODELED, OPTIONS, SIZES, TYPES


def _text(value):
    return "0" if value is None else f"{value:g}" if isinstance(value, float) else str(value)


def tables(design):
    if design != "miniature-guide-long":
        raise ValueError(design)
    printed = ["L_min", "L_min2", "L_max", "F", "G", "mx", "S", "S_depth"]
    options = ["MC", "cut", "N", "L_min3", "L_min4"]
    types = ["key", "blocks", "length", "grade", "preload", "high_grade", "selectable", "configurable", "material"]
    return {
        "sizes.csv": [["key", *printed, *options]] + [
            [h, *(_text(r[c]) for c in printed), *(_text(OPTIONS[h][c]) for c in options)] for h, r in SIZES.items()],
        "holes.csv": [["key", "l_min", "l_max"]] + [[r["key"], str(r["l_min"]), str(r["l_max"])] for r in HOLES],
        "types.csv": [types] + [[_text(t[c]) for c in types] for t in TYPES.values()],
        "alterations.csv": [["key", "modeled", "meaning"]] + [[k, a["modeled"], a["meaning"]] for k, a in ALTERATIONS.items()],
        "other_types.csv": [["key", "near", "reason", "page"]] + [
            [k, o["near"], o["reason"], str(o["page"])] for k, o in NOT_MODELED.items()],
        "lists.csv": [["key", "items"], ["heights", "|".join(SIZES)], ["greases", "|".join(GREASES)], ["alterations", "|".join(ALTERATIONS)],
                      ["types", "|".join(sorted(TYPES, key=len, reverse=True))]],
    }
