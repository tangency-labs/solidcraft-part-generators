"""Reader tables, written from data/ (tools/tables). Each design gets the part numbers it reads."""
from .catalogue import DESIGNS, REFUSED, TYPES


def tables(design):
    name = design.removeprefix("hcbv-")
    if name not in DESIGNS:
        raise ValueError(design)
    columns = ["key", "design", "shape", "material", "surface", "page"]
    rows = [[*columns, "screws", "nuts"]]
    for t in TYPES.values():
        if t["design"] == name:
            in_set = f", {t['set_screw']} and {t['panel_screw']} in the set" if t["set"] == "yes" else ""
            rows.append([str(t[c]) for c in columns] + [f"{t['screw']} x {t['screw_qty']}{in_set}", f"{t['nut']} x {t['nut_qty']}"])
    return {"types.csv": rows, "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items() if r["design"] == name]}
