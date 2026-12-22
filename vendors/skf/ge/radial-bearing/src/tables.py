"""Reader tables of the design, written from data/ (tools/tables): the sizes and the dimensions the code reader looks up."""
import csv
from .catalogue import DATA

DESIGNS = {"radial-bearing": ("E", "ES", "C", "CJ2")}


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = DESIGNS[design]
    columns = ["key", "name", "listed", "sliding_pair", "page"]
    dims = ["key", "d", "D", "B", "C", "page"]
    return {"types.csv": [columns] + [[r[c] for c in columns] for r in _rows("types") if r["key"] in types],
            "unmodelled.csv": [["key", "page"]] + [[r["key"], r["page"]] for r in _rows("unmodelled")],
            "bearings.csv": [dims] + [[r[c] for c in dims] for r in _rows("bearings") if r["suffix"] in types]}
