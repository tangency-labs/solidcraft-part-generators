"""Reader tables of the design, written from data/ (tools/tables): per type and D the listed bores and the LDC range."""
from .catalogue import LDC, TYPES, bores, sizes


def tables(design):
    if design != "disc-coupling":
        raise ValueError(design)
    rows = [["key", "bores", "min", "max"]]
    for typ, kind in TYPES.items():
        for size in sizes(typ):
            ldc = LDC[kind["family"] + size]
            rows.append([typ + size, "|".join(bores(typ, size)), ldc["min"], ldc["max"]])
    return {"sizes.csv": rows, "types.csv": [["key", "sizes"]] + [[t, "|".join(sizes(t))] for t in TYPES]}
