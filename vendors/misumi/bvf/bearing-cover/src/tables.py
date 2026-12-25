"""Reader tables of the designs, written from data/ (tools/tables): the types, the offered sizes and what each code reader looks up."""
from .catalogue import COVERS, FAMILIES, TYPES, fc_values, sizes

DESIGNS = {"bvf-" + n.replace("_", "-"): n for n in FAMILIES}


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    family = DESIGNS[design]
    more = ["round_type"] if "square" in family else []
    columns = ["key", *more, "material", "surface"]
    out = {"types.csv": [columns] + [[t[c] or "" for c in columns] for t in TYPES.values() if t["design"] == family]}
    rows = sizes(family)
    if family in COVERS:
        out["sizes.csv"] = [["key", "bearings", "screw", "seal", "shaft"]] + [[k, r["bearings"], r["screw"], r["seal"], str(r["seal_shaft_d"])] for k, r in rows.items()]
    else:
        out["sizes.csv"] = [["key", "bearings", "screw", "fc"]] + [[k, str(r["bearings"]), r["screw"], "|".join(fc_values(r))] for k, r in rows.items()]
    out["lists.csv"] = [["key", "items"], ["sizes", "|".join(rows)]]
    return out
