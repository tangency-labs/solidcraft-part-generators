"""Reader tables of each design, written from data/ (tools/tables): the rows of the design and, per type, every listed size."""
from .catalogue import ERING, LARGE, SMALL, TYPES

DESIGNS = {"stwn-c-ring": (LARGE, ("STWN", "STWS")), "stwn-c-ring-slot": (SMALL, ("STWN", "STWS")),
           "stwn-e-ring": (ERING, ("NETW", "NETWS"))}
TYPE_COLUMNS = ["key", "name", "material", "finish", "sizes_text", "page"]


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    rows, types = DESIGNS[design]
    return {"types.csv": [TYPE_COLUMNS] + [[TYPES[t][c] for c in TYPE_COLUMNS] for t in types],
            "sizes.csv": [["key"]] + [[k] for k in rows]}
