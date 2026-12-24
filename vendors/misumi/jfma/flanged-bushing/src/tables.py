"""Reader tables, written from data/ (tools/tables): the flange form of each type and the printed bores."""
from .catalogue import SIZES, TYPES


def tables(design):
    if design != "jfma-flanged-bushing":
        raise ValueError(design)
    return {"types.csv": [["key", "shape", "name"]] + [[k, t["shape"], t["name"]] for k, t in TYPES.items()],
            "lists.csv": [["key", "items"], ["d", "|".join(SIZES)]]}
