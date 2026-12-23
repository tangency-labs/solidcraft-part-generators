"""Reader tables of each design, written from data/ (tools/tables): the types, and the lengths of every type and size."""
from .catalogue import TYPES, size_rows

DESIGNS = ("extra-low-screw", "ultra-low-hex-screw", "ultra-low-lobe-screw")


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    columns = ["key", "name", "material", "surface", "hardness", "strength_class", "page"]
    mine = [t for t, row in TYPES.items() if row["design"] == design]
    return {"types.csv": [columns + ["sizes_text"]] + [[str(TYPES[t][c]) for c in columns] + [", M".join(size_rows(t))] for t in mine],
            "screws.csv": [["key", "lengths", "page"]] + [[t + s, "|".join(lengths), str(TYPES[t]["page"])]
                                                          for t in mine for s, (_, lengths) in size_rows(t).items()]}
