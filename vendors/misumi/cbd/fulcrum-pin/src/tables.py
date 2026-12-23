"""Reader tables of each design, written from data/ (tools/tables): the types of its head style, the sizes and the listed lengths."""
import csv

from .catalogue import DATA, DESIGNS

SIZE_COLUMNS = ["key", "dia", "thread", "run_l", "a_list", "e_min", "e_max", "f_min", "f_max", "relief_g", "relief_d", "sock_h1"]


def _rows(name):
    with (DATA / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def _pick(name, columns, keep=lambda r: True):
    return [columns] + [[r[c] for c in columns] for r in _rows(name) if keep(r)]


def tables(design):
    style = next((s for s, d in DESIGNS.items() if d == design), None)
    if style is None:
        raise ValueError(design)
    shared = "open" if style in ("flats", "hex") else style
    return {"types.csv": _pick("types", ["key", "form", "grade", "material", "hardness", "surface", "sizes"], lambda r: r["style"] == style),
            "sizes.csv": _pick("sizes", SIZE_COLUMNS),
            "standard.csv": _pick("standard", ["key", "A", "E", "F", "lengths"], lambda r: r["style"] == shared)}
