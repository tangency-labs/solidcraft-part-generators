"""Reader tables of each design, written from data/ (tools/tables): its types, sizes and bending radii."""
import csv

from .catalogue import DATA, TYPES


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    series = next((r["series"] for r in TYPES.values() if r["design"] == design), None)
    if series is None:
        raise ValueError(design)
    types = ["key", "slit"]
    sizes = ["no", "A", "B", "F", "teeth"]
    radii = ["radius", "links_max"]
    return {"types.csv": [types] + [[r[c] for c in types] for r in _rows("types") if r["series"] == series],
            "sizes.csv": [sizes] + [[r[c] for c in sizes] for r in _rows("sizes") if r["series"] == series],
            "radii.csv": [radii] + [[r[c] for c in radii] for r in _rows("radii") if r["series"] == series]}
