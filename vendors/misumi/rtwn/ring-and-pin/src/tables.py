"""Reader tables of each design, written from data/ (tools/tables): the offered sizes and the lists the code reader looks up."""
import csv
from .catalogue import DATA

DESIGNS = {"internal-ring": ("rings", ["key"]), "hair-pin-rn": ("rnpn", ["key"]), "hair-pin-jn": ("jn", ["key"]),
           "cotter-pin": ("cotter", ["key", "L_list"])}
TYPE_COLUMNS = ["key", "name", "material", "finish", "sizes_text", "page"]


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    name, columns = DESIGNS[design]
    types = [TYPE_COLUMNS] + [[r[c] for c in TYPE_COLUMNS] for r in _rows("types") if r["design"] == design]
    return {"types.csv": types, "sizes.csv": [columns] + [[r[c] for c in columns] for r in _rows(name)]}
