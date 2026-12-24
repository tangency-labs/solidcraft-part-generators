"""Reader tables of the designs, written from data/ (tools/tables): the stated values per code, the offered codes and the answers for codes
that stand for another one."""
from .catalogue import FLANGE, NEAR, STRAIGHT, offered

COLUMNS = ["key", "style", "force_n", "mass_g", "material", "page"]


def tables(design):
    rows = {"mc01-flange-clamp": FLANGE, "mc01-straight-clamp": STRAIGHT}.get(design)
    if rows is None:
        raise ValueError(design)
    return {
        "sizes.csv": [COLUMNS] + [[str(r.get(c, "vertical")) for c in COLUMNS] for r in rows.values()],
        "lists.csv": [["key", "items"]] + [[t, ", ".join(offered(t))] for t in ("MC01", "MC01H", "MC04")],
        "near.csv": [["key", "answer"]] + [[k, v] for k, v in NEAR.items()],
    }
