"""Reader tables of the five designs, written from data/ (tools/tables): the types with their D, who offers each D, and the refused codes."""
from .catalogue import BLOCK, DESIGNS, DOWEL, NOT_PRINTED, PINS, REFUSED, SIZES, TYPES, makers


def accessories(design, size, row):
    """The screws, and the dowel pins, that come with the part. The screw column of the block types contradicts their thread MA: left out."""
    if design == BLOCK:
        return "2 pcs."
    return str(row["screws"]) + (f"; pins {PINS[size]}" if design == DOWEL and size in PINS else "")


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = {k: t for k, t in TYPES.items() if t["design"] == design}
    columns = ["key", "sizes", "material", "surface", "accessories", "page"]
    return {
        "types.csv": [columns] + [[str(t[c]) for c in columns] for t in types.values()],
        "sizes.csv": [["key", "offered_by", "screws"]] + [[k, "|".join(makers(design, k)), accessories(design, k, r)] for k, r in SIZES[design].items()],
        "refused.csv": [["key", "reason"]] + [[k, r["reason"]] for k, r in REFUSED.items()],
        "not_printed_types.csv": [["key", "reason", "nearest", "page"]] + [
            [k, r["reason"], r["nearest"], str(r["page"])] for k, r in NOT_PRINTED.items()],
    }
