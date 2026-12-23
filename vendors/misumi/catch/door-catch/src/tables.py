"""Reader tables of the designs, written from data/ (tools/tables): the stated values per code, the offered numbers and the answers for codes
that stand for another one."""
from .catalogue import NEAR, TABLES, offered

COLUMNS = ["key", "retention_kgf", "latching_kgf", "mass_g", "color"]


def tables(design):
    family = design.removesuffix("-catch")
    if family not in TABLES:
        raise ValueError(design)
    typ = family.upper()
    return {
        "sizes.csv": [COLUMNS] + [["" if r[c] is None else str(r[c]) for c in COLUMNS] for r in TABLES[family].values()],
        "lists.csv": [["key", "items"], ["offered", ", ".join(offered(typ))]],
        "near.csv": [["key", "answer"]] + ([[k, v] for k, v in NEAR.items() if k.startswith(typ)]
                                           or [["none", "none"]]),
    }
