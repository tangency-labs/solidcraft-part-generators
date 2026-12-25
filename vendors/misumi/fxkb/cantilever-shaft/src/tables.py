"""Reader tables of each design, written from data/ (tools/tables): the types of the design and the sizes with their ranges."""
import csv

from .catalogue import DATA, DESIGNS


def _pick(name, columns, keep=lambda r: True):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return [columns] + [[r[c] for c in columns] for r in csv.DictReader(f) if keep(r)]


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    return {"types.csv": _pick("types", ["key", "thread", "material", "surface"], lambda r: r["design"] == design),
            "table1.csv": _pick("table1", ["key", "yf_min"]),
            "sizes.csv": _pick("sizes", ["key", "D", "M", "N", "MA", "y_min", "y_max", "f_min", "f_max", "g_min", "g_max", "n_min", "n_max"])}
