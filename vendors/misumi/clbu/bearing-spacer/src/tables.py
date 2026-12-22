"""Reader tables of the design, written from data/ (tools/tables): the types, the sizes with the longest L offered per material, the D
values of each d, the alterations and the chamfers."""
from .catalogue import ALTERATIONS, DRAWING, NOT_MODELED, SIZES, TYPES, longest


def _text(value):
    return f"{value:g}" if isinstance(value, float) else str(value)


def tables(design):
    if design != "inner-ring-spacer":
        raise ValueError(design)
    columns = list(dict.fromkeys(t["column"] for t in TYPES.values()))
    type_columns = ["key", "name", "tolerance_side", "column", "material", "surface", "page"]
    bores = {}
    for row in SIZES.values():
        bores.setdefault(str(row["d"]), []).append(str(row["D"]))
    return {
        "types.csv": [type_columns + ["l_tolerance"]] + [
            [str(t[c]) for c in type_columns] + [f"{t['l_upper']:+g}/{t['l_lower']:+g} mm".replace("+0/", "0/").replace("/+0 ", "/0 ")]
            for t in TYPES.values()],
        "outer_types.csv": [["key", "page"]] + [[k, str(t["page"])] for k, t in NOT_MODELED.items()],
        "sizes.csv": [["key", "l_min", "l_max", *columns, "bearings"]] + [
            [k, str(int(r["l_min"])), str(int(r["l_max"])), *(str(longest(r, c)) for c in columns), r["bearings"]]
            for k, r in SIZES.items()],
        "bores.csv": [["key", "D_list"]] + [[d, "|".join(v)] for d, v in bores.items()],
        "lists.csv": [["key", "items"], ["d", "|".join(bores)], ["types", "|".join(TYPES)], ["alterations", "|".join(ALTERATIONS)]],
        "alterations.csv": [["key", "tolerance_side", "l_tolerance", "page"]] + [
            [k, a["tolerance_side"], f"{a['l_upper']:+g}/{a['l_lower']:+g} mm".replace("+0/", "0/").replace("/+0 ", "/0 "), str(a["page"])]
            for k, a in ALTERATIONS.items()],
        "drawing.csv": [["key", "value"]] + [[k, _text(DRAWING[k])] for k in ("chamfer", "chamfer_short", "short_below")],
    }
