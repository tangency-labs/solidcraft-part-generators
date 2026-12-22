"""Reader tables of each design, written from data/ (tools/tables): the types, the seals and the sizes the code reader looks up."""
import csv
from .catalogue import DATA, DESIGNS, kkc_of

TYPE_COLUMNS = ["key", "h_mode", "T_mode", "housing_material", "surface", "bearing_material", "ring_material", "bearings", "page"]
SIZE_COLUMNS = {"block-single": ["key", "d", "D", "B", "L", "T", "h_select", "h_min", "h_max"],
                "block-double": ["key", "d", "D", "B", "L", "T_select", "T_range_1", "T_range_2", "h_select", "h_min", "h_max"],
                "l-shape": ["key", "d", "D", "B", "L", "T", "W", "h_select", "h_min", "h_max"]}


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    columns = SIZE_COLUMNS[design]
    seals = ["key", "name", "not_for", "bearing_material"]
    return {"types.csv": [TYPE_COLUMNS] + [[r[c] for c in TYPE_COLUMNS] for r in _rows("types") if r["design"] == design],
            "seals.csv": [seals] + [[r[c] for c in seals] for r in _rows("seals")],
            "sizes.csv": [columns + ["kkc"]] + [[r[c] for c in columns] + [f"{kkc_of(float(r['d'])):g}"] for r in _rows(design)]}
