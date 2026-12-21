"""Reader tables of the design, written from data/ (tools/tables): the sizes and the dimensions the code reader looks up."""
import csv
from .catalogue import DATA

DESIGNS = {"linear-bushing": ("LMU", "LMUW")}


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = DESIGNS[design]
    columns = ["key", "name", "listed", "material", "closure", "page"]
    dims = ["key", "dr", "D", "L", "page"]
    return {"types.csv": [columns] + [[r[c] for c in columns] for r in _rows("types") if r["key"] in types],
            "bushings.csv": [dims] + [[r[c] for c in dims] for r in _rows("bushings") if r["part_type"] in types]}
