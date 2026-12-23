"""Reader tables of the design, written from data/ (tools/tables): the types, the sizes with their dots, and the lists in the refusals."""
from .catalogue import BORES, SIZES, TYPES, ds_of


def tables(design):
    if design != "bearing-collar":
        raise ValueError(design)
    columns = ["B", "B1", "D1", "b", "M", "L", "star", *TYPES]
    return {
        "types.csv": [["key", "shoulder", "material", "surface", "thread_lock"]]
        + [[t, r["shoulder"], r["material"], r["surface"], r["thread_lock"]] for t, r in TYPES.items()],
        "sizes.csv": [["key"] + columns] + [[k] + [r[c] for c in columns] for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["d", "|".join(BORES)], ["types", "|".join(TYPES)]]
        + [[f"ds{d}", "|".join(ds_of(d))] for d in BORES],
    }
