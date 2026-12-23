"""Reader tables of the design, written from data/ (tools/tables): the types with their listed No."""
from .catalogue import TABLES, TYPES, numbers


def tables(design):
    if design != "support-unit":
        raise ValueError(design)
    return {
        "types.csv": [["key", "series", "material", "surface", "listed"]]
        + [[k, t["series"], t["material"], t["surface"], "|".join(numbers(k))] for k, t in TYPES.items()],
        "sizes.csv": [["key", "no"]] + [[s.upper() + no, no] for s, rows in TABLES.items() for no in rows],
    }
