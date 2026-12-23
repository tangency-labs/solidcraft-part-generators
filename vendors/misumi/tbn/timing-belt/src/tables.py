"""Reader tables of the design, written from data/ (tools/tables): the belts with their dots, the types and the codes left out."""
from .catalogue import BELTS, TAKEN, TYPES, UNCLEAR, WIDTHS, numbers


def tables(design):
    if design != "tbn-tun":
        raise ValueError(design)
    offered = [["key", "numbers"]]
    for kind, row in TYPES.items():
        maker, family = kind.split("-")
        offered += [[f"{kind}-{w}", "|".join(map(str, found))] for w in row["widths"].split("|") if (found := numbers(maker, family, w))]
    return {
        "offered.csv": offered,
        "taken.csv": [["key", "length", "note"]] + [[k, r["length"], r["note"]] for k, r in TAKEN.items()],
        "belts.csv": [["key", "length", "tbn", "tun"]] + [[k, r["length"], r["tbn"], r["tun"]] for k, r in BELTS.items()],
        "types.csv": [["key", "H", "widths", "material"]] + [[k, r["H"], r["widths"], r["material"]] for k, r in TYPES.items()],
        "unclear.csv": [["key", "reason"]] + [[k, r["reason"]] for k, r in UNCLEAR.items()],
        "widths.csv": [["key", "width_mm"]] + [[r["key"], r["width_mm"]] for r in WIDTHS.values()],
    }
