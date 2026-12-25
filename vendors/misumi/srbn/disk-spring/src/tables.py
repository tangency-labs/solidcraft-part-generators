"""Reader table of the design, written from data/ (tools/tables)."""
from .catalogue import TYPES, diameters, example, form


def tables(design):
    if design != "srbn-disk-spring":
        raise ValueError(design)
    return {"types.csv": [["key", "material", "surface", "surface_45_50", "page", "sizes", "form", "example"]] + [
        [k, r["material"], r["surface"], r["surface_45_50"], r["page"], "|".join(diameters()), form(k), example(k)] for k, r in TYPES.items()]}
