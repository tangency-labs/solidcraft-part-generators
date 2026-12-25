"""Reader table of the design, written from data/ (tools/tables): the printed sizes."""
from .catalogue import SIZES


def tables(design):
    if design != "lmst-fixing-plate":
        raise ValueError(design)
    return {"lists.csv": [["key", "items"], ["size", "|".join(SIZES)]]}
