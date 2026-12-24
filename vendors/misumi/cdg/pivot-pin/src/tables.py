"""Reader tables of the design, written from data/ (tools/tables): the types, and the lengths and hole places of each D."""
import csv

from .catalogue import DATA, DESIGNS


def _pick(name, columns):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return [columns] + [[r[c] for c in columns] for r in csv.DictReader(f)]


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    return {"types.csv": _pick("types", ["key", "length", "material", "hardness", "surface"]),
            "sizes.csv": _pick("sizes", ["key", "D", "N", "pick", "l_min", "l_max", "nc_min", "nc_max"])}
