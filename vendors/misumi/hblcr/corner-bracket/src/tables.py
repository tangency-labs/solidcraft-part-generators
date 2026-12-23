"""Reproducible design tables, written from data/ by tools/tables."""
from .bracket import DATA, read_csv


def tables(design):
    if design != "hblcr-bracket":
        raise ValueError(design)
    out = {}
    for name in ("types", "product", "drawing", "scaled", "cap"):
        rows = read_csv(DATA / (name + ".csv"))
        cols = list(rows[0])
        out[name + ".csv"] = [cols] + [[r[c] for c in cols] for r in rows]
    return out
