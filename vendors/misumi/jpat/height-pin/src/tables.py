"""Reader tables of the design, written from data/ (tools/tables). Ranges are whole numbers: L in hundredths of a millimeter, D in mm."""
from .catalogue import DRAWING, SIZES, TYPES, head_range, scaled


def _limits(row, grade):
    return f"{grade}, {row[grade + '_lower']:+.3f} to {row[grade + '_upper']:+.3f} mm"


def tables(design):
    if design != "jpat-height-pin":
        raise ValueError(design)
    return {
        "types.csv": [["key", "form", "grade", "material", "surface", "hardness"]] + [
            [k, t["form"], t["grade"], t["material"], t["surface"], t["hardness"]] for k, t in TYPES.items()],
        "sizes.csv": [["key", "l_min", "l_max", "D", "D_min", "D_max", "m6", "p6"]] + [
            [k, str(scaled(r["l_min"], 2)), str(scaled(r["l_max"], 2)), str(r["D"]), *map(str, head_range(int(k))), _limits(r, "m6"), _limits(r, "p6")]
            for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["sizes", ", ".join(SIZES)]],
        "drawing.csv": [["key", "value"], *([k, str(DRAWING[k])] for k in ("chamfer", "chamfer_small"))],
    }
