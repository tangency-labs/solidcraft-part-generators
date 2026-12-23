"""Reader tables of the two designs, written from data/ (tools/tables): the types with their sizes, and the screws of each size."""
from .catalogue import PERPENDICULAR, TSHAPED, TYPES


def tables(design):
    if design not in ("perpendicular", "t-shaped"):
        raise ValueError(design)
    t = design == "t-shaped"
    types = [["key", "family", "sizes", "material", "surface", "screws"]]
    types += [[k, v["family"], v["sizes"], v["material"], v["surface"], v["screws"]] for k, v in TYPES.items() if (v["family"] == "t") == t]
    if t:
        sizes = [["key", "screw_length", "screw_count"]] + [[k, r["screw_length"], r["screw_count"]] for k, r in TSHAPED.items()]
    else:
        sizes = [["key", "screws", "M1", "D1"]] + [[k, r["screws"], r["M1"], r["D1"]] for k, r in PERPENDICULAR.items()]
    return {"types.csv": types, "sizes.csv": sizes}
