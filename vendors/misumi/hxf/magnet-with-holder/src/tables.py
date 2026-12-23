"""Reader tables of each design, written from data/ (tools/tables): its types and its printed size table."""
from runtime.table import read_csv

from .catalogue import DATA, TYPES

TYPE_COLUMNS = ["key", "material", "surface", "magnet", "heat_c", "front", "back", "sizes"]


def tables(design):
    types = [r for r in TYPES.values() if r["design"] == design]
    if not types:
        raise ValueError(design)
    rows = read_csv(DATA / (types[0]["table"] + ".csv"))
    return {"types.csv": [TYPE_COLUMNS] + [[r[c] for c in TYPE_COLUMNS] for r in types],
            "sizes.csv": [["key", "L"]] + [[r["key"], r["L"]] for r in rows]}
