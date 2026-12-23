"""Reader tables of the designs, written from data/ (tools/tables): the printed sizes of each type and each part's JIS number and set screw."""
from .catalogue import SIZES, TYPES, Unit


def tables(design):
    types = [t for t, r in TYPES.items() if r["design"] == design]
    return {
        "types.csv": [["key", "page", "d_list", "elsewhere", "material"]]
        + [[t, TYPES[t]["page"], TYPES[t]["d_list"], TYPES[t]["elsewhere"], TYPES[t]["material"]] for t in types],
        "parts.csv": [["key", "jis", "m1", "screws"]]
        + [[t + d, Unit(t, d).jis or "-", str(Unit(t, d).m1), str(Unit(t, d).screws)] for t in types for d in SIZES[t]],
    }
