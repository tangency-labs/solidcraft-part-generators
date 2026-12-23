"""Reader tables of the designs, written from data/ (tools/tables): the types each design makes."""
from .brackets import TYPES

COLUMNS = ["key", "config", "material", "surface", "mass_g", "screw", "screw_qty", "sets", "page"]


def tables(design):
    rows = [[str("" if t[c] is None else t[c]) for c in COLUMNS] for t in TYPES.values() if t["design"] == design]
    if not rows:
        raise ValueError(design)
    return {"types.csv": [COLUMNS] + rows}
