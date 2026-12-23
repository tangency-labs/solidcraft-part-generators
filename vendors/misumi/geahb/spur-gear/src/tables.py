"""Reader tables of the design, written from data/ (tools/tables): the sizes, the types, the shapes, the keyways, the tap drills and
the drawing labels."""
from .catalogue import DRAWING, KEYWAYS, OFFERED, SHAPES, SIZES, THREADS, TYPES

COLUMNS = {"sizes.csv": (SIZES, ["key", "H", "L", "l2", "M", "d", "D", "G", "straight_min", "straight_max", "keyway_min", "keyway_max",
                                 "listed", "stainless"]),
           "types.csv": (TYPES, ["key", "family", "material", "surface", "is_stainless", "carbon_type", "set_screw"]),
           "shapes.csv": (SHAPES, ["key", "teeth_12_13", "teeth_14_up"]),
           "keyways.csv": (KEYWAYS, ["key", "P", "b", "t"]),
           "threads.csv": (THREADS, ["key", "pilot"])}


def _text(value):
    return f"{value:g}" if isinstance(value, float) else str(value)


def tables(design):
    if design != "spur-gear":
        raise ValueError(design)
    out = {name: [columns] + [[_text(row[c]) for c in columns] for row in data.values()] for name, (data, columns) in COLUMNS.items()}
    out["drawing.csv"] = [["key", "value"]] + [[k, _text(v)] for k, v in DRAWING.items()]
    out["lists.csv"] = [["key", "items"], ["offered", OFFERED]]
    return out
