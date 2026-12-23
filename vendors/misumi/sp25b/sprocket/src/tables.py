"""Reader tables of the design, written from data/ (tools/tables): the types, the bores of each size, the keyways, the set screw
exception, the bore of the tapped holes, the listed tooth counts and the declared conflict."""
from .catalogue import BORES, CONFLICTS, EXCEPTIONS, LISTED, SIZES, THREADS, TYPES, printed

COLUMNS = {"types.csv": (TYPES, ["key", "series", "material", "surface", "page"]),
           "sizes.csv": (SIZES, ["key", "s_bore", "n_bores", "Dp", "Do", "mass"]),
           "bores.csv": (BORES, ["key", "D", "b2", "t2", "M"]),
           "bore_exceptions.csv": (EXCEPTIONS, ["key", "M"]),
           "threads.csv": (THREADS, ["key", "pilot"]),
           "conflicts.csv": (CONFLICTS, ["key", "printed", "other"])}


def tables(design):
    if design != "sp25b-sprocket":
        raise ValueError(design)
    out = {name: [columns] + [[printed(row[c]) for c in columns] for row in data.values()] for name, (data, columns) in COLUMNS.items()}
    out["lists.csv"] = [["key", "items"]] + [[typ, listed] for typ, listed in LISTED.items()]
    return out
