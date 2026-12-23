"""Reader tables of the two designs, written from data/ (tools/tables): the types and the sizes."""
from .catalogue import SIZES, TYPES, UNPRINTED


def tables(design):
    shapes = {"crowned-cam-follower": "crowned", "flat-cam-follower": "flat"}
    if design not in shapes:
        raise ValueError(design)
    shape = shapes[design]
    columns = ["key", "use", "material", "nut", "replacement", "page"]
    bores = {}
    for row in SIZES.values():
        bores.setdefault(f"{row['d']:g}", []).append(f"{row['D']:g}")
    return {
        "types.csv": [columns] + [[str(t[c]) for c in columns] for t in TYPES.values() if t["shape"] == shape],
        "unprinted.csv": [["key", "near"]] + [[k, v] for k, v in UNPRINTED.items() if TYPES[v]["shape"] == shape],
        "bores.csv": [["key", "D_list"]] + [[d, "|".join(v)] for d, v in bores.items()],
        "lists.csv": [["key", "items"], ["d", "|".join(bores)]],
    }
