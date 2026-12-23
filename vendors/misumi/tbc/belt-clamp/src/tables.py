"""Reader tables of each design, written from data/ (tools/tables): the types, the offered sizes and the lists a refusal names."""
import csv
from .catalogue import DATA, belts, widths

DESIGNS = {"tbcs-clamp": "TBCS", "tbcr-clamp": "TBCR"}


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def tables(design):
    typ = DESIGNS.get(design)
    if typ is None:
        raise ValueError(design)
    columns = ["key", "belt", "width_code", "W", "h", "screw"]
    return {"types.csv": [["key", "material", "surface", "page"]] +
                         [[r["key"], r["material"], r["surface"], r["page"]] for r in _rows("types") if r["key"] == typ],
            "sizes.csv": [columns] + [[r[c] for c in columns] for r in _rows("sizes") if r["part_type"] == typ],
            "lists.csv": [["key", "items"], ["belts", "|".join(belts())], [typ, "|".join(belts(typ))]] +
                         [[typ + b, "|".join(widths(typ, b))] for b in belts(typ)]}
