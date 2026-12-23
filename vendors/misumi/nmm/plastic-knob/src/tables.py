"""Reader tables of the four designs, written from data/ (tools/tables): the types of each design, one row per type and size with
the stud length the reader starts from and the offered lengths, and the printed list of M (or M-D) per type."""
from .catalogue import SIZES, TYPES, keys


def tables(design):
    types = [k for k, t in TYPES.items() if t["design"] == design]
    if not types:
        raise ValueError(design)
    columns = ["form", "tapped", "knob_material", "screw_material", "surface", "color", "rohs", "page"]
    return {
        "types.csv": [["key", *columns]] + [[k, *(TYPES[k][c] for c in columns)] for k in types],
        "sizes.csv": [["key", "stud_l", "lengths", "mass"]] + [
            [s["name"], s["lengths"][0] if s["lengths"] else "10", "|".join(s["lengths"]) or "NONE", s["mass"]]
            for s in SIZES.values() if s["type"] in types],
        "lists.csv": [["key", "items"]] + [[k, "|".join(keys(k))] for k in types],
    }
