"""Reader tables of each design, written from data/ (tools/tables): the lengths and the sizes the code reader looks up."""
import csv
from .catalogue import DATA

DESIGNS = {"cb-screw": ("CB",), "bcb-screw": ("BCB",), "flat-screw": ("FB", "SFB", "PACK-SFB")}


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = DESIGNS[design]
    columns = ["key", "name", "sizes_text", "material", "surface", "strength_class", "package_qty", "page"]
    return {"types.csv": [columns] + [[r[c] for c in columns] for r in _rows("types") if r["key"] in types],
            "screws.csv": [["key", "lengths", "page"]] +
                          [[r["key"], r["lengths"], r["page"]] for r in _rows("screws") if r["part_type"] in types]}
