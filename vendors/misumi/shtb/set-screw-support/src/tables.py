"""Reader tables, written from data/ (tools/tables): the types, the listed D and H, and the types the page does not print."""
from .catalogue import NOT_PRINTED, STANDARD, TYPES, WIDE, sizes


def cell(value):
    return "" if value is None else str(value)


def tables(design):
    if design != "set-screw":
        raise ValueError(design)
    columns = ["key", "series", "mode", "material", "surface", "accessories", "page"]
    one_of = {series: next(k for k, t in TYPES.items() if t["series"] == series) for series in ("standard", "dowel", "wide")}
    return {
        "types.csv": [columns] + [[str(t[c]) for c in columns] for t in TYPES.values()],
        "design.csv": [["key", "value"]] + [[series, "|".join(sizes(typ))] for series, typ in one_of.items()],
        "standard.csv": [["key", "heights", "heights_no_dowel", "h_min", "h_max"]] + [
            [k, *(cell(r[c]) for c in ("heights", "heights_no_dowel", "h_min", "h_max"))] for k, r in STANDARD.items()],
        "wide.csv": [["key", "heights"]] + [[k, cell(r["heights"])] for k, r in WIDE.items()],
        "not_printed_types.csv": [["key", "reason", "nearest", "page"]] + [
            [k, r["reason"], r["nearest"], str(r["page"])] for k, r in NOT_PRINTED.items()],
    }
