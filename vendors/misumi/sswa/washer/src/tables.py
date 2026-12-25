"""Reader table of the design, written from data/ (tools/tables)."""
from .catalogue import SIZES, TYPES, example, form


def tables(design):
    if design != "sswa-washer":
        raise ValueError(design)
    return {"types.csv": [["key", "material", "surface", "t", "page", "sizes", "form", "example"]] + [
        [k, r["material"], r["surface"], r["t"], r["page"], "|".join(SIZES), form(k), example(k)] for k, r in TYPES.items()]}
