"""Reader tables, written from data/ (tools/tables). The seven designs share one reader, so all get the same tables."""
from .catalogue import DESIGNS, REFUSED, TYPES


def _set(kind, item):
    return f", {kind['set_' + item]} in the set" if kind["set"] == "yes" else ""


def tables(design):
    if design.removeprefix("hptss6-") not in DESIGNS:
        raise ValueError(design)
    columns = ["key", "design", "shape", "material", "surface", "set", "page"]
    return {
        "types.csv": [[*columns, "screws", "nuts"]] + [
            [str(t[c]) for c in columns] + [f"{t['screw']} x {t['screw_qty']}{_set(t, 'screw')}", f"{t['nut']} x {t['nut_qty']}{_set(t, 'nut')}"]
            for t in TYPES.values()],
        "refused.csv": [["key", "why"]] + [[k, r["why"]] for k, r in REFUSED.items()],
    }
