"""Reader tables, written from data/ (tools/tables). The four designs share one reader, so all get the same tables."""
from .catalogue import DESIGNS, REFUSED, TYPES


def tables(design):
    if design.removeprefix("hptss8-") not in DESIGNS:
        raise ValueError(design)
    columns = ["key", "design", "shape", "material", "surface", "page"]
    return {
        "types.csv": [[*columns, "screws", "nuts"]] + [
            [str(t[c]) for c in columns] + [f"{t['screw']} x {t['screw_qty']}, {t['set_screw']} in the set",
                                            f"{t['nut']} x {t['nut_qty']}, {t['set_nut']} in the set"]
            for t in TYPES.values()],
        "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items()],
    }
