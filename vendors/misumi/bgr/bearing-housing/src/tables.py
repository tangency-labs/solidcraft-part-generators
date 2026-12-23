"""Reader tables of the design, written from data/ (tools/tables): the types, the seals and the sizes the code reader looks up."""
import csv

from .catalogue import DATA, DESIGNS

TYPE_COLUMNS = ["key", "shape", "housing_material", "surface", "bearing_material", "ring_material", "ring_material_large", "sizes"]
SIZE_COLUMNS = ["key", "d", "D", "B", "H", "W", "T", "T1", "l1", "D1", "PCD", "K", "A", "F", "M"]


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def _table(name, columns):
    return [columns] + [[r[c] for c in columns] for r in _rows(name)]


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    return {"types.csv": _table("types", TYPE_COLUMNS), "sizes.csv": _table("sizes", SIZE_COLUMNS),
            "seals.csv": _table("seals", ["key", "name", "not_for", "bearing_material"])}
