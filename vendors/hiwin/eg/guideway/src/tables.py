"""Reproduce reader tables from cited source data."""
from pathlib import Path
from runtime.table import read_csv

def tables(design):
    if design != "eg-guideway":
        raise ValueError(design)
    out = {}
    for path in sorted((Path(__file__).parent.parent / "data").glob("*.csv")):
        rows = read_csv(path)
        columns = list(rows[0])
        out[path.name] = [columns] + [[r[c] for c in columns] for r in rows]
    return out
