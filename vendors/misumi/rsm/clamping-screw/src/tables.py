"""Reader tables of the designs, written from data/ (tools/tables): the types and, per type and M, the listed lengths."""
from .catalogue import DESIGNS, TYPES, lengths, starred


def tables(design):
    if design not in DESIGNS.values():
        raise ValueError(design)
    own = [t for t, r in TYPES.items() if DESIGNS[r["design"]] == design]
    # the lengths of the neighboring types too: a refusal names the type that has the wanted M and L
    listed = own + [n for t in own for n in TYPES[t]["near"].split("|") if n and n not in own]
    columns = ["key", "name", "material", "surface", "tip_material", "sizes", "near", "page"]
    group = {t: "angle" if t in ("FSM", "FSU") else "limited" for t in own}
    out = {"types.csv": [columns + ["group"]] + [[TYPES[t][c] for c in columns] + [group[t]] for t in own]
           if design == "rsm-flat-face" else [columns] + [[TYPES[t][c] for c in columns] for t in own]}
    out["lengths.csv"] = [["key", "items", "short"]]
    for typ in dict.fromkeys(listed):
        for size in TYPES[typ]["sizes"].split("|"):
            out["lengths.csv"].append([f"{typ}-{size}", "|".join(lengths(typ, size)), "|".join(starred(typ, size))])
    return out
