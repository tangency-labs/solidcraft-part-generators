"""Reader tables of the designs, written from data/ (tools/tables): the types, the offered sizes and the loads each code reader looks up."""
from .catalogue import PINS, PLATE, ROWS, SIZES, TYPES

DESIGNS = {"pmxrb-lever": "lever", "pmxrb-fine-lever": "fine", "pmxrb-switch-lever": "switch", "pmxrb-push-button": "push",
           "pmxrb-plate-mounted": "plate"}


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    family = DESIGNS[design]
    columns = ("key", "thread", "nut", "material", "surface", "cap")
    out = {"types.csv": [list(columns)] + [[str(t[c]) for c in columns] for t in TYPES.values() if t["design"] == family]}
    if family == "plate":
        out["sizes.csv"] = [["key", "b", "load_min", "load_max"]] + [[k, *(f"{r[c]:g}" for c in ("b", "load_min", "load_max"))] for k, r in PLATE.items()]
        return out
    rows = {str(r["size"]): r for r in ROWS[family].values()}
    head = ["key", "stroke", "load_min", "load_max"]
    if family == "fine":
        head.append("pins")
    out["sizes.csv"] = [head]
    for size, r in rows.items():
        line = [size, *(f"{r[c]:g}" for c in ("s", "load_min", "load_max"))]
        if family == "fine":
            line.append("|".join(str(p["b"]) for p in PINS.values() if str(p["size"]) == size))
        out["sizes.csv"].append(line)
    out["lists.csv"] = [["key", "items"], ["sizes", "|".join(SIZES[family])]]
    return out
