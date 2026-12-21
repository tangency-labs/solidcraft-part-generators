"""Reader tables of the design, written from data/ (tools/tables): the teeth rows and the belt widths the code reader looks up."""
import csv
from .catalogue import DATA

DESIGNS = {"gpa-pulley"}


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    return {"pulleys.csv": [["key", "teeth", "pd", "od", "bores_a_h", "page"]] + [[r[c] for c in ("key", "teeth", "pd", "od", "bores_a_h", "page")] for r in _rows("pulleys")],
            "widths.csv": [["key", "belt_mm", "page"]] + [[r[c] for c in ("key", "belt_mm", "page")] for r in _rows("widths")]}
