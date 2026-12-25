"""Reader table, written from data/ (tools/tables): the printed numbers."""
from .catalogue import SIZES


def tables(design):
    if design != "jzw-resin-washer":
        raise ValueError(design)
    return {"lists.csv": [["key", "items"], ["size", "|".join(SIZES)]]}
