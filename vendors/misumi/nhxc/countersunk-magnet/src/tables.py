"""Reader tables of each design, written from data/ (tools/tables): its types and the offered sizes."""
import csv

from .catalogue import DATA, TYPES


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design not in {r["design"] for r in TYPES.values()}:
        raise ValueError(design)
    types = ["key", "material", "heat_c", "surface"]
    sizes = _rows("sizes")
    thick = {}
    for row in sizes:
        thick.setdefault(row["A"], []).append(row["T"])
    return {"types.csv": [types] + [[r[c] for c in types] for r in _rows("types") if r["design"] == design],
            "sizes.csv": [["key", "screw"]] + [[r["key"], r["screw"]] for r in sizes],
            "thick.csv": [["key", "T_list"]] + [[a, "|".join(t)] for a, t in thick.items()],
            "lists.csv": [["key", "items"], ["A", "|".join(thick)]]}
