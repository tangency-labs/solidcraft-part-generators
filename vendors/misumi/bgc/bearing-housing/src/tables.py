"""Reader tables of each design, written from data/ (tools/tables): the types, the seals and the sizes the code reader looks up."""
import csv

from .catalogue import DATA, DESIGNS

TYPE_COLUMNS = ["key", "shape", "housing_material", "surface", "bearing_material", "screw_material", "sizes"]
SIZE_COLUMNS = {"thrust": ["key", "B", "H", "W", "T", "dz", "D1", "D2", "D3", "D", "T1", "B1", "A", "F", "M", "bearing"],
                "short-double": ["key", "d", "D", "B", "H", "W", "T", "T1", "D1", "PCD", "K", "A", "F", "M"]}


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = [TYPE_COLUMNS] + [[r[c] for c in TYPE_COLUMNS] for r in _rows("types") if r["design"] == design]
    columns = SIZE_COLUMNS[design]
    out = {"types.csv": types, "sizes.csv": [columns] + [[r[c] for c in columns] for r in _rows(design)]}
    if design == "short-double":
        seals = ["key", "name", "not_for", "bearing_material"]
        out["seals.csv"] = [seals] + [[r[c] for c in seals] for r in _rows("seals")]
    return out
