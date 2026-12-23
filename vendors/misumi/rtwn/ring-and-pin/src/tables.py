"""Reader tables of each design, written from data/ (tools/tables): the offered sizes and the lists the code reader looks up."""
import csv
from .catalogue import DATA

DESIGNS = {"internal-ring": ("rings", ["key", "value"]), "hair-pin-rn": ("rnpn", ["key", "value"]), "hair-pin-jn": ("jn", ["key", "value"]),
           "cotter-pin": ("cotter", ["key", "value", "L_list"])}
TYPE_COLUMNS = ["key", "name", "material", "finish", "sizes_text", "page"]


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    name, columns = DESIGNS[design]
    types = [TYPE_COLUMNS] + [[r[c] for c in TYPE_COLUMNS] for r in _rows("types") if r["design"] == design]
    rows = _rows(name)
    # value: the No. as a number, so that a reader can name the listed neighbors of a wrong one
    out = {"types.csv": types, "sizes.csv": [columns] + [[r["key" if c == "value" else c] for c in columns] for r in rows]}
    if design == "cotter-pin":
        lengths = sorted({n for r in rows for n in r["L_list"].split("|")}, key=float)
        out["lengths.csv"] = [["key", "value"]] + [[n, n] for n in lengths]
    return out
