"""Reader tables of the six designs, written from data/ (tools/tables): the types each design makes and its other types."""
from .catalogue import TYPES

COLUMNS = ("letter", "listed", "made", "what", "material", "surface", "drawn", "page")


def tables(design):
    mine = {k: r for k, r in TYPES.items() if r["design"] == design}
    if not mine:
        raise ValueError(design)
    rows = [["key", *COLUMNS, "others"]]
    rows += [[k, *(r[c] for c in COLUMNS), "|".join(o for o in mine if o != k) or "none"] for k, r in mine.items()]
    return {"types.csv": rows}
