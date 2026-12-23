"""Reader tables of the design, written from data/ (tools/tables): the belts with their dots, the types and the codes left out."""
from .catalogue import BELTS, TYPES, UNCLEAR, WIDTHS


def tables(design):
    if design != "tbn-tun":
        raise ValueError(design)
    return {
        "belts.csv": [["key", "length", "tbn", "tun"]] + [[k, r["length"], r["tbn"], r["tun"]] for k, r in BELTS.items()],
        "types.csv": [["key", "H", "widths", "material"]] + [[k, r["H"], r["widths"], r["material"]] for k, r in TYPES.items()],
        "unclear.csv": [["key", "reason"]] + [[k, r["reason"]] for k, r in UNCLEAR.items()],
        "widths.csv": [["key", "width_mm"]] + [[r["key"], r["width_mm"]] for r in WIDTHS.values()],
    }
