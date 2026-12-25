"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import SIZES, TAPS, TYPES, example, form


def tables(design):
    if design != "rgoc-precision-rod":
        raise ValueError(design)
    return {
        "types.csv": [["key", "kind", "material", "surface", "page", "sizes", "form", "example"]] + [
            [k, r["kind"], r["material"], r["surface"], r["page"], r["sizes"], form(k), example(k)] for k, r in TYPES.items()],
        "sizes.csv": [["key", "l_min", "l_max", "C", "taps"]] + [[k, r["l_min"], r["l_max"], r["C"], r["taps"]] for k, r in SIZES.items()],
        "taps.csv": [["key", "end", "M", "drill"]] + [[k, r["end"], r["M"], r["drill"]] for k, r in TAPS.items()],
    }
