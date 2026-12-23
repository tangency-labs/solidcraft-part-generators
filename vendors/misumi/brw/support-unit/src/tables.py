"""Reader tables of the design, written from data/ (tools/tables): the types with their listed No."""
from .catalogue import TABLES, TYPES


def tables(design):
    if design != "support-unit":
        raise ValueError(design)
    return {
        "types.csv": [["key", "series", "material", "surface", "listed"]]
        + [[k, t["series"], t["material"], t["surface"], "|".join(TABLES[t["series"]])] for k, t in TYPES.items()],
    }
