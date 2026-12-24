"""Reader tables of each design, written from data/ (tools/tables): the types of the design, the sizes with their ranges, the pilots."""
import csv

from .catalogue import DATA, DESIGNS


def _pick(name, columns, keep=lambda r: True):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return [columns] + [[r[c] for c in columns] for r in csv.DictReader(f) if keep(r)]


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    return {"types.csv": _pick("types", ["key", "material", "surface"], lambda r: r["design"] == design),
            "threads.csv": _pick("thread", ["key", "dia"]),
            "apc.csv": _pick("apc", ["key", "apc"]),
            "sizes.csv": _pick(DESIGNS[design], ["key", "D", "M", "m1", "y_min", "y_max", "f_min", "f_max"])}
