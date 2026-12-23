"""Reader tables, written from data/ (tools/tables): per design the types, the listed D and H, and the types the page does not print."""
from .catalogue import NOT_PRINTED, PAGE_NUMBER, TABLES, TYPES, sizes


def tables(design):
    types = {k: t for k, t in TYPES.items() if t["shape"] == design}
    one_of = {}
    for key, kind in types.items():
        one_of.setdefault(kind["series"], key)
    columns = ["key", "series", "material", "surface", "accessories", "aluminum", "page"]
    standard, wide = TABLES[design, "standard"], TABLES[design, "wide"]
    return {
        "types.csv": [columns] + [[str(t[c]) for c in columns] for t in types.values()],
        "design.csv": [["key", "value"]] + [[series, "|".join(sizes(typ))] for series, typ in one_of.items()],
        "standard.csv": [["key", "heights", "h_min", "h_max", "own_al_t"]] + [
            [k, str(r["heights"]), *str(r["heights"]).split("|")[::len(str(r["heights"]).split("|")) - 1], "yes" if r["T_al"] != r["T"] else "no"]
            for k, r in standard.items()],
        "wide.csv": [["key", "heights"]] + [[k, str(r["heights"])] for k, r in wide.items()],
        "not_printed_types.csv": [["key", "reason", "nearest", "page"]] + [
            [k, r["reason"], r["nearest"], str(PAGE_NUMBER[design])] for k, r in NOT_PRINTED.items() if r["shape"] == design],
    }
