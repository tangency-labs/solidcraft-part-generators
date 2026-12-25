"""Reader tables of each design, written from data/ (tools/tables): the types of the design and the ranges of its sizes."""
import csv

from .catalogue import DATA, DESIGNS


def _pick(name, columns, keep=lambda r: True):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return [columns] + [[r[c] for c in columns] for r in csv.DictReader(f) if keep(r)]


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    columns = ["key", "D", "l_min", "l_max", "f_min", "f_max"]
    if design == "sfmrps-pull":
        columns += ["t_min", "t_max", "M"]
    return {"types.csv": _pick("types", ["key", "material", "surface", "d_least"], lambda r: r["design"] == design),
            "sizes.csv": _pick("sizes", columns + ["y_max"])}
