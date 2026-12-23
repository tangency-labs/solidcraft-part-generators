"""Reader tables of the designs, written from data/ (tools/tables)."""
from .catalogue import DRAWING, GRINDING, STEPPED, TYPES


def _rows(columns, data):
    return [["key", *columns]] + [[k, *(f"{r[c]:g}" if isinstance(r[c], float) else str(r[c]) for c in columns)] for k, r in data.items()]


def tables(design):
    family = {"stepped-spacer": "stepped", "grinding-spacer": "grinding"}[design]
    types = {k: t for k, t in TYPES.items() if t["family"] == family}
    for t in types.values():
        band = f"{t['l_upper']:+g}/{t['l_lower']:+g}".replace("+0/", "0/").replace("/+0", "/0")
        types[t["key"]] = dict(t, l_tolerance=f"L {band}")
    out = {"types.csv": _rows(["material", "surface", "hardness", "l_tolerance", "page"], types),
           "drawing.csv": [["key", "value"]] + [[k, f"{v:g}"] for k, v in DRAWING.items()]}
    if family == "stepped":
        out["sizes.csv"] = _rows(["d_min", "d_max", "v_min", "v_max", "v_gap", "h_min", "h_max", "h_add_min", "h_add_max", "t_min",
                                  "t_max", "l_min", "l_max"], STEPPED)
    else:
        out["sizes.csv"] = _rows(["d_min", "d_max", "v_solid", "v_small_1", "v_small_2", "v_from", "v_max", "l_min", "l_max", "tier_l", "tier_gap", "max_qty",
                                  "tool_steel"], GRINDING)
    out["lists.csv"] = [["key", "items"], ["rows", "|".join(STEPPED if family == "stepped" else GRINDING)]]
    return out
