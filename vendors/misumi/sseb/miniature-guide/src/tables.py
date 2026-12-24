"""Reader tables of the design, written from data/ (tools/tables). An option the page does not print for a size is 0."""
from .catalogue import ALTERATIONS, BLOCKS, GREASES, HOLES, NOT_MODELED, OPTIONS, SIZES, TYPES, alterations, heights


def _text(value):
    return "0" if value is None else f"{value:g}" if isinstance(value, float) else str(value)


def tables(design):
    if design != "sseb-miniature-guide":
        raise ValueError(design)
    printed = ["L_min", "L_min2", "L_max", "L_max_high", "F", "G", "mx", "S", "S_depth"]
    options = ["MC", "cut", "N", "no_cut_L", "L_min3", "L_min4"]
    types = ["key", "block", "blocks", "length", "grade", "preload", "high_grade", "selectable", "configurable", "material"]
    return {
        "sizes.csv": [["key", *printed, *options]] + [
            [k, *(_text(r[c]) for c in printed), *(_text(OPTIONS[k][c]) for c in options)] for k, r in SIZES.items()],
        "blocks.csv": [["key", "name", "page", "page2", "heights", "alterations"]] + [
            [k, b["name"], str(b["page"]), str(b["page2"]), "|".join(heights(k)), "|".join(alterations(k))] for k, b in BLOCKS.items()],
        "holes.csv": [["key", "l_min", "l_max"]] + [[r["key"], str(r["l_min"]), str(r["l_max"])] for r in HOLES],
        "types.csv": [types] + [[_text(t[c]) for c in types] for t in TYPES.values()],
        "alterations.csv": [["key", "modeled", "meaning"]] + [[k, a["modeled"], a["meaning"]] for k, a in ALTERATIONS.items()],
        "other_types.csv": [["key", "near", "reason", "offer", "page"]] + [
            [k, o["near"], o["reason"], o["offer"], str(o["page"])] for k, o in NOT_MODELED.items()],
        "lists.csv": [["key", "items"], ["greases", "|".join(GREASES)], ["types", "|".join(sorted(TYPES, key=len, reverse=True))]],
    }
