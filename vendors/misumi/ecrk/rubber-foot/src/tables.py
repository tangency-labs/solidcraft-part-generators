"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import SIZES, TYPES, numbers


def tables(design):
    if design != "ecrk-foot":
        raise ValueError(design)
    return {
        "types.csv": [["key", "meaning", "insert", "numbers"]] + [[k, r["meaning"], r["insert"], "|".join(numbers(k))] for k, r in TYPES.items()],
        "shapes.csv": [["key", "shape", "load"]] + [[k, r["shape"], r["load_n"]] for k, r in SIZES.items()],
    }
