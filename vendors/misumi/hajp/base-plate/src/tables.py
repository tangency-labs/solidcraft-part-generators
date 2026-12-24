"""Reader tables, written from data/ (tools/tables): the types, the sizes with their design, and the plates inside the units of p.2920. All seven
readers hold the same tables, so each can refuse a wrong code with the same words."""
from .catalogue import SIZES, TYPES, UNITS

TYPE_COLUMNS = ("key", "family", "material", "surface", "sizes", "wider")
SIZE_COLUMNS = ("key", "family", "design", "M1", "M2", "mass")


def tables(design):
    if design not in {r["design"] for r in SIZES.values()}:
        raise ValueError(design)
    pick = lambda rows, columns: [list(columns)] + [[r[c] for c in columns] for r in rows.values()]
    return {"types.csv": pick(TYPES, TYPE_COLUMNS), "sizes.csv": pick(SIZES, SIZE_COLUMNS), "units.csv": pick(UNITS, ("key", "plate"))}
