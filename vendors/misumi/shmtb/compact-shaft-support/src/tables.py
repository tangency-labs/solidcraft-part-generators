"""Reader tables, written from data/ (tools/tables): per design the types, the listed D and H, and the types the page does not print."""
from .catalogue import NOT_PRINTED, PAGE_NUMBER, TABLES, TYPES, sizes

SHAPES = {"set-screw": "set-screw", "side-slit": "slit", "split": "split"}


def cell(value):
    return "" if value is None else str(value)


def tables(design):
    shape = SHAPES[design]
    types = {k: t for k, t in TYPES.items() if t["shape"] == shape}
    one_of = {}
    for key, kind in types.items():
        one_of.setdefault(kind["series"], key)
    columns = ["key", "series", "material", "surface", "accessories", "page"]
    out = {
        "types.csv": [columns] + [[str(t[c]) for c in columns] for t in types.values()],
        "design.csv": [["key", "value"]] + [[series, "|".join(sizes(typ))] for series, typ in one_of.items()],
        "not_printed_types.csv": [["key", "reason", "nearest", "page"]] + [
            [k, r["reason"], r["nearest"], str(PAGE_NUMBER[shape])] for k, r in NOT_PRINTED.items() if r["shape"] == shape],
    }
    extra = ["heights_no_dowel"] if shape == "split" else []
    for name, series in (("standard.csv", "standard"), ("wide.csv", "wide")):
        if (shape, series) not in TABLES:
            continue
        columns = ["heights", *(extra if series == "standard" else [])]
        out[name] = [["key", *columns]] + [[k, *(cell(r[c]) for c in columns)] for k, r in TABLES[shape, series].items()]
    return out
