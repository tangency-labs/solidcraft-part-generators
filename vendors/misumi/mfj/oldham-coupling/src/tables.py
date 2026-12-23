"""Reader tables of the designs, written from data/ (tools/tables): the types, the bores and steps per size, the keyways and the
alterations. The four designs read the same tables."""
from .catalogue import KEYWAYS, KLH, NOT_MODELED, SIZES, TYPES

DESIGNS = ("set-screw", "set-screw-keyed", "clamp", "clamp-rigid")


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = ["key", "family", "keyed", "hub", "spacer"]
    sizes = ["key", "bores", "ldc_min", "ldc_max", "step", "page"]
    offered = {}
    for row in SIZES.values():
        offered.setdefault(row["family"], []).append(row)
    return {
        "types.csv": [types] + [[t[c] for c in types] for t in TYPES.values()],
        "sizes.csv": [sizes] + [[r[c] for c in sizes] for r in SIZES.values()],
        "families.csv": [["key", "offered", "page"]] + [
            [f, "|".join(r["D"] for r in rows), rows[0]["page"]] for f, rows in offered.items()],
        "keyways.csv": [["key", "d_max", "b", "t"]] + [[k, r["d_max"], r["b"], r["t"]] for k, r in KEYWAYS.items()],
        "klh.csv": [["key", "b", "t"]] + [[k, r["b"], r["t"]] for k, r in KLH.items()],
        "other_types.csv": [["key", "page"]] + [[k, r["page"]] for k, r in NOT_MODELED.items()],
    }
