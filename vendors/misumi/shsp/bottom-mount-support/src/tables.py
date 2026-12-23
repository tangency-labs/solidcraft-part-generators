"""Reader tables of the three designs, written from data/ (tools/tables): the types, the listed D, H and T, and the types the page does not print."""
from .catalogue import DESIGNS, NOT_PRINTED, SIZES, TYPES


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = {k: t for k, t in TYPES.items() if t["design"] == design}
    sizes = SIZES[design]
    columns = ["key", "thickness_column", "hc", "material", "surface", "accessories", "page"]
    thickness = list(dict.fromkeys(t["thickness_column"] for t in types.values()))
    ends = {k: str(r["heights"]).split("|") for k, r in sizes.items()}
    return {
        "design.csv": [["key", "value"], ["sizes", "|".join(sizes)]],
        "types.csv": [columns] + [[str(t[c]) for c in columns] for t in types.values()],
        "sizes.csv": [["key", "heights", "h_min", "h_max", *thickness]] + [
            [k, r["heights"], ends[k][0], ends[k][-1], *(str(r[c]) for c in thickness)] for k, r in sizes.items()],
        "not_printed_types.csv": [["key", "reason", "nearest", "page"]] + [
            [k, r["reason"], r["nearest"], str(r["page"])] for k, r in NOT_PRINTED.items()],
    }
