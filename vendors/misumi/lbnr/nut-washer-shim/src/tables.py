"""Reader tables of each design, written from data/ (tools/tables): the offered keys and the lists the code reader looks up."""
import csv
from .catalogue import DATA

DESIGNS = {"hex-nut": ("LBNR", "SLBNR", "KNTR", "SKNTR"), "flat-washer": ("PWF", "SPWF"), "shim-ring": ("CIMRS", "CIMRB", "CIMR")}
TYPE_COLUMNS = ["key", "name", "sizes_text", "material", "surface", "grade", "page"]
TABLE = {"hex-nut": ("nuts", ["key", "height", "page"]), "flat-washer": ("washers", ["key", "page"]),
         "shim-ring": ("shims", ["key", "D_list", "T_list", "page"])}


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = DESIGNS[design]
    name, columns = TABLE[design]
    extra = {}
    if design == "shim-ring":
        # the printed spelling of every D and T the reader may be given -> its number (the reader never parses the user's text)
        shims = [r for r in _rows("shims") if r["part_type"] in types]
        spellings = {x for r in shims for x in r["D_list"].split("|") + r["T_list"].split("|")}
        extra["numbers.csv"] = [["key", "value"]] + [[x, x] for x in sorted(spellings, key=lambda v: (float(v), v))]
    return {**extra, "types.csv": [TYPE_COLUMNS] + [[r[c] for c in TYPE_COLUMNS] for r in _rows("types") if r["key"] in types],
            name + ".csv": [columns] + [[r[c] for c in columns] for r in _rows(name) if r["part_type"] in types]}
