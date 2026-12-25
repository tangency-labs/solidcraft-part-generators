"""Reader tables, written from data/ (tools/tables). Every design gets the rows of its own type."""
from .catalogue import HOLES, SIZES, TYPES


def tables(design):
    typ = next(k for k, t in TYPES.items() if design == "hfhl-" + t["design"])
    columns = ["key", "shape", "sizes", "screws", "material", "surface", "l_min", "l_max", "order", "example", "page"]
    return {
        "types.csv": [columns, [str(TYPES[typ][c]) for c in columns]],
        "sizes.csv": [["key", "walls", "screws"]] + [[k, r["walls"], r["screws"]] for k, r in SIZES.items() if r["type"] == typ],
        "holes.csv": [["key", "d"]] + [[k, str(r["d"])] for k, r in HOLES.items()],
    }
