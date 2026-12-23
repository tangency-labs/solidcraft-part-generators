"""Reader tables of the design, written from data/ (tools/tables): the types, the sizes with their availability, and the D values of each d."""
from .catalogue import AVAILABLE, SHAPES, SIZES, TYPES, bores


def tables(design):
    if design != "umbbr-mold-bearing":
        raise ValueError(design)
    columns = list(dict.fromkeys(t["column"] for t in TYPES.values()))
    limits = {k: f"D +-{s['D_tol']} mm, B +-{s['B_tol']} mm" for k, s in SHAPES.items()}
    return {
        "types.csv": [["key", "column", "bearing_steel", "tire", "hardness", "color"]] + [
            [k, t["column"], t["bearing_steel"], t["tire"], t["hardness"], t["color"]] for k, t in TYPES.items()],
        "sizes.csv": [["key", "shape", "bearing", "tolerances", *columns]] + [
            [k, r["shape"], r["bearing"], limits[r["shape"]], *(AVAILABLE[k][c] for c in columns)] for k, r in SIZES.items()],
        "bores.csv": [["key", "D_list"]] + [[d, "|".join(v)] for d, v in bores().items()],
        "lists.csv": [["key", "items"], ["d", "|".join(bores())], ["sizes", "|".join(SIZES)]],
    }
