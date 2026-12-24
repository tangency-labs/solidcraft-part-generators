"""Reader tables of each design, written from data/ (tools/tables)."""
from .catalogue import TYPES, SETS, BITS, PAGE  # noqa: F401


def tables(design):
    if design == "htj-screw-joint":
        return {
            "types.csv": [["key", "material", "plate_material", "surface"]] +
                         [[k, TYPES[k]["material"], TYPES[k]["plate_material"], TYPES[k]["surface"]] for k in ("HCJ", "SHCJ")],
            "sets.csv": [["key", "screw", "types", "plain"]] +
                        [[k, r["screw"], r["types"], k.replace("-", "")] for k, r in SETS.items()],
            "lists.csv": [["key", "items"], ["sizes", "|".join(SETS)]],
        }
    if design == "htj-torx-bit":
        return {
            "types.csv": [["key", "material", "surface"], ["HTJXL", TYPES["HTJXL"]["material"], TYPES["HTJXL"]["surface"]]],
            "bits.csv": [["key", "drive"]] + [[k, r["drive"]] for k, r in BITS.items()],
            "lists.csv": [["key", "items"], ["sizes", "|".join(BITS)]],
        }
    raise ValueError(design)
