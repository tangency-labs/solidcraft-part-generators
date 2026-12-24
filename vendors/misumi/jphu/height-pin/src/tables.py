"""Reader tables of the design, written from data/ (tools/tables). Ranges are whole numbers: L in hundredths of a millimeter, D in mm."""
from .catalogue import DRAWING, SIZES, TYPES, scaled


def tables(design):
    if design != "jphu-height-pin":
        raise ValueError(design)
    return {
        "types.csv": [["key", "form", "material", "surface", "hardness"]] + [
            [k, t["form"], t["material"], t["surface"], t["hardness"]] for k, t in TYPES.items()],
        "sizes.csv": [["key", "l_min", "l_max", "D", "D_min", "D_max", "screw"]] + [
            [k, str(scaled(r["l_min"], 2)), str(scaled(r["l_max"], 2)), str(r["D"]), str(r["D_min"]), str(r["D_max"]), r["screw"]]
            for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["sizes", ", ".join(SIZES)]],
        "drawing.csv": [["key", "value"], ["chamfer", str(DRAWING["chamfer"])]],
    }
