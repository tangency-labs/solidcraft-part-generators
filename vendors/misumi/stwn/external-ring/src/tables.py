"""Reader tables of each design, written from data/ (tools/tables): the rows of the design, the listed sizes of
each type and the value of every size the page lists for the types (a refusal names the nearest)."""
from .catalogue import ERING, LARGE, SMALL, TYPES, listed

DESIGNS = {"stwn-c-ring": (LARGE, ("STWN", "STWS")), "stwn-c-ring-slot": (SMALL, ("STWN", "STWS")),
           "stwn-e-ring": (ERING, ("NETW", "NETWS"))}
TYPE_COLUMNS = ["key", "name", "material", "finish", "sizes_text", "page"]


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    rows, types = DESIGNS[design]
    return {"types.csv": [TYPE_COLUMNS] + [[TYPES[t][c] for c in TYPE_COLUMNS] for t in types],
            "listed.csv": [["key", "value"]] + [[s, s] for s in dict.fromkeys(s for typ in types for s in listed(typ))],
            "sizes.csv": [["key"]] + [[k] for k in rows]}
