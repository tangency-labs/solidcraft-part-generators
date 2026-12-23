"""Reader tables of the design, written from data/ (tools/tables): the types, the sizes with the longest L offered per material, the
refused size, the alterations and the chamfers."""
from .catalogue import ALTERATIONS, DRAWING, REFUSED, SIZES, TYPES, longest


def _text(value):
    return f"{value:g}" if isinstance(value, float) else str(value)


def _tolerance(row):
    return f"{row['l_upper']:+g}/{row['l_lower']:+g} mm".replace("+0/", "0/").replace("/+0 ", "/0 ")


def tables(design):
    if design != "outer-ring-spacer":
        raise ValueError(design)
    columns = list(dict.fromkeys(t["column"] for t in TYPES.values()))
    type_columns = ["key", "name", "tolerance_side", "column", "material", "surface", "page"]
    return {
        "types.csv": [type_columns + ["l_tolerance"]] + [[str(t[c]) for c in type_columns] + [_tolerance(t)] for t in TYPES.values()],
        "sizes.csv": [["key", "l_min", "l_max", *columns, "bearings", "page"]] + [
            [k, str(int(r["l_min"])), str(int(r["l_max"])), *(str(longest(r, c)) for c in columns), r["bearings"], str(r["page"])]
            for k, r in SIZES.items() if k not in REFUSED],
        "refused.csv": [["key", "reason", "near", "page"]] + [[k, r["reason"], r["near"], str(r["page"])] for k, r in REFUSED.items()],
        "lists.csv": [["key", "items"], ["D", "|".join(k for k in SIZES if k not in REFUSED)], ["alterations", "|".join(ALTERATIONS)],
                      ["page", str(next(iter(SIZES.values()))["page"])]],
        "alterations.csv": [["key", "tolerance_side", "l_tolerance", "page"]] + [
            [k, a["tolerance_side"], _tolerance(a), str(a["page"])] for k, a in ALTERATIONS.items()],
        "drawing.csv": [["key", "value"]] + [[k, _text(DRAWING[k])] for k in ("chamfer", "chamfer_short", "short_below")],
    }
