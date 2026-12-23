"""Reader tables of the three designs, written from data/ (tools/tables): the types and the listed sizes."""
from .catalogue import DESIGNS, SIZES, TYPES


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = {k: t for k, t in TYPES.items() if t["design"] == design}
    sizes = SIZES[design]
    columns = ["key", "made", "material", "surface", "accessories", "fit", "reason", "nearest", "page"]
    return {
        "design.csv": [["key", "value"], ["sizes", "|".join(sizes)], ["form", "no" if design == "shtbt-set-screw" else "d"]],
        "types.csv": [columns] + [["" if t[c] is None else str(t[c]) for c in columns] for t in types.values()],
        "sizes.csv": [["key", "D", "H"]] + [[k, str(r["D"]), str(r["H"])] for k, r in sizes.items()],
    }
