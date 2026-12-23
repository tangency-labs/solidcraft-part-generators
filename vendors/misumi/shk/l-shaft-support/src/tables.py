"""Reader tables of the four designs, written from data/ (tools/tables): the types, the listed D and the page."""
from .catalogue import DESIGNS, SIZES, TYPES


def tables(design):
    kind = DESIGNS[design]
    types = {k: t for k, t in TYPES.items() if t["design"] == kind}
    columns = ["key", "material", "surface", "accessories", "page"]
    return {
        "design.csv": [["key", "value"], ["sizes", "|".join(SIZES[kind])], ["page", str(next(iter(types.values()))["page"])]],
        "types.csv": [columns] + [[str(t[c]) for c in columns] for t in types.values()],
        "sizes.csv": [["key", "d"]] + [[k, k] for k in SIZES[kind]],
    }
