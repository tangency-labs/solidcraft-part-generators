"""Reader tables of each design, written from data/ (tools/tables): the type list and the D5 limits the code reader looks up."""
import csv
from .catalogue import DATA

DESIGNS = ("shaft", "flat-shaft")


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    columns = ["key", "name", "tolerance_class", "material", "surface", "page"]
    shaft_columns = ["key", "l_min", "l_max", "g_max", "page", "flat_page"]
    return {"types.csv": [columns] + [[r[c] for c in columns] for r in _rows("types")],
            "shafts.csv": [shaft_columns] + [[r[c] for c in shaft_columns] for r in _rows("shafts")]}
