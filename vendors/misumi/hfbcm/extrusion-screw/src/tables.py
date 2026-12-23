"""Reader tables of each design, written from data/ (tools/tables): the types and the printed lengths the code reader looks up."""
import csv
from .catalogue import DATA, sizes_text

DESIGNS = {"extrusion-flat-screw": "flat", "extrusion-button-screw": "button", "extrusion-truss-screw": "truss"}


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = [r for r in _rows("types") if r["head"] == DESIGNS[design]]
    keys = {r["key"] for r in types}
    return {"types.csv": [["key", "sizes_text", "material", "surface", "hardness", "page"]] +
                         [[r["key"], sizes_text(r["key"]), r["material"], r["surface"], r["hardness"], r["page"]] for r in types],
            "screws.csv": [["key", "lengths", "set_lengths", "page"]] +
                          [[r["key"], r["lengths"], r["set_lengths"], r["page"]] for r in _rows("screws") if r["part_type"] in keys]}
