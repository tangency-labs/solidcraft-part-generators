"""Reader tables of the design, written from data/ (tools/tables): the types, the sizes and the printed list of sizes."""
from .catalogue import SIZES, TYPES


def tables(design):
    if design != "fine-u-nut":
        raise ValueError(design)
    return {
        "types.csv": [["key", "material", "hardness", "ring_material", "page"]] + [
            [k, t["material"], t["hardness"], t["ring_material"], t["page"]] for k, t in TYPES.items()],
        "sizes.csv": [["key", "thread", "pitches", "h_tolerance"]] + [
            [k, "M" + r["thread"], "|".join(dict.fromkeys((r["pitch"], r["pitch"].removesuffix(".0")))), "+-" + r["H_tol"] + " mm"]
            for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["sizes", "|".join(SIZES)]],
    }
