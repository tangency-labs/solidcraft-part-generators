"""Reader tables of each design, written from data/ (tools/tables): the types of the design, its sizes and the printed rules."""
import csv

from .catalogue import DATA, DESIGNS


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def _pick(name, columns, keep=lambda r: True):
    return [columns] + [[r[c] for c in columns] for r in _rows(name) if keep(r)]


def tables(design):
    shape = DESIGNS.get(design)
    if shape is None:
        raise ValueError(design)
    columns = ["key", "D", "MA", "M", "dash", "y_min", "y_max", "f_min", "f_max", "g_min", "g_max"]
    if shape == "standard":
        columns += ["n_min", "n_max"]
    columns += ["W", "V"] if shape == "stepped" else ["W"] if shape == "standard" else ["B"]
    return {"types.csv": _pick("types", ["key", "thread", "material", "surface"], lambda r: r["design"] == design),
            "sizes.csv": _pick(shape, columns),
            "table1.csv": _pick("table1", ["key", "yf_min"]),
            "rules.csv": _pick("rules", ["key", "value"])}
