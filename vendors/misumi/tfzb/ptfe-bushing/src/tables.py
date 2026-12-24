"""Reader tables of both designs, written from data/ (tools/tables): the printed bores and the lengths of each."""
from .catalogue import SIZES, lengths


def tables(design):
    if design not in ("tfzb-straight", "tfzb-shoulder"):
        raise ValueError(design)
    return {"lists.csv": [["key", "items"], ["bores", "|".join(SIZES)]] + [[f"d{d}", "|".join(lengths(d))] for d in SIZES]}
