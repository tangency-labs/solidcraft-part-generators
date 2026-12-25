"""Reader tables, written from data/ (tools/tables). Each design gets the part numbers it reads."""
from .catalogue import DESIGNS, REFUSED, TYPES


def tables(design):
    name = design.removeprefix("hblss8-")
    if name not in DESIGNS:
        raise ValueError(design)
    columns = ["key", "shape", "material", "surface", "alts", "page"]
    rows = [[*columns, "screws", "nuts"]]
    for t in TYPES.values():
        if t["design"] == name:
            screws = t["screw"] if name == "plate" else f"{t['screw']} x {t['screw_qty']}"
            rows.append([str(t[c]) for c in columns] + [screws, f"{t['nut']} x {t['nut_qty']}" if t["nut"] else ""])
    return {"types.csv": rows, "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items() if r["design"] == name]}
