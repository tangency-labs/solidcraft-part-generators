"""Reader tables of each design, written from data/ (tools/tables): the types of the design, its sizes and the printed rules."""
import csv

from .catalogue import DATA, DESIGNS


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    shape = DESIGNS.get(design)
    if shape is None:
        raise ValueError(design)
    columns = ["key", "D", "M", "y_min", "y_max", "f_min", "f_max", "g_min", "g_max"]
    # The stepped table prints no N: that type has the fixed thread length only.
    columns += ["V", "W"] if shape == "stepped" else ["n_min", "n_max"]
    kinds = ["key", "thread", "material", "surface", "d_least", "no_most"]
    return {"types.csv": [kinds] + [[r[c] for c in kinds] for r in _rows("types") if r["design"] == design],
            "sizes.csv": [columns] + [[r[c] for c in columns] for r in _rows(shape)],
            "rules.csv": [["key", "value"]] + [[r["key"], r["value"]] for r in _rows("rules")]}
