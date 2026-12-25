"""Reader tables of the designs, written from data/ (tools/tables): the types, the sizes and the types of the page that are not made."""
from .catalogue import BLOCKS, DESIGNS, NOT_MADE, SIZES, TYPES, listed


def tables(design):
    if design not in DESIGNS.values():
        raise ValueError(design)
    name = next(k for k, v in DESIGNS.items() if v == design)
    block = name in BLOCKS
    columns = ["key", "name", "material", "hardness", "surface", "page"] + (["class", "partner"] if block else [])
    out = {"types.csv": [columns + ["listed"]] + [[r[c] for c in columns] + ["|".join(listed(t))] for t, r in TYPES.items() if r["design"] == name]}
    if block:
        out["sizes.csv"] = [["key", "items", "h_min", "h_max"]] + [[k, r["A"], r["H_min"], r["H_max"]] for k, r in SIZES[name].items()]
    else:
        out["sizes.csv"] = ([["key", "h_min", "h_max", "t_min", "t_max"]]
                            + [[k, r["H_min"], r["H_max"], r["T_min"], r["T_max"]] for k, r in SIZES[name].items()])
    if name == "straight":
        out["unlisted.csv"] = [["key", "message"]] + [[k, v] for k, v in NOT_MADE.items()]
    return out
