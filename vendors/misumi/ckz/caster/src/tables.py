"""Reader tables of the two designs, written from data/ (tools/tables)."""
from .catalogue import NOT_MODELED, SIZES, TYPES, WHEELS, printed_wheels, sizes

DESIGNS = ("plate-caster", "screw-caster")


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = {k: t for k, t in TYPES.items() if t["design"] == design}
    rows = {k: r for k, r in SIZES.items() if r["type"] in types}
    columns = ["wheels", "load", "r"] + (["n_color", "wheel_bearing"] if design == "plate-caster" else ["M", "pitch"])
    letters = dict.fromkeys(w for k in rows for w in printed_wheels(k))
    out = {
        "types.csv": [["key", "name", "body", "surface", "seal", "bearings", "page"]] + [
            [k, *(str(t[c]) for c in ("name", "body", "surface", "seal", "bearings", "page"))] for k, t in types.items()],
        "sizes.csv": [["key", *columns]] + [[k, *("" if r[c] is None else str(r[c]) for c in columns)] for k, r in rows.items()],
        "lists.csv": [["key", "items"]] + [[k, "|".join(sizes(k))] for k in types],
        "wheels.csv": [["key", "name", "color"]] + [[w, WHEELS[w]["name"], WHEELS[w]["color"]] for w in letters],
    }
    if design == "screw-caster":
        out["not_modeled.csv"] = [["key", "reason", "page"]] + [[k, t["reason"], str(t["page"])] for k, t in NOT_MODELED.items()]
    return out
